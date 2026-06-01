"""Bootstrap CIs and paired permutation tests on the hard-suite test split.

For every method (the four baselines plus the trained GRU and Transformer),
this computes per-example correctness vectors on the hard-suite test split
and runs a percentile bootstrap 95% confidence interval. For each
stream-aware method it also runs a two-sided paired permutation test
against the transcript-majority baseline. Both procedures are seeded.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from nanoim.baselines import (
    FieldLookupBaseline,
    RuleHarnessBaseline,
    TranscriptMajorityBaseline,
    TranscriptNaiveBayesBaseline,
)
from nanoim.eval import MicroTurnCheckpointPredictor
from nanoim.schema import Example, read_jsonl
from nanoim.statistics import bootstrap_ci, paired_permutation_test


def _correct_vector(predictor: Any, examples: list[Example]) -> list[float]:
    return [
        1.0 if predictor.predict_one(e) == e.target_action else 0.0 for e in examples
    ]


def _paired_separation_vector(examples: list[Example], predictor: Any) -> list[float]:
    grouped: dict[str, list[Example]] = defaultdict(list)
    for e in examples:
        grouped[e.pair_id].append(e)
    out: list[float] = []
    for pair in grouped.values():
        if len(pair) != 2:
            continue
        all_correct = all(predictor.predict_one(e) == e.target_action for e in pair)
        out.append(1.0 if all_correct else 0.0)
    return out


def run_statistical_tests(
    *,
    data_path: Path,
    checkpoint_path: Path,
    transformer_path: Path,
    out: Path,
    n_resamples: int = 10_000,
    seed: int = 7,
) -> dict[str, Any]:
    all_examples = read_jsonl(data_path)
    train = [e for e in all_examples if e.split == "train"]
    test = [e for e in all_examples if e.split == "test"]
    if not train or not test:
        raise RuntimeError(
            f"missing train ({len(train)}) or test ({len(test)}) split in {data_path}"
        )

    methods: dict[str, Any] = {
        "transcript_majority": TranscriptMajorityBaseline().fit(train),
        "transcript_naive_bayes": TranscriptNaiveBayesBaseline().fit(train),
        "rule_harness": RuleHarnessBaseline().fit(train),
        "field_lookup": FieldLookupBaseline().fit(train),
        "tiny_gru": MicroTurnCheckpointPredictor(checkpoint_path),
        "tiny_transformer": MicroTurnCheckpointPredictor(transformer_path),
    }

    correctness: dict[str, list[float]] = {
        name: _correct_vector(method, test) for name, method in methods.items()
    }
    paired: dict[str, list[float]] = {
        name: _paired_separation_vector(test, method)
        for name, method in methods.items()
    }

    confidence_intervals: dict[str, dict[str, dict[str, float]]] = {}
    for name in methods:
        confidence_intervals[name] = {
            "temporal_aliasing_accuracy": bootstrap_ci(
                correctness[name], n_resamples=n_resamples, seed=seed
            ),
            "paired_separation_rate": bootstrap_ci(
                paired[name], n_resamples=n_resamples, seed=seed
            ),
        }

    stream_aware = ["rule_harness", "field_lookup", "tiny_gru", "tiny_transformer"]
    tests: dict[str, dict[str, dict[str, float]]] = {}
    for name in stream_aware:
        tests[name] = {
            "vs_transcript_majority_taa": paired_permutation_test(
                correctness[name],
                correctness["transcript_majority"],
                n_resamples=n_resamples,
                seed=seed,
            ),
            "vs_transcript_majority_paired_separation": paired_permutation_test(
                paired[name],
                paired["transcript_majority"],
                n_resamples=n_resamples,
                seed=seed,
            ),
        }

    result = {
        "data_path": str(data_path),
        "split": "test",
        "n_test_examples": len(test),
        "n_alias_pairs": len(paired["transcript_majority"]),
        "confidence_intervals_95pct": confidence_intervals,
        "paired_permutation_tests": tests,
        "seed": seed,
        "n_resamples": n_resamples,
        "note": (
            "Percentile bootstrap 95% confidence intervals and two-sided paired "
            "permutation tests on per-example correctness from the hard-suite "
            "test split. Tests compare each stream-aware method against the "
            "transcript-majority baseline. Both procedures are seeded so the "
            "p-values and CIs are bit-reproducible. A p-value of 0.0000 means "
            "no resample of the 10,000 was as extreme as the observed difference; "
            "this is consistent with p < 1e-4 under the null."
        ),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bootstrap CIs and paired permutation tests on hard-suite test split."
    )
    parser.add_argument("--data", default="data/hard.jsonl", type=Path)
    parser.add_argument(
        "--checkpoint", default="runs/hard/full/seed_7/best.pt", type=Path
    )
    parser.add_argument(
        "--transformer",
        default="runs/transformer/hard/seed_7/best.pt",
        type=Path,
    )
    parser.add_argument("--out", default="reports/statistical_tests.json", type=Path)
    parser.add_argument("--n-resamples", default=10_000, type=int)
    parser.add_argument("--seed", default=7, type=int)
    args = parser.parse_args()
    result = run_statistical_tests(
        data_path=args.data,
        checkpoint_path=args.checkpoint,
        transformer_path=args.transformer,
        out=args.out,
        n_resamples=args.n_resamples,
        seed=args.seed,
    )
    summary = {
        "tiny_gru_taa_ci": result["confidence_intervals_95pct"]["tiny_gru"][
            "temporal_aliasing_accuracy"
        ],
        "transcript_majority_taa_ci": result["confidence_intervals_95pct"][
            "transcript_majority"
        ]["temporal_aliasing_accuracy"],
        "rule_harness_vs_majority_p": result["paired_permutation_tests"][
            "rule_harness"
        ]["vs_transcript_majority_taa"]["p_value"],
        "tiny_gru_vs_majority_p": result["paired_permutation_tests"]["tiny_gru"][
            "vs_transcript_majority_taa"
        ]["p_value"],
        "tiny_transformer_vs_majority_p": result["paired_permutation_tests"][
            "tiny_transformer"
        ]["vs_transcript_majority_taa"]["p_value"],
    }
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
