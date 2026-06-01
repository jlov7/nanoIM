"""Adversarial negative controls for nanoIM release evidence."""

from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path
from typing import Any
import random

from nanoim.eval import MicroTurnCheckpointPredictor, build_scorecard, compute_metrics
from nanoim.schema import Example, MicroTurn, read_jsonl


def _with_turns(example: Example, turns: list[MicroTurn]) -> Example:
    return replace(example, turns=turns, critical_timestep=min(example.critical_timestep, len(turns) - 1))


def scramble_timing(examples: list[Example]) -> list[Example]:
    result: list[Example] = []
    for example in examples:
        times = [turn.t_ms for turn in example.turns]
        reversed_times = list(reversed(times))
        result.append(
            _with_turns(
                example,
                [replace(turn, t_ms=reversed_times[index]) for index, turn in enumerate(example.turns)],
            )
        )
    return result


def mismatch_streams(examples: list[Example], *, seed: int = 7) -> list[Example]:
    rng = random.Random(seed)
    critical_streams = [
        (
            example.critical_turn.user_audio_state,
            example.critical_turn.visual_event,
            example.critical_turn.background_event,
            example.critical_turn.policy_event,
        )
        for example in examples
    ]
    rng.shuffle(critical_streams)
    result: list[Example] = []
    for example, streams in zip(examples, critical_streams, strict=True):
        turns = list(example.turns)
        critical = turns[example.critical_timestep]
        turns[example.critical_timestep] = replace(
            critical,
            user_audio_state=streams[0],
            visual_event=streams[1],
            background_event=streams[2],
            policy_event=streams[3],
        )
        result.append(_with_turns(example, turns))
    return result


def label_permutation_metrics(examples: list[Example], predictions: dict[str, str], *, seed: int = 7) -> dict[str, float]:
    rng = random.Random(seed)
    targets = [example.target_action for example in examples]
    rng.shuffle(targets)
    permuted = [
        replace(
            example,
            turns=[
                replace(turn, target_action=targets[index] if turn_index == example.critical_timestep else turn.target_action)
                for turn_index, turn in enumerate(example.turns)
            ],
        )
        for index, example in enumerate(examples)
    ]
    return compute_metrics(permuted, predictions)


def _predictions(examples: list[Example], predictor: MicroTurnCheckpointPredictor) -> dict[str, str]:
    return {example.example_id: predictor.predict_one(example) for example in examples}


def run_controls(*, data: Path, checkpoint: Path, suite: str, out: Path) -> dict[str, Any]:
    examples = read_jsonl(data)
    predictor = MicroTurnCheckpointPredictor(checkpoint)
    base = build_scorecard(examples=examples, predictor=predictor, suite=suite, baseline_name=predictor.name)
    timing = build_scorecard(
        examples=examples,
        predictor=predictor,
        suite=f"{suite}:timing_scrambled",
        baseline_name=predictor.name,
        feature_examples=scramble_timing(examples),
    )
    streams = build_scorecard(
        examples=examples,
        predictor=predictor,
        suite=f"{suite}:stream_mismatch",
        baseline_name=predictor.name,
        feature_examples=mismatch_streams(examples),
    )
    predictions = _predictions(examples, predictor)
    label_metrics = label_permutation_metrics([example for example in examples if example.split == "test"], predictions)
    result = {
        "suite": suite,
        "checkpoint": str(checkpoint),
        "model": predictor.name,
        "architecture": predictor.architecture,
        "controls": {
            "base": base["metrics"],
            "timing_scrambled": timing["metrics"],
            "stream_mismatch": streams["metrics"],
            "label_permutation": label_metrics,
        },
        "deltas": {
            "timing_scrambled_taa_drop": base["metrics"]["temporal_aliasing_accuracy"]
            - timing["metrics"]["temporal_aliasing_accuracy"],
            "stream_mismatch_taa_drop": base["metrics"]["temporal_aliasing_accuracy"]
            - streams["metrics"]["temporal_aliasing_accuracy"],
            "label_permutation_taa_drop": base["metrics"]["temporal_aliasing_accuracy"]
            - label_metrics["temporal_aliasing_accuracy"],
        },
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run nanoIM adversarial negative controls.")
    parser.add_argument("--data", type=Path, default=Path("data/noisy.jsonl"))
    parser.add_argument("--checkpoint", type=Path, default=Path("runs/noisy/full/seed_7/best.pt"))
    parser.add_argument("--suite", default="noisy")
    parser.add_argument("--out", type=Path, default=Path("reports/adversarial_controls.json"))
    args = parser.parse_args()
    print(json.dumps(run_controls(data=args.data, checkpoint=args.checkpoint, suite=args.suite, out=args.out), indent=2))


if __name__ == "__main__":
    main()
