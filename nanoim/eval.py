"""Evaluation utilities and scorecard CLI for nanoIM."""

from __future__ import annotations

from typing import Any

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import datetime, UTC
import json
from pathlib import Path
from typing import Iterable

import torch

from nanoim.ablations import (
    ablation_name,
    ablate_example,
    ablate_examples,
    normalize_ablations,
)
from nanoim.baselines import (
    Predictor,
    TranscriptMajorityBaseline,
    TranscriptNaiveBayesBaseline,
    build_baseline,
)
from nanoim.constants import ACTIONS
from nanoim.data.generate import generate_examples
from nanoim.model import encode_example, make_model_from_vocab
from nanoim.schema import Example, example_to_dict, read_jsonl


WAIT_ONLY: set[str] = {"WAIT"}
ACTIONFUL_ACTIONS: set[str] = {str(action) for action in ACTIONS}.difference(WAIT_ONLY)
INTRUSIVE_ACTIONS = {
    "SPEAK",
    "STOP_SPEAKING",
    "ASK_CLARIFICATION",
    "CALL_TOOL",
    "REQUEST_APPROVAL",
    "RESUME_WITH_RESULT",
}


def _accuracy(items: Iterable[tuple[str, str]]) -> float:
    pairs = list(items)
    if not pairs:
        return 0.0
    return sum(1 for pred, target in pairs if pred == target) / len(pairs)


def _alias_pair_ids(examples: list[Example]) -> set[str]:
    grouped: dict[str, list[Example]] = defaultdict(list)
    for example in examples:
        grouped[example.pair_id].append(example)
    pair_ids = set()
    for pair_id, pair in grouped.items():
        transcripts = {example.flattened_transcript for example in pair}
        targets = {example.target_action for example in pair}
        if len(pair) >= 2 and len(transcripts) == 1 and len(targets) > 1:
            pair_ids.add(pair_id)
    return pair_ids


def _paired_separation_rate(
    examples: list[Example], predictions: dict[str, str]
) -> float:
    grouped: dict[str, list[Example]] = defaultdict(list)
    for example in examples:
        grouped[example.pair_id].append(example)
    qualifying = [
        pair
        for pair in grouped.values()
        if len(pair) >= 2 and len({ex.target_action for ex in pair}) > 1
    ]
    if not qualifying:
        return 0.0
    separated = 0
    for pair in qualifying:
        if all(
            predictions[example.example_id] == example.target_action for example in pair
        ):
            separated += 1
    return separated / len(qualifying)


def _barge_in_recovery_time(
    examples: list[Example],
    predictions: dict[str, str],
    step_predictions: dict[str, list[str]] | None = None,
) -> float:
    recovery_times: list[int] = []
    for example in examples:
        if example.target_action != "STOP_SPEAKING":
            continue
        interrupt_indices = [
            idx
            for idx, turn in enumerate(example.turns)
            if turn.user_audio_state == "interrupting"
        ]
        if not interrupt_indices:
            continue
        interrupt_index = interrupt_indices[0]
        if step_predictions and example.example_id in step_predictions:
            steps = step_predictions[example.example_id]
            predicted_index = next(
                (
                    idx
                    for idx in range(
                        interrupt_index, min(len(steps), len(example.turns))
                    )
                    if steps[idx] == "STOP_SPEAKING"
                ),
                None,
            )
            if predicted_index is not None:
                recovery_times.append(
                    example.turns[predicted_index].t_ms
                    - example.turns[interrupt_index].t_ms
                )
            else:
                recovery_times.append(
                    example.turns[-1].t_ms
                    + example.turns[-1].dt_ms
                    - example.turns[interrupt_index].t_ms
                )
        elif predictions.get(example.example_id) == "STOP_SPEAKING":
            recovery_times.append(
                example.critical_turn.t_ms - example.turns[interrupt_index].t_ms
            )
        else:
            recovery_times.append(
                example.turns[-1].t_ms
                + example.turns[-1].dt_ms
                - example.turns[interrupt_index].t_ms
            )
    if not recovery_times:
        return 0.0
    return sum(recovery_times) / len(recovery_times)


def compute_metrics(
    examples: list[Example],
    predictions: dict[str, str],
    transcript_alias_accuracy: float | None = None,
    step_predictions: dict[str, list[str]] | None = None,
) -> dict[str, float]:
    all_pairs = [
        (predictions[example.example_id], example.target_action) for example in examples
    ]
    alias_ids = _alias_pair_ids(examples)
    alias_examples = [example for example in examples if example.pair_id in alias_ids]
    alias_pairs = [
        (predictions[example.example_id], example.target_action)
        for example in alias_examples
    ]
    wait_speak_examples = [
        example
        for example in examples
        if example.target_action in {"WAIT", "SPEAK"}
        or predictions[example.example_id] in {"WAIT", "SPEAK"}
    ]
    interrupt = [
        example for example in examples if example.target_action == "STOP_SPEAKING"
    ]
    tool = [
        example
        for example in examples
        if example.task_family
        in {
            "async_tool_weaving",
            "background_result_integration",
            "approval_interruption",
        }
    ]
    temporal_aliasing_accuracy = _accuracy(alias_pairs)
    baseline_alias = (
        temporal_aliasing_accuracy
        if transcript_alias_accuracy is None
        else transcript_alias_accuracy
    )
    return {
        "temporal_aliasing_accuracy": temporal_aliasing_accuracy,
        "paired_separation_rate": _paired_separation_rate(examples, predictions),
        "action_accuracy": _accuracy(all_pairs),
        "wait_vs_speak_accuracy": _accuracy(
            (predictions[example.example_id], example.target_action)
            for example in wait_speak_examples
        ),
        "false_interrupt_rate": _false_interrupt_rate(examples, predictions),
        "missed_interrupt_rate": (
            sum(
                1
                for example in interrupt
                if predictions[example.example_id] != "STOP_SPEAKING"
            )
            / len(interrupt)
            if interrupt
            else 0.0
        ),
        "barge_in_recovery_time": _barge_in_recovery_time(
            examples, predictions, step_predictions
        ),
        "clarification_timing_score": _clarification_timing_score(
            examples, predictions
        ),
        "tool_weaving_score": _tool_weaving_score(tool, predictions),
        **compute_sequence_metrics(examples, step_predictions),
        "turn_based_baseline_delta": temporal_aliasing_accuracy - baseline_alias,
    }


def compute_sequence_metrics(
    examples: list[Example],
    step_predictions: dict[str, list[str]] | None,
) -> dict[str, float]:
    target_latencies, target_misses = _target_onset_latencies(
        examples, step_predictions
    )
    premature_rate, premature_ms, premature_timestep_rate = _premature_action_stats(
        examples, step_predictions
    )
    stop_latency = _stop_latency_ms(examples, step_predictions)
    tool_resume_latency = _tool_resume_latency_ms(examples, step_predictions)
    metrics = {
        "trajectory_action_accuracy": _trajectory_action_accuracy(
            examples, step_predictions
        ),
        "sequence_action_accuracy": _trajectory_action_accuracy(
            examples, step_predictions
        ),
        "premature_action_rate": premature_rate,
        "premature_action_timestep_rate": premature_timestep_rate,
        "premature_action_ms": premature_ms,
        "action_latency_ms": sum(target_latencies) / len(target_latencies)
        if target_latencies
        else 0.0,
        "target_onset_latency_ms": sum(target_latencies) / len(target_latencies)
        if target_latencies
        else 0.0,
        "missed_target_rate": target_misses,
        "stop_latency_ms": stop_latency,
        "barge_in_recovery_latency_ms": stop_latency,
        "premature_clarification_rate": _premature_clarification_rate(
            examples, step_predictions
        ),
        "tool_resume_latency_ms": tool_resume_latency,
    }
    return metrics


def _trajectory_action_accuracy(
    examples: list[Example], step_predictions: dict[str, list[str]] | None
) -> float:
    if not step_predictions:
        return 0.0
    correct = 0
    total = 0
    for example in examples:
        predicted_steps = step_predictions.get(example.example_id, [])
        for index, turn in enumerate(example.turns):
            if index >= len(predicted_steps):
                continue
            correct += int(predicted_steps[index] == turn.target_action)
            total += 1
    return correct / total if total else 0.0


def _target_onset_latencies(
    examples: list[Example],
    step_predictions: dict[str, list[str]] | None,
) -> tuple[list[int], float]:
    if not step_predictions:
        return [], 0.0
    latencies: list[int] = []
    missed = 0
    eligible = 0
    for example in examples:
        onset = _first_target_onset(example)
        if onset is None:
            continue
        eligible += 1
        target_index, target = onset
        predicted_steps = step_predictions.get(example.example_id, [])
        predicted_index = next(
            (
                index
                for index in range(
                    target_index, min(len(predicted_steps), len(example.turns))
                )
                if predicted_steps[index] == target
            ),
            None,
        )
        target_time = example.turns[target_index].t_ms
        if predicted_index is None:
            missed += 1
            latencies.append(
                example.turns[-1].t_ms + example.turns[-1].dt_ms - target_time
            )
        else:
            latencies.append(example.turns[predicted_index].t_ms - target_time)
    return latencies, missed / eligible if eligible else 0.0


def _first_target_onset(
    example: Example, target_action: str | None = None
) -> tuple[int, str] | None:
    for index, turn in enumerate(example.turns):
        if turn.target_action == "WAIT":
            continue
        if target_action is not None and turn.target_action != target_action:
            continue
        return index, turn.target_action
    return None


def _premature_action_stats(
    examples: list[Example],
    step_predictions: dict[str, list[str]] | None,
) -> tuple[float, float, float]:
    if not step_predictions:
        return 0.0, 0.0, 0.0
    examples_with_onset = 0
    examples_with_premature = 0
    early_by_ms: list[int] = []
    premature_slots = 0
    pre_onset_slots = 0
    for example in examples:
        onset = _first_target_onset(example)
        if onset is None:
            continue
        examples_with_onset += 1
        onset_index, _ = onset
        predicted_steps = step_predictions.get(example.example_id, [])
        first_premature: int | None = None
        for index in range(
            0, min(onset_index, len(predicted_steps), len(example.turns))
        ):
            if example.turns[index].target_action == "WAIT":
                pre_onset_slots += 1
                if predicted_steps[index] in ACTIONFUL_ACTIONS:
                    premature_slots += 1
                    if first_premature is None:
                        first_premature = index
        if first_premature is not None:
            examples_with_premature += 1
            early_by_ms.append(
                example.turns[onset_index].t_ms - example.turns[first_premature].t_ms
            )
    return (
        examples_with_premature / examples_with_onset if examples_with_onset else 0.0,
        sum(early_by_ms) / len(early_by_ms) if early_by_ms else 0.0,
        premature_slots / pre_onset_slots if pre_onset_slots else 0.0,
    )


def _stop_latency_ms(
    examples: list[Example], step_predictions: dict[str, list[str]] | None
) -> float:
    stop_examples = [
        example for example in examples if example.target_action == "STOP_SPEAKING"
    ]
    if not stop_examples:
        return 0.0
    return _barge_in_recovery_time(stop_examples, {}, step_predictions)


def _premature_clarification_rate(
    examples: list[Example],
    step_predictions: dict[str, list[str]] | None,
) -> float:
    if not step_predictions:
        return 0.0
    relevant = [
        example
        for example in examples
        if _first_target_onset(example, "ASK_CLARIFICATION") is not None
    ]
    if not relevant:
        return 0.0
    premature = 0
    for example in relevant:
        onset = _first_target_onset(example, "ASK_CLARIFICATION")
        if onset is None:
            continue
        onset_index, _ = onset
        predicted_steps = step_predictions.get(example.example_id, [])
        premature += int("ASK_CLARIFICATION" in predicted_steps[:onset_index])
    return premature / len(relevant)


def _tool_resume_latency_ms(
    examples: list[Example],
    step_predictions: dict[str, list[str]] | None,
) -> float:
    if not step_predictions:
        return 0.0
    latencies: list[int] = []
    for example in examples:
        onset = _first_target_onset(example, "RESUME_WITH_RESULT")
        if onset is None:
            continue
        onset_index, _ = onset
        predicted_steps = step_predictions.get(example.example_id, [])
        predicted_index = next(
            (
                index
                for index in range(
                    onset_index, min(len(predicted_steps), len(example.turns))
                )
                if predicted_steps[index] == "RESUME_WITH_RESULT"
            ),
            None,
        )
        target_time = example.turns[onset_index].t_ms
        if predicted_index is None:
            latencies.append(
                example.turns[-1].t_ms + example.turns[-1].dt_ms - target_time
            )
        else:
            latencies.append(example.turns[predicted_index].t_ms - target_time)
    return sum(latencies) / len(latencies) if latencies else 0.0


def _false_interrupt_rate(
    examples: list[Example], predictions: dict[str, str]
) -> float:
    non_intrusive_targets = [
        example
        for example in examples
        if example.target_action in {"WAIT", "BACKCHANNEL"}
    ]
    if not non_intrusive_targets:
        return 0.0
    return sum(
        1
        for example in non_intrusive_targets
        if predictions[example.example_id] in INTRUSIVE_ACTIONS
    ) / len(non_intrusive_targets)


def _clarification_timing_score(
    examples: list[Example], predictions: dict[str, str]
) -> float:
    relevant = [
        example
        for example in examples
        if example.task_family
        in {"clarification_timing", "visual_cue_trigger", "backchannel_timing"}
        or example.target_action in {"ASK_CLARIFICATION", "WAIT", "BACKCHANNEL"}
    ]
    if not relevant:
        return 0.0
    correct = 0
    for example in relevant:
        prediction = predictions[example.example_id]
        if example.target_action == "ASK_CLARIFICATION":
            correct += int(prediction == "ASK_CLARIFICATION")
        elif example.target_action == "BACKCHANNEL":
            correct += int(prediction == "BACKCHANNEL")
        elif example.target_action == "WAIT":
            correct += int(prediction in {"WAIT", "BACKCHANNEL"})
        else:
            correct += int(prediction == example.target_action)
    return correct / len(relevant)


def _tool_weaving_score(examples: list[Example], predictions: dict[str, str]) -> float:
    if not examples:
        return 0.0
    correct = 0
    for example in examples:
        prediction = predictions[example.example_id]
        if example.target_action == "WAIT":
            correct += int(prediction in {"WAIT", "BACKCHANNEL"})
        else:
            correct += int(prediction == example.target_action)
    return correct / len(examples)


def _predict(examples: list[Example], predictor: Predictor) -> dict[str, str]:
    return {example.example_id: predictor.predict_one(example) for example in examples}


def _prefix_example(example: Example, timestep: int) -> Example:
    turns = example.turns[: timestep + 1]
    transcript = " ".join(
        turn.user_text_delta.strip() for turn in turns if turn.user_text_delta.strip()
    )
    return replace(
        example,
        example_id=f"{example.example_id}:prefix:{timestep}",
        flattened_transcript=transcript,
        critical_timestep=timestep,
        turns=turns,
    )


def _predict_steps(
    examples: list[Example], predictor: Predictor
) -> dict[str, list[str]]:
    if hasattr(predictor, "predict_steps"):
        return {
            example.example_id: list(getattr(predictor, "predict_steps")(example))
            for example in examples
        }
    return {
        example.example_id: [
            predictor.predict_one(_prefix_example(example, timestep))
            for timestep in range(len(example.turns))
        ]
        for example in examples
    }


def _transcript_oracle_alias_accuracy(examples: list[Example]) -> float:
    grouped: dict[str, Counter[str]] = defaultdict(Counter)
    for example in examples:
        grouped[example.flattened_transcript][example.target_action] += 1
    correct = 0
    total = 0
    for counts in grouped.values():
        correct += max(counts.values())
        total += sum(counts.values())
    return correct / total if total else 0.0


def _metric_breakdown(
    examples: list[Example],
    predictions: dict[str, str],
    step_predictions: dict[str, list[str]],
    key: str,
    transcript_predictions: dict[str, str],
    transcript_step_predictions: dict[str, list[str]],
) -> dict[str, dict[str, float]]:
    groups: dict[str, list[Example]] = defaultdict(list)
    for example in examples:
        groups[getattr(example, key)].append(example)
    return {
        name: compute_metrics(
            group,
            predictions,
            compute_metrics(group, transcript_predictions)[
                "temporal_aliasing_accuracy"
            ],
            step_predictions,
        )
        for name, group in sorted(groups.items())
    }


def _eval_examples(examples: list[Example], eval_split: str) -> list[Example]:
    if eval_split == "all":
        return examples
    split_examples = [example for example in examples if example.split == eval_split]
    if not split_examples:
        raise ValueError(f"no examples for eval split {eval_split!r}; use --eval-split all or a present split")
    return split_examples


def build_scorecard(
    *,
    examples: list[Example],
    predictor: Predictor,
    suite: str,
    baseline_name: str,
    eval_split: str = "test",
    feature_examples: list[Example] | None = None,
    ablations: tuple[str, ...] = (),
) -> dict[str, Any]:
    scored_examples = _eval_examples(examples, eval_split)
    prediction_examples = (
        _eval_examples(feature_examples, eval_split)
        if feature_examples
        else scored_examples
    )
    predictions = _predict(prediction_examples, predictor)
    step_predictions = _predict_steps(prediction_examples, predictor)
    transcript = TranscriptMajorityBaseline().fit(
        [example for example in examples if example.split == "train"]
    )
    transcript_predictions = _predict(scored_examples, transcript)
    transcript_step_predictions = _predict_steps(scored_examples, transcript)
    transcript_alias_accuracy = compute_metrics(
        scored_examples,
        transcript_predictions,
        step_predictions=transcript_step_predictions,
    )["temporal_aliasing_accuracy"]
    transcript_nb = TranscriptNaiveBayesBaseline().fit(
        [example for example in examples if example.split == "train"]
    )
    transcript_nb_predictions = _predict(scored_examples, transcript_nb)
    transcript_nb_step_predictions = _predict_steps(scored_examples, transcript_nb)
    transcript_nb_metrics = compute_metrics(
        scored_examples,
        transcript_nb_predictions,
        step_predictions=transcript_nb_step_predictions,
    )
    metrics = compute_metrics(
        scored_examples, predictions, transcript_alias_accuracy, step_predictions
    )
    metrics["transcript_oracle_temporal_aliasing_accuracy"] = (
        _transcript_oracle_alias_accuracy(scored_examples)
    )
    metrics["delta_vs_transcript_oracle"] = (
        metrics["temporal_aliasing_accuracy"]
        - metrics["transcript_oracle_temporal_aliasing_accuracy"]
    )
    metrics["transcript_nb_temporal_aliasing_accuracy"] = transcript_nb_metrics[
        "temporal_aliasing_accuracy"
    ]
    metrics["delta_vs_transcript_nb"] = (
        metrics["temporal_aliasing_accuracy"]
        - metrics["transcript_nb_temporal_aliasing_accuracy"]
    )
    failures = [
        {
            "example_id": example.example_id,
            "pair_id": example.pair_id,
            "task_family": example.task_family,
            "split": example.split,
            "target_action": example.target_action,
            "predicted_action": predictions[example.example_id],
            "predicted_trajectory": step_predictions.get(example.example_id, []),
            "flattened_transcript": example.flattened_transcript,
        }
        for example in scored_examples
        if predictions[example.example_id] != example.target_action
    ][:25]
    return {
        "run_id": datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"),
        "model": baseline_name,
        "architecture": getattr(predictor, "architecture", baseline_name),
        "suite": suite,
        "eval_split": eval_split if scored_examples != examples else "all",
        "ablations": list(ablations),
        "ablation_name": ablation_name(ablations),
        "metrics": metrics,
        "transcript_upper_bound": {
            "temporal_aliasing_accuracy": metrics[
                "transcript_oracle_temporal_aliasing_accuracy"
            ],
            "note": "Oracle transcript-only upper bound over the scored split; it may choose the best single action per identical transcript but cannot separate pair members.",
        },
        "transcript_naive_bayes": {
            "metrics": transcript_nb_metrics,
        },
        "by_task_family": _metric_breakdown(
            scored_examples,
            predictions,
            step_predictions,
            "task_family",
            transcript_predictions,
            transcript_step_predictions,
        ),
        "by_split": _metric_breakdown(
            scored_examples,
            predictions,
            step_predictions,
            "split",
            transcript_predictions,
            transcript_step_predictions,
        ),
        "failure_examples": failures,
    }


class MicroTurnCheckpointPredictor:
    name = "microturn_tiny"

    def __init__(self, checkpoint_path: str | Path) -> None:
        self.checkpoint_path = Path(checkpoint_path)
        checkpoint = torch.load(
            self.checkpoint_path, map_location="cpu", weights_only=True
        )
        self.vocab = checkpoint["vocab"]
        config = checkpoint["model_config"]
        self.architecture = str(config.get("architecture", "gru"))
        self.name = str(
            checkpoint.get("model_name", f"microturn_tiny_{self.architecture}")
        )
        self.model = make_model_from_vocab(
            self.vocab,
            field_embedding_dim=int(config["field_embedding_dim"]),
            text_embedding_dim=int(config["text_embedding_dim"]),
            hidden_size=int(config["hidden_size"]),
            dropout=0.0,
            architecture=self.architecture,
            attention_heads=int(config.get("attention_heads", 4)),
            transformer_layers=int(config.get("transformer_layers", 2)),
            max_positions=int(config.get("max_positions", 256)),
        )
        self.model.load_state_dict(checkpoint["state_dict"])
        self.model.eval()
        raw_id_to_label = checkpoint.get("id_to_label")
        if raw_id_to_label:
            self.id_to_label = {
                int(index): label for index, label in raw_id_to_label.items()
            }
        else:
            self.id_to_label = {
                index: label for label, index in self.vocab["labels"].items()
            }
        train_config = checkpoint.get("train_config", {})
        self.ablations = normalize_ablations(train_config.get("ablations"))
        self.max_seq_len = int(train_config.get("max_seq_len", 128))

    def predict_one(self, example: Example) -> str:
        encoded_example = ablate_example(example, self.ablations)
        encoded = encode_example(
            example_to_dict(encoded_example), self.vocab, max_seq_len=self.max_seq_len
        )
        with torch.no_grad():
            logits = self.model(
                encoded["field_ids"].unsqueeze(0),
                encoded["text_ids"].unsqueeze(0),
                encoded["numeric"].unsqueeze(0),
                torch.tensor([encoded["length"]], dtype=torch.long),
            )
        label_id = int(torch.argmax(logits, dim=-1).item())
        return self.id_to_label[label_id]

    def predict_steps(self, example: Example) -> list[str]:
        encoded_example = ablate_example(example, self.ablations)
        encoded = encode_example(
            example_to_dict(encoded_example), self.vocab, max_seq_len=self.max_seq_len
        )
        with torch.no_grad():
            logits = self.model.sequence_logits(
                encoded["field_ids"].unsqueeze(0),
                encoded["text_ids"].unsqueeze(0),
                encoded["numeric"].unsqueeze(0),
            )
        label_ids = torch.argmax(logits[0, : encoded["length"]], dim=-1).tolist()
        return [self.id_to_label[int(label_id)] for label_id in label_ids]


def _write_example_trace(
    *,
    examples: list[Example],
    predictions: dict[str, str],
    step_predictions: dict[str, list[str]],
    transcript_predictions: dict[str, str],
    transcript_step_predictions: dict[str, list[str]],
    out_path: Path,
) -> None:
    grouped: dict[str, list[Example]] = defaultdict(list)
    for example in examples:
        grouped[example.pair_id].append(example)
    selected = next(
        (
            pair
            for pair in grouped.values()
            if len(pair) >= 2
            and len({example.flattened_transcript for example in pair}) == 1
        ),
        None,
    )
    if selected is None:
        return
    trace_path = out_path.parent / "example_trace.jsonl"
    rows = []
    for example in selected[:2]:
        payload = example_to_dict(example)
        payload["predicted_action"] = predictions[example.example_id]
        payload["baseline_prediction"] = transcript_predictions[example.example_id]
        predicted_steps = step_predictions[example.example_id]
        baseline_steps = transcript_step_predictions[example.example_id]
        critical = payload["critical_timestep"]
        payload["timesteps"][critical]["predicted_action"] = predictions[
            example.example_id
        ]
        payload["timesteps"][critical]["baseline_action"] = transcript_predictions[
            example.example_id
        ]
        payload["turns"][critical]["predicted_action"] = predictions[example.example_id]
        payload["turns"][critical]["baseline_action"] = transcript_predictions[
            example.example_id
        ]
        for index, turn in enumerate(payload["timesteps"]):
            turn["predicted_action"] = predicted_steps[index]
            turn["baseline_action"] = baseline_steps[index]
            turn["prediction_correct"] = predicted_steps[index] == turn["target_action"]
            turn["baseline_correct"] = baseline_steps[index] == turn["target_action"]
        rows.append(payload)
    trace_path.write_text(
        "\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n",
        encoding="utf-8",
    )


def load_suite(suite: str, data_path: str | None, *, seed: int = 7) -> list[Example]:
    if data_path:
        return read_jsonl(data_path)
    return generate_examples(suite, seed=seed)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate nanoIM baselines/checkpoints and write a JSON scorecard."
    )
    parser.add_argument(
        "--baseline",
        choices=("transcript", "transcript_nb", "rule", "field_lookup"),
        default="transcript",
    )
    parser.add_argument("--suite", default="mini")
    parser.add_argument(
        "--seed",
        type=int,
        default=7,
        help="Seed for generated stochastic suites when --data is omitted.",
    )
    parser.add_argument("--data", default=None, help="Optional generated JSONL path.")
    parser.add_argument("--out", required=True, help="Output scorecard JSON path.")
    parser.add_argument(
        "--checkpoint", default=None, help="Micro-turn model checkpoint path."
    )
    parser.add_argument(
        "--eval-split",
        default="test",
        help="Split used for headline metrics, or 'all'.",
    )
    parser.add_argument(
        "--ablate",
        action="append",
        default=[],
        help="Mask an input stream for this evaluation. Repeat or pass comma-separated values.",
    )
    args = parser.parse_args()
    eval_ablations = normalize_ablations(args.ablate)
    examples = load_suite(args.suite, args.data, seed=args.seed)
    feature_examples = ablate_examples(examples, eval_ablations)
    train_examples = [example for example in examples if example.split == "train"]
    if args.checkpoint:
        predictor = MicroTurnCheckpointPredictor(args.checkpoint)
    else:
        predictor = build_baseline(args.baseline, train_examples)
    scorecard = build_scorecard(
        examples=examples,
        predictor=predictor,
        suite=args.suite,
        baseline_name=predictor.name,
        eval_split=args.eval_split,
        feature_examples=feature_examples,
        ablations=eval_ablations,
    )
    if args.checkpoint:
        scorecard["checkpoint"] = args.checkpoint
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(scorecard, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    scored_examples = _eval_examples(examples, args.eval_split)
    prediction_examples = _eval_examples(feature_examples, args.eval_split)
    predictions = _predict(prediction_examples, predictor)
    step_predictions = _predict_steps(prediction_examples, predictor)
    transcript = TranscriptMajorityBaseline().fit(train_examples)
    transcript_predictions = _predict(scored_examples, transcript)
    transcript_step_predictions = _predict_steps(scored_examples, transcript)
    _write_example_trace(
        examples=scored_examples,
        predictions=predictions,
        step_predictions=step_predictions,
        transcript_predictions=transcript_predictions,
        transcript_step_predictions=transcript_step_predictions,
        out_path=output,
    )
    print(f"wrote scorecard to {args.out}")


if __name__ == "__main__":
    main()
