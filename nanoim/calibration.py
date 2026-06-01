"""Confidence calibration audit for nanoIM micro-turn checkpoints."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from math import log
from pathlib import Path
from typing import Any

import torch

from nanoim.ablations import ablate_example
from nanoim.eval import MicroTurnCheckpointPredictor, load_suite
from nanoim.model import encode_example
from nanoim.schema import Example, example_to_dict


DEFAULT_THRESHOLDS = {
    "min_accuracy": 0.99,
    "max_expected_calibration_error": 0.10,
    "max_brier_score": 0.03,
    "max_negative_log_likelihood": 0.20,
}


def _eval_examples(examples: list[Example], split: str) -> list[Example]:
    if split == "all":
        return examples
    selected = [example for example in examples if example.split == split]
    return selected or examples


def _probabilities(predictor: MicroTurnCheckpointPredictor, example: Example) -> torch.Tensor:
    encoded_example = ablate_example(example, predictor.ablations)
    encoded = encode_example(example_to_dict(encoded_example), predictor.vocab, max_seq_len=predictor.max_seq_len)
    with torch.no_grad():
        logits = predictor.model(
            encoded["field_ids"].unsqueeze(0),
            encoded["text_ids"].unsqueeze(0),
            encoded["numeric"].unsqueeze(0),
            torch.tensor([encoded["length"]], dtype=torch.long),
        )
    return torch.softmax(logits[0], dim=-1)


def _ece(rows: list[dict[str, Any]], n_bins: int) -> tuple[float, list[dict[str, Any]]]:
    bins: list[list[dict[str, Any]]] = [[] for _ in range(n_bins)]
    for row in rows:
        index = min(n_bins - 1, int(float(row["confidence"]) * n_bins))
        bins[index].append(row)
    total = len(rows)
    ece = 0.0
    summary: list[dict[str, Any]] = []
    for index, items in enumerate(bins):
        lower = index / n_bins
        upper = (index + 1) / n_bins
        if items:
            accuracy = sum(1 for item in items if item["correct"]) / len(items)
            avg_confidence = sum(float(item["confidence"]) for item in items) / len(items)
            gap = abs(accuracy - avg_confidence)
            ece += (len(items) / total) * gap
        else:
            accuracy = avg_confidence = gap = 0.0
        summary.append(
            {
                "lower": lower,
                "upper": upper,
                "count": len(items),
                "accuracy": accuracy,
                "avg_confidence": avg_confidence,
                "abs_gap": gap,
            }
        )
    return ece, summary


def audit_calibration(
    *,
    checkpoint: Path,
    suite: str,
    data_path: Path | None = None,
    eval_split: str = "test",
    n_bins: int = 10,
    thresholds: dict[str, float] | None = None,
) -> dict[str, Any]:
    active_thresholds = dict(DEFAULT_THRESHOLDS if thresholds is None else thresholds)
    predictor = MicroTurnCheckpointPredictor(checkpoint)
    examples = _eval_examples(load_suite(suite, data_path.as_posix() if data_path else None), eval_split)
    label_to_id = {str(label): int(index) for label, index in predictor.vocab["labels"].items()}
    class_count = len(label_to_id)
    rows: list[dict[str, Any]] = []
    brier_sum = 0.0
    nll_sum = 0.0
    for example in examples:
        probs = _probabilities(predictor, example)
        target_index = label_to_id[example.target_action]
        predicted_index = int(torch.argmax(probs).item())
        predicted_action = predictor.id_to_label[predicted_index]
        confidence = float(probs[predicted_index].item())
        target_probability = max(float(probs[target_index].item()), 1e-12)
        brier_sum += sum(
            (float(probs[index].item()) - (1.0 if index == target_index else 0.0)) ** 2
            for index in range(class_count)
        )
        nll_sum += -log(target_probability)
        rows.append(
            {
                "example_id": example.example_id,
                "target_action": example.target_action,
                "predicted_action": predicted_action,
                "confidence": confidence,
                "target_probability": target_probability,
                "correct": predicted_action == example.target_action,
            }
        )
    ece, bins = _ece(rows, n_bins)
    accuracy = sum(1 for row in rows if row["correct"]) / len(rows) if rows else 0.0
    metrics = {
        "accuracy": accuracy,
        "expected_calibration_error": ece,
        "brier_score": brier_sum / len(rows) if rows else 0.0,
        "negative_log_likelihood": nll_sum / len(rows) if rows else 0.0,
        "mean_confidence": sum(float(row["confidence"]) for row in rows) / len(rows) if rows else 0.0,
    }
    failures = []
    if metrics["accuracy"] < active_thresholds["min_accuracy"]:
        failures.append("accuracy below calibration audit threshold")
    if metrics["expected_calibration_error"] > active_thresholds["max_expected_calibration_error"]:
        failures.append("expected calibration error above threshold")
    if metrics["brier_score"] > active_thresholds["max_brier_score"]:
        failures.append("Brier score above threshold")
    if metrics["negative_log_likelihood"] > active_thresholds["max_negative_log_likelihood"]:
        failures.append("negative log likelihood above threshold")
    return {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "pass" if not failures else "fail",
        "scope": (
            "Confidence calibration audit for a symbolic micro-turn checkpoint on a held-out split. "
            "It is not a natural-interaction calibration claim."
        ),
        "checkpoint": checkpoint.as_posix(),
        "suite": suite,
        "eval_split": eval_split,
        "n_examples": len(rows),
        "n_bins": n_bins,
        "thresholds": active_thresholds,
        "metrics": metrics,
        "bins": bins,
        "failure_examples": [row for row in rows if not row["correct"]][:25],
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit confidence calibration for a nanoIM checkpoint.")
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--suite", default="noisy")
    parser.add_argument("--data", type=Path, default=None)
    parser.add_argument("--eval-split", default="test")
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--out", type=Path, default=Path("reports/calibration_audit.json"))
    args = parser.parse_args()
    result = audit_calibration(
        checkpoint=args.checkpoint,
        suite=args.suite,
        data_path=args.data,
        eval_split=args.eval_split,
        n_bins=args.bins,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
