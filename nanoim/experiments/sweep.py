"""Run deterministic multi-seed nanoIM sweeps."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

from nanoim.ablations import ablation_name, normalize_ablations
from nanoim.baselines import build_baseline
from nanoim.data.generate import generate_examples
from nanoim.eval import MicroTurnCheckpointPredictor, build_scorecard
from nanoim.schema import write_jsonl
from nanoim.train import train_from_mapping

MODEL_VARIANTS = ("small_model",)

METRICS = (
    "temporal_aliasing_accuracy",
    "paired_separation_rate",
    "action_accuracy",
    "turn_based_baseline_delta",
    "transcript_oracle_temporal_aliasing_accuracy",
    "delta_vs_transcript_oracle",
    "transcript_nb_temporal_aliasing_accuracy",
    "delta_vs_transcript_nb",
    "missed_interrupt_rate",
    "tool_weaving_score",
    "clarification_timing_score",
    "sequence_action_accuracy",
    "target_onset_latency_ms",
    "premature_action_rate",
    "premature_action_ms",
    "missed_target_rate",
    "barge_in_recovery_latency_ms",
)


def parse_seeds(value: str) -> list[int]:
    seeds = [int(item.strip()) for item in value.split(",") if item.strip()]
    if not seeds:
        raise ValueError("at least one seed is required")
    return seeds


def parse_ablation_specs(value: str) -> list[tuple[str, ...]]:
    specs: list[tuple[str, ...]] = []
    for raw in value.split(";"):
        spec = raw.strip()
        if not spec:
            continue
        if spec == "full":
            specs.append(())
            continue
        tokens = tuple(item.strip() for item in spec.split(",") if item.strip())
        model_tokens = tuple(item for item in tokens if item in MODEL_VARIANTS)
        stream_tokens = tuple(item for item in tokens if item not in MODEL_VARIANTS)
        if len(model_tokens) > 1:
            raise ValueError(f"only one model variant is supported per spec: {spec}")
        specs.append((*model_tokens, *normalize_ablations(stream_tokens)))
    if not specs:
        raise ValueError("at least one ablation spec is required")
    return specs


def split_sweep_spec(spec: tuple[str, ...]) -> tuple[str, tuple[str, ...]]:
    model_variants = tuple(item for item in spec if item in MODEL_VARIANTS)
    stream_ablations = tuple(item for item in spec if item not in MODEL_VARIANTS)
    model_variant = model_variants[0] if model_variants else "base"
    return model_variant, normalize_ablations(stream_ablations)


def sweep_name(model_variant: str, stream_ablations: tuple[str, ...]) -> str:
    stream_name = ablation_name(stream_ablations)
    if model_variant == "base":
        return stream_name
    if stream_name == "full":
        return model_variant
    return f"{model_variant}+{stream_name}"


def model_dimensions(suite: str, model_variant: str) -> dict[str, int]:
    base = {
        "field_embedding_dim": 16 if suite == "noisy" else 12,
        "text_embedding_dim": 20 if suite == "noisy" else 16,
        "hidden_size": 128 if suite == "noisy" else 96,
    }
    if model_variant == "base":
        return base
    if model_variant == "small_model":
        return {
            "field_embedding_dim": max(8, base["field_embedding_dim"] // 2),
            "text_embedding_dim": max(8, base["text_embedding_dim"] // 2),
            "hidden_size": max(32, base["hidden_size"] // 2),
        }
    raise ValueError(f"unknown model variant: {model_variant}")


def default_epochs(suite: str) -> int:
    return 180 if suite == "noisy" else 120


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, float]]] = {}
    for row in rows:
        grouped.setdefault(row["ablation_name"], []).append(row["metrics"])
    summary: dict[str, Any] = {}
    for name, metrics_rows in grouped.items():
        summary[name] = {
            metric: {
                "mean": mean(item[metric] for item in metrics_rows),
                "std": pstdev(item[metric] for item in metrics_rows),
                "values": [item[metric] for item in metrics_rows],
            }
            for metric in METRICS
        }
    return summary


def run_sweep(
    *,
    suite: str,
    seeds: list[int],
    ablation_specs: list[tuple[str, ...]],
    out_path: Path,
    epochs: int,
    device: str,
    data_seed: int,
) -> dict[str, Any]:
    examples = generate_examples(suite, seed=data_seed)
    data_path = Path("data") / f"{suite}.jsonl"
    write_jsonl(examples, data_path)

    train_examples = [example for example in examples if example.split == "train"]
    baselines = {}
    for baseline_name in ("transcript", "rule"):
        predictor = build_baseline(baseline_name, train_examples)
        baselines[predictor.name] = build_scorecard(
            examples=examples,
            predictor=predictor,
            suite=suite,
            baseline_name=predictor.name,
            eval_split="test",
        )

    runs: list[dict[str, Any]] = []
    for spec in ablation_specs:
        model_variant, ablations = split_sweep_spec(spec)
        name = sweep_name(model_variant, ablations)
        dims = model_dimensions(suite, model_variant)
        for seed in seeds:
            run_dir = Path("runs") / suite / name / f"seed_{seed}"
            train_summary = train_from_mapping(
                {
                    "data_path": str(data_path),
                    "run_dir": str(run_dir),
                    "seed": seed,
                    "epochs": epochs,
                    "batch_size": 32,
                    "learning_rate": 0.001,
                    "weight_decay": 0.01,
                    **dims,
                    "dropout": 0.05,
                    "max_seq_len": 128,
                    "sequence_loss_weight": 0.10,
                    "checkpoint_metric": "val_temporal_aliasing_accuracy",
                    "device": device,
                    "train_split": "train",
                    "val_split": "val",
                    "ablations": list(ablations),
                }
            )
            predictor = MicroTurnCheckpointPredictor(train_summary["checkpoint"])
            scorecard = build_scorecard(
                examples=examples,
                predictor=predictor,
                suite=suite,
                baseline_name=predictor.name,
                eval_split="test",
                ablations=ablations,
            )
            scorecard["checkpoint"] = train_summary["checkpoint"]
            scorecard["seed"] = seed
            scorecard["train_summary"] = train_summary
            scorecard["model_variant"] = model_variant
            scorecard_path = out_path.parent / f"{suite}_{name}_seed_{seed}_scorecard.json"
            scorecard_path.write_text(json.dumps(scorecard, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            runs.append(
                {
                    "ablation_name": name,
                    "ablations": list(ablations),
                    "model_variant": model_variant,
                    "seed": seed,
                    "checkpoint": train_summary["checkpoint"],
                    "scorecard": str(scorecard_path),
                    "metrics": scorecard["metrics"],
                }
            )

    result = {
        "suite": suite,
        "seeds": seeds,
        "data_path": str(data_path),
        "data_seed": data_seed,
        "baselines": {
            name: {
                "metrics": card["metrics"],
                "failure_examples": card["failure_examples"],
            }
            for name, card in baselines.items()
        },
        "runs": runs,
        "summary": summarize(runs),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a nanoIM multi-seed sweep.")
    parser.add_argument("--suite", default="hard", choices=("mini", "hard", "noisy"))
    parser.add_argument("--seeds", default="3,7,11")
    parser.add_argument(
        "--ablations",
        default="full;no_audio;no_visual;no_background;no_policy;no_timing",
        help="Semicolon-separated ablation specs; use 'full' for no ablation.",
    )
    parser.add_argument("--epochs", type=int, default=0, help="Epochs per training run; 0 chooses suite default.")
    parser.add_argument("--data-seed", type=int, default=7)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--out", type=Path, default=Path("reports/hard_sweep.json"))
    args = parser.parse_args()
    result = run_sweep(
        suite=args.suite,
        seeds=parse_seeds(args.seeds),
        ablation_specs=parse_ablation_specs(args.ablations),
        out_path=args.out,
        epochs=args.epochs or default_epochs(args.suite),
        device=args.device,
        data_seed=args.data_seed,
    )
    print(json.dumps({"out": str(args.out), "summary": result["summary"]}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
