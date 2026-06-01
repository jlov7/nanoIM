"""Input-field occlusion analysis on the hard-suite test split.

The committed full-model checkpoints (GRU + Transformer) are evaluated with
each input field blanked at inference time. No retraining. The TAA drop
measures how much each architecture relies on each field at decision time.

This is different from the no_X retraining ablations under runs/, which
let the model adapt to the missing field during training. Occlusion at
inference asks the sharper question: which fields does the *trained* model
actually consult when it has to decide?
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from nanoim.ablations import VALID_ABLATIONS, ablate_examples
from nanoim.eval import MicroTurnCheckpointPredictor, compute_metrics
from nanoim.schema import Example, read_jsonl


def _evaluate(predictor: Any, examples: list[Example]) -> dict[str, float]:
    predictions = {e.example_id: predictor.predict_one(e) for e in examples}
    metrics = compute_metrics(examples, predictions)
    return {
        "temporal_aliasing_accuracy": float(metrics["temporal_aliasing_accuracy"]),
        "paired_separation_rate": float(metrics["paired_separation_rate"]),
        "action_accuracy": float(metrics["action_accuracy"]),
        "n_examples": len(examples),
    }


def run_occlusion(
    *,
    data_path: Path,
    checkpoints: dict[str, Path],
    out: Path,
) -> dict[str, Any]:
    test_examples = [e for e in read_jsonl(data_path) if e.split == "test"]
    if not test_examples:
        raise RuntimeError(f"no test examples in {data_path}")

    results: dict[str, dict[str, dict[str, float]]] = {}
    for arch, checkpoint_path in checkpoints.items():
        if not checkpoint_path.exists():
            print(
                f"[occlusion] skipping {arch}: checkpoint missing at {checkpoint_path}"
            )
            continue
        predictor = MicroTurnCheckpointPredictor(checkpoint_path)
        baseline = _evaluate(predictor, test_examples)
        results[arch] = {"baseline": baseline}

        for ablation in VALID_ABLATIONS:
            ablated = ablate_examples(test_examples, [ablation])
            score = _evaluate(predictor, ablated)
            score["taa_drop"] = (
                baseline["temporal_aliasing_accuracy"]
                - score["temporal_aliasing_accuracy"]
            )
            score["paired_separation_drop"] = (
                baseline["paired_separation_rate"] - score["paired_separation_rate"]
            )
            results[arch][ablation] = score
            field = ablation.replace("no_", "")
            print(
                f"[occlusion] {arch:12s} {field:14s} "
                f"TAA={score['temporal_aliasing_accuracy']:.3f} "
                f"(drop {score['taa_drop']:+.3f})  "
                f"paired={score['paired_separation_rate']:.3f} "
                f"(drop {score['paired_separation_drop']:+.3f})"
            )

    importance: list[dict[str, Any]] = []
    for arch, arch_results in results.items():
        for ablation in VALID_ABLATIONS:
            if ablation not in arch_results:
                continue
            importance.append(
                {
                    "architecture": arch,
                    "field": ablation.replace("no_", ""),
                    "taa_drop": arch_results[ablation]["taa_drop"],
                    "paired_separation_drop": arch_results[ablation][
                        "paired_separation_drop"
                    ],
                }
            )
    importance.sort(key=lambda row: (-row["taa_drop"], -row["paired_separation_drop"]))

    summary = {
        "data_path": str(data_path),
        "split": "test",
        "n_test_examples": len(test_examples),
        "checkpoints": {arch: str(path) for arch, path in checkpoints.items()},
        "results": results,
        "importance_ranking": importance,
        "note": (
            "Same trained checkpoints (no retraining). Each input field is "
            "replaced with its default empty value across the entire hard-suite "
            "test split, then the model is evaluated. The TAA drop and paired-"
            "separation drop measure how much each architecture relies on that "
            "field at inference time. Compare against the no_X retraining "
            "ablations in reports/hard_sweep.json to see which fields the model "
            "can compensate for in training versus which are load-bearing at "
            "inference."
        ),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"\nwrote occlusion analysis to {out}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Input-field occlusion analysis on hard-suite test split."
    )
    parser.add_argument("--data", default="data/hard.jsonl", type=Path)
    parser.add_argument(
        "--gru-checkpoint",
        default="runs/hard/full/seed_7/best.pt",
        type=Path,
    )
    parser.add_argument(
        "--transformer-checkpoint",
        default="runs/transformer/hard/seed_7/best.pt",
        type=Path,
    )
    parser.add_argument("--out", default="reports/occlusion_analysis.json", type=Path)
    args = parser.parse_args()
    run_occlusion(
        data_path=args.data,
        checkpoints={
            "tiny_gru": args.gru_checkpoint,
            "tiny_transformer": args.transformer_checkpoint,
        },
        out=args.out,
    )


if __name__ == "__main__":
    main()
