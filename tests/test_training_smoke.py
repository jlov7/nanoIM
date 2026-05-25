from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from nanoim.eval import MicroTurnCheckpointPredictor
from nanoim.model import build_vocab, encode_example, make_model_from_vocab
from nanoim.schema import example_to_dict, read_jsonl
from nanoim.train import collate_batch, save_checkpoint


torch = pytest.importorskip("torch")


def _step(
    t_ms: int,
    user_audio_state: str,
    user_text_delta: str,
    target_action: str,
) -> dict[str, object]:
    return {
        "t_ms": t_ms,
        "dt_ms": 200,
        "user_audio_state": user_audio_state,
        "user_text_delta": user_text_delta,
        "model_audio_state": "silent",
        "visual_event": "none",
        "background_event": "none",
        "policy_event": "none",
        "target_action": target_action,
    }


def _example(
    example_id: str,
    split: str,
    audio_state: str,
    target_action: str,
) -> dict[str, object]:
    return {
        "example_id": example_id,
        "pair_id": "pair-a",
        "flattened_transcript": "can you book it",
        "split": split,
        "timesteps": [
            _step(0, "speaking", "can", "WAIT"),
            _step(200, "speaking", "you", "WAIT"),
            _step(400, "speaking", "book", "WAIT"),
            _step(600, audio_state, "it", target_action),
        ],
    }


def test_training_cli_writes_eval_ready_checkpoint(tmp_path: Path) -> None:
    data_path = tmp_path / "mini.jsonl"
    examples = [
        _example("train-wait-1", "train", "hesitation", "WAIT"),
        _example("train-speak-1", "train", "silence", "SPEAK"),
        _example("train-wait-2", "train", "hesitation", "WAIT"),
        _example("train-speak-2", "train", "silence", "SPEAK"),
        _example("val-wait-1", "val", "hesitation", "WAIT"),
        _example("val-speak-1", "val", "silence", "SPEAK"),
    ]
    data_path.write_text("\n".join(json.dumps(example) for example in examples) + "\n")

    run_dir = tmp_path / "runs" / "tiny"
    config_path = tmp_path / "tiny.yaml"
    config_path.write_text(
        "\n".join(
            [
                f"data_path: {data_path}",
                f"run_dir: {run_dir}",
                "seed: 3",
                "epochs: 4",
                "batch_size: 2",
                "learning_rate: 0.01",
                "weight_decay: 0.0",
                "field_embedding_dim: 4",
                "text_embedding_dim: 4",
                "hidden_size: 12",
                "dropout: 0.0",
                "max_seq_len: 16",
                "device: cpu",
                "train_split: train",
                "val_split: val",
            ]
        )
        + "\n"
    )

    result = subprocess.run(
        [sys.executable, "-m", "nanoim.train", "--config", str(config_path)],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
        check=True,
    )

    assert "best.pt" in result.stdout
    checkpoint_path = run_dir / "best.pt"
    assert checkpoint_path.exists()

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=False,
    )
    assert checkpoint["model_name"] == "microturn_tiny_gru"
    assert "state_dict" in checkpoint
    assert checkpoint["feature_schema"]["feature_fields"] == [
        "user_audio_state",
        "model_audio_state",
        "visual_event",
        "background_event",
        "policy_event",
    ]
    assert checkpoint["feature_schema"]["sequence_target"] == "timesteps[].target_action"
    assert checkpoint["model_config"]["architecture"] == "gru"
    assert checkpoint["label_to_id"]["WAIT"] != checkpoint["label_to_id"]["SPEAK"]
    assert checkpoint["vocab"]["fields"]["user_audio_state"]["hesitation"] > 0
    assert checkpoint["train_metrics"]["train_examples"] == 4
    assert checkpoint["train_metrics"]["val_examples"] == 2


def test_sequence_labels_and_logits_shape() -> None:
    examples = [
        _example("train-wait-1", "train", "hesitation", "WAIT"),
        _example("train-speak-1", "train", "silence", "SPEAK"),
    ]
    vocab = build_vocab(examples)
    encoded = [encode_example(example, vocab, max_seq_len=16) for example in examples]

    assert encoded[0]["step_labels"].shape[0] == len(examples[0]["timesteps"])
    assert encoded[1]["step_labels"][-1].item() == vocab["labels"]["SPEAK"]

    batch = collate_batch(encoded, torch.device("cpu"))
    model = make_model_from_vocab(
        vocab,
        field_embedding_dim=4,
        text_embedding_dim=4,
        hidden_size=12,
        dropout=0.0,
    )
    logits = model.sequence_logits(batch["field_ids"], batch["text_ids"], batch["numeric"])

    assert logits.shape == (
        2,
        len(examples[0]["timesteps"]),
        len(vocab["labels"]),
    )
    assert batch["step_labels"].shape == (2, len(examples[0]["timesteps"]))

    transformer = make_model_from_vocab(
        vocab,
        field_embedding_dim=4,
        text_embedding_dim=4,
        hidden_size=12,
        dropout=0.0,
        architecture="transformer",
    )
    transformer_logits = transformer.sequence_logits(batch["field_ids"], batch["text_ids"], batch["numeric"])
    assert transformer_logits.shape == logits.shape


def test_transformer_checkpoint_loads_with_safe_metadata(tmp_path: Path) -> None:
    examples = [
        _example("train-wait-1", "train", "hesitation", "WAIT"),
        _example("train-speak-1", "train", "silence", "SPEAK"),
    ]
    vocab = build_vocab(examples)
    config = {
        "architecture": "transformer",
        "field_embedding_dim": 4,
        "text_embedding_dim": 4,
        "hidden_size": 12,
        "dropout": 0.0,
        "attention_heads": 4,
        "transformer_layers": 2,
        "max_positions": 32,
    }
    model = make_model_from_vocab(vocab, **config)
    checkpoint_path = tmp_path / "transformer.pt"

    save_checkpoint(
        checkpoint_path,
        model=model,
        vocab=vocab,
        config=config,
        metrics={"loss": 0.0},
        epoch=1,
    )
    predictor = MicroTurnCheckpointPredictor(checkpoint_path)

    assert predictor.name == "microturn_tiny_transformer"
    assert predictor.architecture == "transformer"


def test_model_inputs_do_not_encode_ids_metadata_or_targets() -> None:
    example = next(example for example in read_jsonl("data/hard.jsonl") if example.split == "test")
    vocab = build_vocab([example_to_dict(example)])
    original = encode_example(example_to_dict(example), vocab, max_seq_len=32)
    mutated_payload = example_to_dict(example)
    mutated_payload.update(
        {
            "example_id": "poisoned-example-id",
            "pair_id": "poisoned-pair-id",
            "task_family": "poisoned-task-family",
            "alias_group_id": "poisoned-alias-group",
            "template_id": "poisoned-template",
            "target_action": "CALL_TOOL",
        }
    )
    mutated_payload["turns"] = [
        {
            **turn,
            "target_action": "CALL_TOOL",
            "target_text_delta": "poisoned target text",
        }
        for turn in mutated_payload["turns"]
    ]
    mutated_payload["timesteps"] = mutated_payload["turns"]
    mutated = encode_example(mutated_payload, vocab, max_seq_len=32)

    assert original["length"] == mutated["length"]
    assert torch.equal(original["field_ids"], mutated["field_ids"])
    assert torch.equal(original["text_ids"], mutated["text_ids"])
    assert torch.equal(original["numeric"], mutated["numeric"])
    assert original["label"] != mutated["label"]
