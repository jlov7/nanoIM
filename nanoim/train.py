from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
from typing import Any

import torch
from torch import Tensor, nn
from torch.optim import AdamW

from nanoim.ablations import ablation_name, ablate_mappings, normalize_ablations
from nanoim.model import (
    FEATURE_FIELDS,
    NUMERIC_FEATURES,
    MicroTurnTiny,
    MicroTurnTransformer,
    build_vocab,
    encode_example,
    make_model_from_vocab,
)


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value in {"true", "True"}:
        return True
    if value in {"false", "False"}:
        return False
    if value in {"null", "None"}:
        return None
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value.strip("'\"")


def load_config(path: Path) -> dict[str, Any]:
    try:
        import yaml  # type: ignore
    except ModuleNotFoundError:
        config: dict[str, Any] = {}
        for raw_line in path.read_text().splitlines():
            line = raw_line.split("#", 1)[0].rstrip()
            if not line:
                continue
            if line.startswith(" ") or ":" not in line:
                raise ValueError(
                    "configs without PyYAML installed must use flat key: value lines"
                )
            key, value = line.split(":", 1)
            config[key.strip()] = _parse_scalar(value)
        return config

    data = yaml.safe_load(path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"config must be a mapping: {path}")
    return data


def choose_device(requested: str) -> torch.device:
    if requested != "auto":
        device = torch.device(requested)
        if device.type == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA was requested but is not available")
        if device.type == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError("MPS was requested but is not available")
        return device

    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def set_seed(seed: int) -> None:
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.benchmark = False
        torch.backends.cudnn.deterministic = True
        torch.backends.cuda.matmul.allow_tf32 = False
    if torch.backends.mps.is_available():
        try:
            torch.mps.manual_seed(seed)
        except AttributeError:
            pass
    try:
        torch.use_deterministic_algorithms(True, warn_only=True)
    except TypeError:
        torch.use_deterministic_algorithms(True)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    examples: list[dict[str, Any]] = []
    with path.open() as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number} is not a JSON object")
            examples.append(value)
    if not examples:
        raise ValueError(f"no examples found in {path}")
    return examples


def split_examples(
    examples: list[dict[str, Any]],
    *,
    seed: int,
    train_split: str,
    val_split: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    split_values = [example.get("split") for example in examples]
    if any(split_values):
        train = [example for example in examples if example.get("split") == train_split]
        val = [example for example in examples if example.get("split") == val_split]
        if train and val:
            return train, val

    shuffled = list(examples)
    random.Random(seed).shuffle(shuffled)
    if len(shuffled) == 1:
        return shuffled, shuffled
    val_count = max(1, int(round(len(shuffled) * 0.2)))
    return shuffled[val_count:], shuffled[:val_count]


def collate_batch(batch: list[dict[str, Any]], device: torch.device) -> dict[str, Tensor]:
    max_len = max(item["length"] for item in batch)
    batch_size = len(batch)
    field_count = len(FEATURE_FIELDS)
    numeric_count = len(NUMERIC_FEATURES)

    field_ids = torch.zeros(batch_size, max_len, field_count, dtype=torch.long)
    text_ids = torch.zeros(batch_size, max_len, dtype=torch.long)
    numeric = torch.zeros(batch_size, max_len, numeric_count, dtype=torch.float32)
    lengths = torch.tensor([item["length"] for item in batch], dtype=torch.long)
    labels = torch.tensor([item["label"] for item in batch], dtype=torch.long)
    step_labels = torch.full((batch_size, max_len), -100, dtype=torch.long)

    for index, item in enumerate(batch):
        length = item["length"]
        field_ids[index, :length] = item["field_ids"]
        text_ids[index, :length] = item["text_ids"]
        numeric[index, :length] = item["numeric"]
        step_labels[index, :length] = item["step_labels"]

    return {
        "field_ids": field_ids.to(device),
        "text_ids": text_ids.to(device),
        "numeric": numeric.to(device),
        "lengths": lengths.to(device),
        "labels": labels.to(device),
        "step_labels": step_labels.to(device),
    }


def iter_batches(
    encoded: list[dict[str, Any]],
    *,
    batch_size: int,
    seed: int,
    epoch: int,
    shuffle: bool,
) -> list[list[dict[str, Any]]]:
    items = list(encoded)
    if shuffle:
        random.Random(seed + epoch).shuffle(items)
    return [items[index : index + batch_size] for index in range(0, len(items), batch_size)]


def run_epoch(
    model: MicroTurnTiny | MicroTurnTransformer,
    encoded: list[dict[str, Any]],
    *,
    device: torch.device,
    batch_size: int,
    criterion: nn.Module,
    optimizer: AdamW | None,
    seed: int,
    epoch: int,
    sequence_loss_weight: float,
) -> dict[str, float]:
    training = optimizer is not None
    model.train(training)

    total_loss = 0.0
    total_correct = 0
    total_examples = 0
    batches = iter_batches(
        encoded,
        batch_size=batch_size,
        seed=seed,
        epoch=epoch,
        shuffle=training,
    )

    with torch.set_grad_enabled(training):
        for batch_items in batches:
            batch = collate_batch(batch_items, device)
            logits = model(
                batch["field_ids"],
                batch["text_ids"],
                batch["numeric"],
                batch["lengths"],
            )
            final_loss = criterion(logits, batch["labels"])
            sequence_logits = model.sequence_logits(
                batch["field_ids"],
                batch["text_ids"],
                batch["numeric"],
            )
            sequence_loss = criterion(
                sequence_logits.reshape(-1, sequence_logits.size(-1)),
                batch["step_labels"].reshape(-1),
            )
            loss = final_loss + sequence_loss_weight * sequence_loss

            if training:
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()

            total_loss += float(loss.detach().cpu()) * len(batch_items)
            predictions = torch.argmax(logits, dim=-1)
            total_correct += int((predictions == batch["labels"]).sum().detach().cpu())
            total_examples += len(batch_items)

    return {
        "loss": total_loss / max(total_examples, 1),
        "accuracy": total_correct / max(total_examples, 1),
    }


def save_checkpoint(
    path: Path,
    *,
    model: MicroTurnTiny | MicroTurnTransformer,
    vocab: dict[str, Any],
    config: dict[str, Any],
    metrics: dict[str, Any],
    epoch: int,
) -> None:
    id_to_label = {index: label for label, index in vocab["labels"].items()}
    architecture = str(config.get("architecture", "gru"))
    checkpoint = {
        "checkpoint_version": 1,
        "model_name": f"microturn_tiny_{architecture}",
        "state_dict": model.state_dict(),
        "model_config": {
            "architecture": architecture,
            "field_embedding_dim": int(config["field_embedding_dim"]),
            "text_embedding_dim": int(config["text_embedding_dim"]),
            "hidden_size": int(config["hidden_size"]),
            "dropout": float(config["dropout"]),
            "attention_heads": int(config.get("attention_heads", 4)),
            "transformer_layers": int(config.get("transformer_layers", 2)),
            "max_positions": int(config.get("max_positions", 256)),
        },
        "vocab": vocab,
        "label_to_id": vocab["labels"],
        "id_to_label": id_to_label,
        "feature_schema": {
            "feature_fields": list(FEATURE_FIELDS),
            "text_field": "user_text_delta",
            "numeric_features": list(NUMERIC_FEATURES),
            "target": "target_action",
            "sequence_target": "timesteps[].target_action",
        },
        "train_config": config,
        "train_metrics": metrics,
        "best_epoch": epoch,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint, path)


DEFAULT_CONFIG: dict[str, Any] = {
    "data_path": "data/mini.jsonl",
    "run_dir": "runs/tiny",
    "seed": 7,
    "epochs": 25,
    "batch_size": 16,
    "learning_rate": 0.001,
    "weight_decay": 0.01,
    "field_embedding_dim": 12,
    "text_embedding_dim": 16,
    "hidden_size": 48,
    "dropout": 0.05,
    "max_seq_len": 128,
    "sequence_loss_weight": 0.35,
    "checkpoint_metric": "val_loss",
    "architecture": "gru",
    "attention_heads": 4,
    "transformer_layers": 2,
    "max_positions": 256,
    "device": "auto",
    "train_split": "train",
    "val_split": "val",
    "ablations": [],
}


def _should_save_checkpoint(
    *,
    checkpoint_metric: str,
    val_metrics: dict[str, float],
    val_alias_metrics: dict[str, float],
    best_checkpoint_val_loss: float,
    best_checkpoint_val_accuracy: float,
    best_checkpoint_val_taa: float,
    best_checkpoint_val_pair_sep: float,
) -> bool:
    if checkpoint_metric == "val_loss":
        return val_metrics["loss"] <= best_checkpoint_val_loss
    if checkpoint_metric == "val_accuracy":
        return (
            val_metrics["accuracy"] > best_checkpoint_val_accuracy
            or val_metrics["accuracy"] == best_checkpoint_val_accuracy
            and val_metrics["loss"] <= best_checkpoint_val_loss
        )
    if checkpoint_metric == "val_temporal_aliasing_accuracy":
        return (
            val_alias_metrics["temporal_aliasing_accuracy"] > best_checkpoint_val_taa
            or val_alias_metrics["temporal_aliasing_accuracy"] == best_checkpoint_val_taa
            and (
                val_alias_metrics["paired_separation_rate"] > best_checkpoint_val_pair_sep
                or val_alias_metrics["paired_separation_rate"] == best_checkpoint_val_pair_sep
                and val_metrics["loss"] <= best_checkpoint_val_loss
            )
        )
    raise ValueError(
        "checkpoint_metric must be 'val_loss', 'val_accuracy', or 'val_temporal_aliasing_accuracy'"
    )


def _raw_example_target(example: dict[str, Any]) -> str:
    direct = example.get("target_action")
    if isinstance(direct, str) and direct:
        return direct
    for key in ("timesteps", "turns"):
        value = example.get(key)
        if isinstance(value, list):
            for step in reversed(value):
                if isinstance(step, dict) and isinstance(step.get("target_action"), str):
                    return str(step["target_action"])
    raise ValueError("validation example is missing target_action")


def _validation_alias_metrics(
    *,
    model: MicroTurnTiny | MicroTurnTransformer,
    encoded: list[dict[str, Any]],
    examples: list[dict[str, Any]],
    vocab: dict[str, Any],
    device: torch.device,
    batch_size: int,
) -> dict[str, float]:
    id_to_label = {index: label for label, index in vocab["labels"].items()}
    predictions: dict[int, str] = {}
    model.eval()
    with torch.no_grad():
        indexed = list(enumerate(encoded))
        for offset in range(0, len(indexed), batch_size):
            batch_indexed = indexed[offset : offset + batch_size]
            batch = collate_batch([item for _, item in batch_indexed], device)
            logits = model(
                batch["field_ids"],
                batch["text_ids"],
                batch["numeric"],
                batch["lengths"],
            )
            label_ids = torch.argmax(logits, dim=-1).detach().cpu().tolist()
            for (index, _), label_id in zip(batch_indexed, label_ids, strict=True):
                predictions[id(examples[index])] = id_to_label[int(label_id)]

    grouped: dict[str, list[dict[str, Any]]] = {}
    for index, example in enumerate(examples):
        pair_id = str(example.get("pair_id", index))
        grouped.setdefault(pair_id, []).append(example)
    alias_examples = [
        example
        for pair in grouped.values()
        if len(pair) >= 2
        and len({str(item.get("flattened_transcript", "")) for item in pair}) == 1
        and len({_raw_example_target(item) for item in pair}) > 1
        for example in pair
    ]
    if not alias_examples:
        alias_examples = examples
    correct = sum(
        predictions[id(example)] == _raw_example_target(example)
        for example in alias_examples
    )
    qualifying_pairs = [
        pair
        for pair in grouped.values()
        if len(pair) >= 2 and len({_raw_example_target(item) for item in pair}) > 1
    ]
    separated = sum(
        all(
            predictions[id(example)] == _raw_example_target(example) for example in pair
        )
        for pair in qualifying_pairs
    )
    return {
        "temporal_aliasing_accuracy": correct / max(len(alias_examples), 1),
        "paired_separation_rate": separated / max(len(qualifying_pairs), 1),
    }


def train_from_mapping(overrides: dict[str, Any]) -> dict[str, Any]:
    config = {
        **DEFAULT_CONFIG,
        **overrides,
    }
    ablations = normalize_ablations(config.get("ablations"))
    config["ablations"] = list(ablations)

    data_path = Path(str(config["data_path"]))
    if not data_path.exists():
        raise FileNotFoundError(
            f"training data not found: {data_path}. "
            "Generate it first with python -m nanoim.data.generate --suite mini --out data/mini.jsonl"
        )

    seed = int(config["seed"])
    set_seed(seed)
    device = choose_device(str(config["device"]))

    examples = read_jsonl(data_path)
    examples = ablate_mappings(examples, ablations)
    train_examples, val_examples = split_examples(
        examples,
        seed=seed,
        train_split=str(config["train_split"]),
        val_split=str(config["val_split"]),
    )
    vocab = build_vocab(train_examples)
    max_seq_len = int(config["max_seq_len"])
    train_encoded = [
        encode_example(example, vocab, max_seq_len=max_seq_len)
        for example in train_examples
    ]
    val_encoded = [
        encode_example(example, vocab, max_seq_len=max_seq_len)
        for example in val_examples
    ]

    model = make_model_from_vocab(
        vocab,
        field_embedding_dim=int(config["field_embedding_dim"]),
        text_embedding_dim=int(config["text_embedding_dim"]),
        hidden_size=int(config["hidden_size"]),
        dropout=float(config["dropout"]),
        architecture=str(config.get("architecture", "gru")),
        attention_heads=int(config.get("attention_heads", 4)),
        transformer_layers=int(config.get("transformer_layers", 2)),
        max_positions=int(config.get("max_positions", 256)),
    ).to(device)
    optimizer = AdamW(
        model.parameters(),
        lr=float(config["learning_rate"]),
        weight_decay=float(config["weight_decay"]),
    )
    criterion = nn.CrossEntropyLoss()
    sequence_loss_weight = float(config["sequence_loss_weight"])
    checkpoint_metric = str(config.get("checkpoint_metric", "val_loss"))

    run_dir = Path(str(config["run_dir"]))
    best_path = run_dir / "best.pt"
    best_val_loss = float("inf")
    best_val_accuracy = 0.0
    best_checkpoint_val_loss = float("inf")
    best_checkpoint_val_accuracy = -1.0
    best_checkpoint_val_taa = -1.0
    best_checkpoint_val_pair_sep = -1.0
    best_checkpoint_epoch = 0
    history: list[dict[str, Any]] = []

    for epoch in range(1, int(config["epochs"]) + 1):
        train_metrics = run_epoch(
            model,
            train_encoded,
            device=device,
            batch_size=int(config["batch_size"]),
            criterion=criterion,
            optimizer=optimizer,
            seed=seed,
            epoch=epoch,
            sequence_loss_weight=sequence_loss_weight,
        )
        val_metrics = run_epoch(
            model,
            val_encoded,
            device=device,
            batch_size=int(config["batch_size"]),
            criterion=criterion,
            optimizer=None,
            seed=seed,
            epoch=epoch,
            sequence_loss_weight=sequence_loss_weight,
        )
        row = {
            "epoch": epoch,
            "train": train_metrics,
            "val": val_metrics,
        }
        history.append(row)
        best_val_loss = min(best_val_loss, val_metrics["loss"])
        best_val_accuracy = max(best_val_accuracy, val_metrics["accuracy"])
        val_alias_metrics = _validation_alias_metrics(
            model=model,
            encoded=val_encoded,
            examples=val_examples,
            vocab=vocab,
            device=device,
            batch_size=int(config["batch_size"]),
        )
        row["val_alias"] = val_alias_metrics

        if _should_save_checkpoint(
            checkpoint_metric=checkpoint_metric,
            val_metrics=val_metrics,
            val_alias_metrics=val_alias_metrics,
            best_checkpoint_val_loss=best_checkpoint_val_loss,
            best_checkpoint_val_accuracy=best_checkpoint_val_accuracy,
            best_checkpoint_val_taa=best_checkpoint_val_taa,
            best_checkpoint_val_pair_sep=best_checkpoint_val_pair_sep,
        ):
            best_checkpoint_val_loss = val_metrics["loss"]
            best_checkpoint_val_accuracy = val_metrics["accuracy"]
            best_checkpoint_val_taa = val_alias_metrics["temporal_aliasing_accuracy"]
            best_checkpoint_val_pair_sep = val_alias_metrics["paired_separation_rate"]
            best_checkpoint_epoch = epoch
            save_checkpoint(
                best_path,
                model=model,
                vocab=vocab,
                config=config,
                metrics={
                    "device": str(device),
                    "ablations": list(ablations),
                    "ablation_name": ablation_name(ablations),
                    "train_examples": len(train_examples),
                    "val_examples": len(val_examples),
                    "history": history,
                    "best_val_loss": best_val_loss,
                    "best_val_accuracy": best_val_accuracy,
                    "checkpoint_metric": checkpoint_metric,
                    "best_checkpoint_epoch": best_checkpoint_epoch,
                    "best_checkpoint_val_loss": best_checkpoint_val_loss,
                    "best_checkpoint_val_accuracy": best_checkpoint_val_accuracy,
                    "best_checkpoint_val_temporal_aliasing_accuracy": best_checkpoint_val_taa,
                    "best_checkpoint_val_paired_separation_rate": best_checkpoint_val_pair_sep,
                },
                epoch=epoch,
            )

    metrics_path = run_dir / "train_metrics.json"
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "checkpoint": str(best_path),
        "device": str(device),
        "ablations": list(ablations),
        "ablation_name": ablation_name(ablations),
        "train_examples": len(train_examples),
        "val_examples": len(val_examples),
        "best_val_loss": best_val_loss,
        "best_val_accuracy": best_val_accuracy,
        "checkpoint_metric": checkpoint_metric,
        "best_checkpoint_epoch": best_checkpoint_epoch,
        "best_checkpoint_val_loss": best_checkpoint_val_loss,
        "best_checkpoint_val_accuracy": best_checkpoint_val_accuracy,
        "best_checkpoint_val_temporal_aliasing_accuracy": best_checkpoint_val_taa,
        "best_checkpoint_val_paired_separation_rate": best_checkpoint_val_pair_sep,
        "history": history,
    }
    metrics_path.write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def train_from_config(config_path: Path) -> dict[str, Any]:
    return train_from_mapping(load_config(config_path))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Train nanoIM microturn_tiny.")
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args(argv)
    summary = train_from_config(args.config)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
