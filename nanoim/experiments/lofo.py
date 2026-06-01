"""Leave-one-family-out generalization experiment for nanoIM.

For each of the ten task families, this trains a fresh tiny GRU on hard-suite
data with that family completely removed, then evaluates the trained model
and three baselines on the held-out family. The result is honest evidence
about which methods generalize to interaction structures they did not see
during training:

- Rule harness: invariant by construction (its `fit` is a no-op), so it
  generalizes trivially.
- Field-lookup table: memorizes per-family stream keys, so it collapses on
  held-out families it has no key for.
- Tiny GRU: typically learns family-specific patterns and collapses.
- Transcript majority: a sanity floor.

The point is NOT that the learned model wins. It is that the representation
gap is what generalizes (the invariant rule harness), and that the trained
model honestly does not.
"""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from nanoim.baselines import (
    FieldLookupBaseline,
    RuleHarnessBaseline,
    TranscriptMajorityBaseline,
)
from nanoim.constants import TASK_FAMILIES
from nanoim.eval import MicroTurnCheckpointPredictor, compute_metrics
from nanoim.schema import Example, read_jsonl, write_jsonl
from nanoim.train import train_from_mapping


def _evaluate(predictor: Any, examples: list[Example]) -> dict[str, float]:
    predictions = {e.example_id: predictor.predict_one(e) for e in examples}
    metrics = compute_metrics(examples, predictions)
    return {
        "temporal_aliasing_accuracy": float(metrics["temporal_aliasing_accuracy"]),
        "paired_separation_rate": float(metrics["paired_separation_rate"]),
        "action_accuracy": float(metrics["action_accuracy"]),
        "n_examples": len(examples),
    }


def _hard_overrides(*, data_path: Path, run_dir: Path, epochs: int) -> dict[str, Any]:
    return {
        "data_path": str(data_path),
        "run_dir": str(run_dir),
        "seed": 7,
        "epochs": epochs,
        "batch_size": 32,
        "learning_rate": 0.001,
        "weight_decay": 0.01,
        "field_embedding_dim": 12,
        "text_embedding_dim": 16,
        "hidden_size": 96,
        "dropout": 0.05,
        "max_seq_len": 128,
        "sequence_loss_weight": 0.10,
        "checkpoint_metric": "val_temporal_aliasing_accuracy",
        "device": "auto",
        "train_split": "train",
        "val_split": "val",
        "ablations": [],
    }


def _transformer_overrides(*, data_path: Path, run_dir: Path, epochs: int) -> dict[str, Any]:
    return {
        "data_path": str(data_path),
        "run_dir": str(run_dir),
        "seed": 7,
        "epochs": epochs,
        "batch_size": 32,
        "learning_rate": 0.0005,
        "weight_decay": 0.01,
        "field_embedding_dim": 12,
        "text_embedding_dim": 16,
        "hidden_size": 96,
        "dropout": 0.05,
        "max_seq_len": 128,
        "sequence_loss_weight": 0.10,
        "checkpoint_metric": "val_temporal_aliasing_accuracy",
        "device": "auto",
        "train_split": "train",
        "val_split": "val",
        "ablations": [],
        "architecture": "transformer",
        "attention_heads": 4,
        "transformer_layers": 2,
        "max_positions": 256,
    }


def _eval_per_seed_aggregate(rows: list[dict[str, Any]]) -> dict[str, float]:
    if not rows:
        return {"mean": 0.0, "std": 0.0, "n_seeds": 0}
    values = [row["temporal_aliasing_accuracy"] for row in rows]
    mean = sum(values) / len(values)
    if len(values) > 1:
        var = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
        std = var ** 0.5
    else:
        std = 0.0
    paired = [row["paired_separation_rate"] for row in rows]
    paired_mean = sum(paired) / len(paired)
    return {
        "temporal_aliasing_accuracy_mean": mean,
        "temporal_aliasing_accuracy_std": std,
        "paired_separation_rate_mean": paired_mean,
        "n_seeds": len(values),
    }


def _train_and_eval(
    *,
    overrides_fn,
    seed: int,
    filtered_data: Path,
    family_dir: Path,
    family: str,
    arch_label: str,
    heldout_test: list[Example],
    epochs: int,
) -> tuple[dict[str, float], float]:
    run_dir = family_dir / f"{arch_label}_seed_{seed}"
    run_dir.mkdir(parents=True)
    overrides = overrides_fn(data_path=filtered_data, run_dir=run_dir, epochs=epochs)
    overrides["seed"] = seed
    start = time.time()
    train_from_mapping(overrides)
    elapsed = time.time() - start
    predictor = MicroTurnCheckpointPredictor(run_dir / "best.pt")
    return _evaluate(predictor, heldout_test), elapsed




def _noisy_overrides(*, data_path: Path, run_dir: Path, epochs: int) -> dict[str, Any]:
    return {
        "data_path": str(data_path),
        "run_dir": str(run_dir),
        "seed": 7,
        "epochs": epochs,
        "batch_size": 32,
        "learning_rate": 0.001,
        "weight_decay": 0.01,
        "field_embedding_dim": 16,
        "text_embedding_dim": 20,
        "hidden_size": 128,
        "dropout": 0.05,
        "max_seq_len": 128,
        "sequence_loss_weight": 0.10,
        "checkpoint_metric": "val_temporal_aliasing_accuracy",
        "device": "auto",
        "train_split": "train",
        "val_split": "val",
        "ablations": [],
    }


def _noisy_transformer_overrides(*, data_path: Path, run_dir: Path, epochs: int) -> dict[str, Any]:
    return {
        **_noisy_overrides(data_path=data_path, run_dir=run_dir, epochs=epochs),
        "learning_rate": 0.0005,
        "architecture": "transformer",
        "attention_heads": 4,
        "transformer_layers": 2,
        "max_positions": 256,
    }

def run_lofo(
    *,
    data_path: Path,
    out: Path,
    gru_epochs: int = 30,
    transformer_epochs: int = 40,
    gru_seeds: tuple[int, ...] = (3, 7, 11),
    transformer_seeds: tuple[int, ...] = (7,),
    suite: str = "hard",
) -> dict[str, Any]:
    if suite == "hard":
        gru_fn = _hard_overrides
        transformer_fn = _transformer_overrides
    elif suite == "noisy":
        gru_fn = _noisy_overrides
        transformer_fn = _noisy_transformer_overrides
    else:
        raise ValueError(f"unsupported suite: {suite!r} (expected hard or noisy)")
    all_examples = read_jsonl(data_path)
    if not all_examples:
        raise ValueError(f"no examples in {data_path}")

    per_family: list[dict[str, Any]] = []
    tmp_root = Path(tempfile.mkdtemp(prefix="lofo_"))

    try:
        for family in TASK_FAMILIES:
            heldout_test = [
                e for e in all_examples if e.task_family == family and e.split == "test"
            ]
            train_pool = [e for e in all_examples if e.task_family != family]
            train_pool_train = [e for e in train_pool if e.split == "train"]
            if not heldout_test or not train_pool_train:
                raise RuntimeError(
                    f"missing data for family {family}: "
                    f"heldout_test={len(heldout_test)}, train_pool_train={len(train_pool_train)}"
                )

            family_dir = tmp_root / family
            family_dir.mkdir()
            filtered_data = family_dir / f"hard_no_{family}.jsonl"
            write_jsonl(train_pool, filtered_data)

            gru_runs: list[dict[str, Any]] = []
            for seed in gru_seeds:
                metrics, seconds = _train_and_eval(
                    overrides_fn=gru_fn,
                    seed=seed,
                    filtered_data=filtered_data,
                    family_dir=family_dir,
                    family=family,
                    arch_label="gru",
                    heldout_test=heldout_test,
                    epochs=gru_epochs,
                )
                gru_runs.append({"seed": seed, "train_seconds": seconds, **metrics})

            transformer_runs: list[dict[str, Any]] = []
            for seed in transformer_seeds:
                metrics, seconds = _train_and_eval(
                    overrides_fn=transformer_fn,
                    seed=seed,
                    filtered_data=filtered_data,
                    family_dir=family_dir,
                    family=family,
                    arch_label="transformer",
                    heldout_test=heldout_test,
                    epochs=transformer_epochs,
                )
                transformer_runs.append({"seed": seed, "train_seconds": seconds, **metrics})

            rule = RuleHarnessBaseline().fit(train_pool_train)
            field = FieldLookupBaseline().fit(train_pool_train)
            majority = TranscriptMajorityBaseline().fit(train_pool_train)

            row = {
                "held_out_family": family,
                "n_train_examples": len(train_pool_train),
                "n_heldout_examples": len(heldout_test),
                "tiny_gru_per_seed": gru_runs,
                "tiny_gru_aggregate": _eval_per_seed_aggregate(gru_runs),
                "tiny_transformer_per_seed": transformer_runs,
                "tiny_transformer_aggregate": _eval_per_seed_aggregate(transformer_runs),
                "rule_harness": _evaluate(rule, heldout_test),
                "field_lookup": _evaluate(field, heldout_test),
                "transcript_majority": _evaluate(majority, heldout_test),
            }
            per_family.append(row)
            gru_mean = row["tiny_gru_aggregate"].get("temporal_aliasing_accuracy_mean", 0.0)
            tx_mean = row["tiny_transformer_aggregate"].get("temporal_aliasing_accuracy_mean", 0.0)
            print(
                f"[lofo] {family:32s}  "
                f"gru TAA={gru_mean:.3f}  "
                f"tx TAA={tx_mean:.3f}  "
                f"rule TAA={row['rule_harness']['temporal_aliasing_accuracy']:.3f}  "
                f"field TAA={row['field_lookup']['temporal_aliasing_accuracy']:.3f}"
            )
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    def _mean_across_families(policy_path: list[str]) -> float:
        values: list[float] = []
        for row in per_family:
            cur: Any = row
            for key in policy_path:
                if cur is None:
                    break
                cur = cur.get(key) if isinstance(cur, dict) else None
            if isinstance(cur, int | float):
                values.append(float(cur))
        return sum(values) / len(values) if values else 0.0

    summary = {
        "per_family": per_family,
        "summary": {
            "tiny_gru_mean_temporal_aliasing_accuracy": _mean_across_families(
                ["tiny_gru_aggregate", "temporal_aliasing_accuracy_mean"]
            ),
            "tiny_gru_mean_paired_separation_rate": _mean_across_families(
                ["tiny_gru_aggregate", "paired_separation_rate_mean"]
            ),
            "tiny_transformer_mean_temporal_aliasing_accuracy": _mean_across_families(
                ["tiny_transformer_aggregate", "temporal_aliasing_accuracy_mean"]
            ),
            "tiny_transformer_mean_paired_separation_rate": _mean_across_families(
                ["tiny_transformer_aggregate", "paired_separation_rate_mean"]
            ),
            "rule_harness_mean_temporal_aliasing_accuracy": _mean_across_families(
                ["rule_harness", "temporal_aliasing_accuracy"]
            ),
            "rule_harness_mean_paired_separation_rate": _mean_across_families(
                ["rule_harness", "paired_separation_rate"]
            ),
            "field_lookup_mean_temporal_aliasing_accuracy": _mean_across_families(
                ["field_lookup", "temporal_aliasing_accuracy"]
            ),
            "field_lookup_mean_paired_separation_rate": _mean_across_families(
                ["field_lookup", "paired_separation_rate"]
            ),
            "transcript_majority_mean_temporal_aliasing_accuracy": _mean_across_families(
                ["transcript_majority", "temporal_aliasing_accuracy"]
            ),
            "gru_seeds": list(gru_seeds),
            "transformer_seeds": list(transformer_seeds),
            "suite": suite,
        },
        "note": (
            "Leave-one-family-out generalization on the hard suite. For each held-out "
            "family the tiny GRU is retrained from scratch across multiple seeds, and "
            "the tiny Transformer is retrained for at least one seed. The rule harness "
            "has no training step (its fit is a no-op) so it transfers trivially. The "
            "field-lookup table is fit on the filtered training pool and falls back to "
            "its global default action on stream keys it has never seen."
        ),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"\nwrote LOFO sweep to {out}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Leave-one-family-out generalization sweep for nanoIM (hard suite)."
    )
    parser.add_argument("--data", default="data/hard.jsonl", type=Path)
    parser.add_argument("--out", default="reports/lofo_sweep.json", type=Path)
    parser.add_argument("--gru-epochs", default=30, type=int)
    parser.add_argument("--transformer-epochs", default=40, type=int)
    parser.add_argument("--gru-seeds", default="3,7,11")
    parser.add_argument("--transformer-seeds", default="7")
    parser.add_argument("--suite", default="hard", choices=("hard", "noisy"))
    args = parser.parse_args()
    gru_seeds = tuple(int(s) for s in args.gru_seeds.split(",") if s.strip())
    transformer_seeds = tuple(int(s) for s in args.transformer_seeds.split(",") if s.strip())
    result = run_lofo(
        data_path=args.data,
        out=args.out,
        gru_epochs=args.gru_epochs,
        transformer_epochs=args.transformer_epochs,
        gru_seeds=gru_seeds,
        transformer_seeds=transformer_seeds,
        suite=args.suite,
    )
    print(json.dumps(result["summary"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
