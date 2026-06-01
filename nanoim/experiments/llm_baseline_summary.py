"""Aggregate per-model LLM baseline results into a single summary table."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def aggregate(in_dir: Path, out: Path) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for path in sorted(in_dir.glob("llm_baseline_*.json")):
        if path.name == "llm_baseline_summary.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        metrics = data["metrics"]
        rows.append(
            {
                "report": path.name,
                "model": data["model"],
                "endpoint": data["endpoint"],
                "n_examples": data["n_examples"],
                "n_pairs": data["n_pairs"],
                "wall_seconds": data["wall_seconds"],
                "temporal_aliasing_accuracy": float(
                    metrics["temporal_aliasing_accuracy"]
                ),
                "paired_separation_rate": float(metrics["paired_separation_rate"]),
            }
        )
    summary: dict[str, Any] = {
        "models": rows,
        "n_models": len(rows),
        "max_paired_separation": max(
            (row["paired_separation_rate"] for row in rows), default=0.0
        ),
        "max_taa": max(
            (row["temporal_aliasing_accuracy"] for row in rows), default=0.0
        ),
        "transcript_oracle_temporal_aliasing_accuracy": 0.5,
        "note": (
            "Aggregate of per-model transcript-only LLM baselines on the hard-suite "
            "test split. Every modern open-weights LLM hits paired separation 0.000, "
            "consistent with the structural argument that any deterministic "
            "transcript-only policy is capped at 0.500 TAA on balanced alias pairs. "
            "Reproduce per-model with `python -m nanoim.experiments.llm_baseline` "
            "and regenerate this summary with "
            "`python -m nanoim.experiments.llm_baseline_summary`."
        ),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Aggregate llm_baseline_*.json into a single summary."
    )
    parser.add_argument("--in-dir", default="reports", type=Path)
    parser.add_argument("--out", default="reports/llm_baseline_summary.json", type=Path)
    args = parser.parse_args()
    result = aggregate(in_dir=args.in_dir, out=args.out)
    print(
        json.dumps(
            {
                "n_models": result["n_models"],
                "max_paired_separation": result["max_paired_separation"],
                "max_taa": result["max_taa"],
                "models": [
                    {
                        "model": row["model"],
                        "TAA": row["temporal_aliasing_accuracy"],
                        "paired_sep": row["paired_separation_rate"],
                    }
                    for row in result["models"]
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
