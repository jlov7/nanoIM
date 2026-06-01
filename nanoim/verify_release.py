"""Release-quality assertions for nanoIM evidence artifacts."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from typing import Any

from nanoim.data.generate import generate_examples
from nanoim.schema import Example, example_to_dict, read_jsonl


DEFAULT_THRESHOLDS = {
    "hard_min_taa": 0.90,
    "hard_min_delta_oracle": 0.35,
    "noisy_min_taa": 0.85,
    "noisy_min_delta_oracle": 0.30,
    "max_transcript_pair_separation": 0.0,
    "max_transcript_oracle": 0.50,
    "max_noisy_categorical_purity": 0.98,
    "hard_sweep_min_taa_mean": 0.94,
    "hard_sweep_min_delta_oracle_mean": 0.40,
    "noisy_sweep_min_taa_mean": 0.90,
    "noisy_sweep_min_delta_oracle_mean": 0.40,
    "noisy_no_timing_max_taa_mean": 0.75,
    "noisy_min_timing_drop": 0.20,
    "hard_small_model_min_taa_mean": 0.80,
    "transformer_min_taa": 0.90,
    "transformer_min_delta_oracle": 0.35,
    "pilot_rule_min_taa": 1.00,
    "pilot_rule_min_delta_oracle": 0.70,
    "pilot_max_transcript_oracle": 0.25,
    "control_min_base_taa": 0.90,
    "control_min_timing_scrambled_drop": 0.40,
    "control_min_stream_mismatch_drop": 0.40,
    "control_min_label_permutation_drop": 0.50,
}


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AssertionError(f"missing artifact: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"artifact is not a JSON object: {path}")
    return value


def _metric(card: dict[str, Any], name: str) -> float:
    value = card.get("metrics", {}).get(name)
    if not isinstance(value, int | float):
        raise AssertionError(f"missing numeric metric {name}")
    return float(value)


def _assert_scorecard(
    *,
    name: str,
    card: dict[str, Any],
    min_taa: float,
    min_delta_oracle: float,
    max_oracle: float,
) -> dict[str, float]:
    taa = _metric(card, "temporal_aliasing_accuracy")
    delta_oracle = _metric(card, "delta_vs_transcript_oracle")
    oracle = _metric(card, "transcript_oracle_temporal_aliasing_accuracy")
    sequence_accuracy = _metric(card, "sequence_action_accuracy")
    missed_target = _metric(card, "missed_target_rate")
    if taa < min_taa:
        raise AssertionError(f"{name}: temporal_aliasing_accuracy {taa:.4f} < {min_taa:.4f}")
    if delta_oracle < min_delta_oracle:
        raise AssertionError(f"{name}: delta_vs_transcript_oracle {delta_oracle:.4f} < {min_delta_oracle:.4f}")
    if oracle > max_oracle:
        raise AssertionError(f"{name}: transcript oracle {oracle:.4f} > {max_oracle:.4f}")
    return {
        "temporal_aliasing_accuracy": taa,
        "delta_vs_transcript_oracle": delta_oracle,
        "transcript_oracle_temporal_aliasing_accuracy": oracle,
        "sequence_action_accuracy": sequence_accuracy,
        "missed_target_rate": missed_target,
    }


def _assert_transcript_baseline(path: Path, max_pair_separation: float) -> dict[str, float]:
    card = _read_json(path)
    pair_sep = _metric(card, "paired_separation_rate")
    taa = _metric(card, "temporal_aliasing_accuracy")
    if pair_sep > max_pair_separation:
        raise AssertionError(f"{path}: paired_separation_rate {pair_sep:.4f} > {max_pair_separation:.4f}")
    return {
        "temporal_aliasing_accuracy": taa,
        "paired_separation_rate": pair_sep,
    }


def _sweep_metric(sweep: dict[str, Any], ablation: str, metric: str, field: str = "mean") -> float:
    value = sweep.get("summary", {}).get(ablation, {}).get(metric, {}).get(field)
    if not isinstance(value, int | float):
        raise AssertionError(f"missing sweep metric summary.{ablation}.{metric}.{field}")
    return float(value)


def _assert_sweep(
    *,
    name: str,
    path: Path,
    min_taa_mean: float,
    min_delta_oracle_mean: float,
) -> dict[str, float]:
    sweep = _read_json(path)
    taa = _sweep_metric(sweep, "full", "temporal_aliasing_accuracy")
    delta = _sweep_metric(sweep, "full", "delta_vs_transcript_oracle")
    paired = _sweep_metric(sweep, "full", "paired_separation_rate")
    sequence = _sweep_metric(sweep, "full", "sequence_action_accuracy")
    if taa < min_taa_mean:
        raise AssertionError(f"{name}: full sweep TAA mean {taa:.4f} < {min_taa_mean:.4f}")
    if delta < min_delta_oracle_mean:
        raise AssertionError(f"{name}: full sweep oracle delta mean {delta:.4f} < {min_delta_oracle_mean:.4f}")
    return {
        "temporal_aliasing_accuracy_mean": taa,
        "delta_vs_transcript_oracle_mean": delta,
        "paired_separation_rate_mean": paired,
        "sequence_action_accuracy_mean": sequence,
    }


def _assert_noisy_timing_drop(path: Path, thresholds: dict[str, float]) -> dict[str, float]:
    sweep = _read_json(path)
    full = _sweep_metric(sweep, "full", "temporal_aliasing_accuracy")
    no_timing = _sweep_metric(sweep, "no_timing", "temporal_aliasing_accuracy")
    drop = full - no_timing
    if no_timing > thresholds["noisy_no_timing_max_taa_mean"]:
        raise AssertionError(
            f"noisy: no_timing TAA mean {no_timing:.4f} > {thresholds['noisy_no_timing_max_taa_mean']:.4f}"
        )
    if drop < thresholds["noisy_min_timing_drop"]:
        raise AssertionError(f"noisy: timing drop {drop:.4f} < {thresholds['noisy_min_timing_drop']:.4f}")
    return {
        "full_temporal_aliasing_accuracy_mean": full,
        "no_timing_temporal_aliasing_accuracy_mean": no_timing,
        "timing_drop": drop,
    }


def _assert_hard_small_model(path: Path, thresholds: dict[str, float]) -> dict[str, float]:
    small = _sweep_metric(_read_json(path), "small_model", "temporal_aliasing_accuracy")
    paired = _sweep_metric(_read_json(path), "small_model", "paired_separation_rate")
    delta = _sweep_metric(_read_json(path), "small_model", "delta_vs_transcript_oracle")
    if small < thresholds["hard_small_model_min_taa_mean"]:
        raise AssertionError(
            f"hard: small_model TAA mean {small:.4f} < {thresholds['hard_small_model_min_taa_mean']:.4f}"
        )
    return {
        "temporal_aliasing_accuracy_mean": small,
        "paired_separation_rate_mean": paired,
        "delta_vs_transcript_oracle_mean": delta,
    }


def _assert_adversarial_controls(
    path: Path,
    thresholds: dict[str, float],
    *,
    name: str,
    expected_architecture: str,
    require_timing_drop: bool,
) -> dict[str, float | str]:
    controls = _read_json(path)
    architecture = controls.get("architecture")
    if architecture != expected_architecture:
        raise AssertionError(f"{name}: expected architecture {expected_architecture}, found {architecture}")
    base = controls.get("controls", {}).get("base", {}).get("temporal_aliasing_accuracy")
    timing_drop = controls.get("deltas", {}).get("timing_scrambled_taa_drop")
    stream_drop = controls.get("deltas", {}).get("stream_mismatch_taa_drop")
    label_drop = controls.get("deltas", {}).get("label_permutation_taa_drop")
    values = {
        "base_temporal_aliasing_accuracy": base,
        "timing_scrambled_taa_drop": timing_drop,
        "stream_mismatch_taa_drop": stream_drop,
        "label_permutation_taa_drop": label_drop,
    }
    for name, value in values.items():
        if not isinstance(value, int | float):
            raise AssertionError(f"{path}: missing numeric {name}")
    if float(base) < thresholds["control_min_base_taa"]:
        raise AssertionError(
            f"{path}: base TAA {float(base):.4f} < {thresholds['control_min_base_taa']:.4f}"
        )
    if require_timing_drop and float(timing_drop) < thresholds["control_min_timing_scrambled_drop"]:
        raise AssertionError(
            f"{path}: timing scrambled drop "
            f"{float(timing_drop):.4f} < {thresholds['control_min_timing_scrambled_drop']:.4f}"
        )
    if float(stream_drop) < thresholds["control_min_stream_mismatch_drop"]:
        raise AssertionError(
            f"{path}: stream mismatch drop "
            f"{float(stream_drop):.4f} < {thresholds['control_min_stream_mismatch_drop']:.4f}"
        )
    if float(label_drop) < thresholds["control_min_label_permutation_drop"]:
        raise AssertionError(
            f"{path}: label permutation drop "
            f"{float(label_drop):.4f} < {thresholds['control_min_label_permutation_drop']:.4f}"
        )
    return {
        **{metric_name: float(value) for metric_name, value in values.items()},
        "architecture": str(architecture),
    }


def _assert_pilot_contract(events_path: Path, data_path: Path) -> dict[str, Any]:
    if not events_path.exists():
        raise AssertionError(f"pilot: missing raw event artifact: {events_path}")
    events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(events) < 8:
        raise AssertionError(f"pilot: expected at least 8 raw events, found {len(events)}")
    kinds = {event.get("kind") for event in events}
    required_kinds = {"text", "vad", "tool_start", "tool_result", "policy", "visual"}
    if not required_kinds.issubset(kinds):
        raise AssertionError(f"pilot: raw events missing kinds {sorted(required_kinds - kinds)}")
    times = [event.get("t_ms") for event in events]
    if any(not isinstance(time_ms, int | float) for time_ms in times):
        raise AssertionError("pilot: raw events contain non-numeric t_ms")
    if any(float(a) > float(b) for a, b in zip(times, times[1:], strict=False)):
        raise AssertionError("pilot: raw event times are not monotonic")

    examples = read_jsonl(data_path)
    contract = _assert_alias_contract("pilot", examples)
    if contract["pairs"] < 2 or contract["examples"] < 4:
        raise AssertionError(f"pilot: expected at least 2 alias pairs and 4 examples, got {contract}")
    return {
        **contract,
        "events": len(events),
        "event_kinds": sorted(str(kind) for kind in kinds),
        "note": "Pilot traces are scripted local events with measured wall-clock timing; they are an importer/proof-of-shape artifact, not a real audio/video benchmark.",
    }


def _summarize_scorecard(path: Path) -> dict[str, float | str]:
    card = _read_json(path)
    metrics = card.get("metrics", {})
    result: dict[str, float | str] = {
        "model": str(card.get("model", "")),
        "architecture": str(card.get("architecture", "")),
    }
    for metric_name in (
        "temporal_aliasing_accuracy",
        "paired_separation_rate",
        "delta_vs_transcript_oracle",
        "false_interrupt_rate",
        "missed_interrupt_rate",
    ):
        value = metrics.get(metric_name)
        if not isinstance(value, int | float):
            raise AssertionError(f"{path}: missing numeric metric {metric_name}")
        result[metric_name] = float(value)
    return result


def _load_release_examples(suite: str, data_path: Path) -> list[Example]:
    if not data_path.exists():
        raise AssertionError(f"{suite}: missing release data artifact: {data_path}")
    examples = read_jsonl(data_path)
    expected = generate_examples(suite)
    observed_payloads = [example_to_dict(example) for example in examples]
    expected_payloads = [example_to_dict(example) for example in expected]
    if observed_payloads != expected_payloads:
        raise AssertionError(f"{suite}: release data artifact does not match deterministic generator: {data_path}")
    return examples


def _assert_alias_contract(suite: str, examples: list[Example]) -> dict[str, int]:
    grouped: dict[str, list[Any]] = defaultdict(list)
    for example in examples:
        grouped[example.pair_id].append(example)
    for pair_id, pair in grouped.items():
        transcripts = {example.flattened_transcript for example in pair}
        targets = {example.target_action for example in pair}
        lengths = {len(example.turns) for example in pair}
        if len(pair) != 2 or len(transcripts) != 1 or len(targets) != 2:
            raise AssertionError(f"{suite}: invalid alias pair {pair_id}")
        if suite == "noisy" and len(lengths) != 1:
            raise AssertionError(f"{suite}: noisy pair length leak in {pair_id}")
    return {"examples": len(examples), "pairs": len(grouped)}


def _categorical_shortcut_audit(examples: list[Example]) -> dict[str, Any]:
    fields = (
        "user_audio_state",
        "model_audio_state",
        "visual_event",
        "background_event",
        "policy_event",
    )
    worst = {
        "field": "",
        "value": "",
        "purity": 0.0,
        "count": 0,
        "majority_action": "",
    }
    for field in fields:
        grouped: dict[str, Counter[str]] = defaultdict(Counter)
        for example in examples:
            turn = example.critical_turn
            grouped[getattr(turn, field)][example.target_action] += 1
        for value, counts in grouped.items():
            total = sum(counts.values())
            if total < 10:
                continue
            action, count = counts.most_common(1)[0]
            purity = count / total
            if purity > worst["purity"]:
                worst = {
                    "field": field,
                    "value": value,
                    "purity": purity,
                    "count": total,
                    "majority_action": action,
                }
    return worst


def _timing_shortcut_audit(examples: list[Example]) -> dict[str, Any]:
    grouped: dict[int, Counter[str]] = defaultdict(Counter)
    for example in examples:
        grouped[example.critical_turn.t_ms][example.target_action] += 1
    worst = {
        "t_ms": 0,
        "purity": 0.0,
        "count": 0,
        "majority_action": "",
        "note": "Timing can be intentionally decisive in noisy timing-only alias pairs; release verification checks that removing timing sharply lowers sweep accuracy.",
    }
    for t_ms, counts in grouped.items():
        total = sum(counts.values())
        if total < 10:
            continue
        action, count = counts.most_common(1)[0]
        purity = count / total
        if purity > worst["purity"]:
            worst.update(
                {
                    "t_ms": t_ms,
                    "purity": purity,
                    "count": total,
                    "majority_action": action,
                }
            )
    return worst


def _assert_lofo(path: Path) -> dict[str, float]:
    sweep = _read_json(path)
    summary = sweep.get("summary", {})
    rule_taa = summary.get("rule_harness_mean_temporal_aliasing_accuracy")
    rule_paired = summary.get("rule_harness_mean_paired_separation_rate")
    if not isinstance(rule_taa, int | float) or not isinstance(rule_paired, int | float):
        raise AssertionError(f"lofo: missing rule_harness summary metrics in {path}")
    if float(rule_taa) < 0.999:
        raise AssertionError(f"lofo: rule_harness mean TAA {rule_taa:.4f} < 0.999 (invariant rule should transfer)")
    if float(rule_paired) < 0.999:
        raise AssertionError(f"lofo: rule_harness mean paired_separation {rule_paired:.4f} < 0.999")
    return {
        "rule_harness_mean_temporal_aliasing_accuracy": float(rule_taa),
        "rule_harness_mean_paired_separation_rate": float(rule_paired),
        "tiny_gru_mean_temporal_aliasing_accuracy": float(summary.get("tiny_gru_mean_temporal_aliasing_accuracy", 0.0)),
        "tiny_transformer_mean_temporal_aliasing_accuracy": float(summary.get("tiny_transformer_mean_temporal_aliasing_accuracy", 0.0)),
        "field_lookup_mean_temporal_aliasing_accuracy": float(summary.get("field_lookup_mean_temporal_aliasing_accuracy", 0.0)),
        "transcript_majority_mean_temporal_aliasing_accuracy": float(summary.get("transcript_majority_mean_temporal_aliasing_accuracy", 0.0)),
    }


def _assert_calibration(path: Path) -> dict[str, float | str]:
    audit = _read_json(path)
    metrics = audit.get("metrics", {})
    thresholds = audit.get("thresholds", {})
    if audit.get("status") != "pass":
        raise AssertionError(f"calibration audit status is not pass: {audit.get('status')!r}")
    checks = (
        ("expected_calibration_error", "max_expected_calibration_error", "<="),
        ("brier_score", "max_brier_score", "<="),
        ("negative_log_likelihood", "max_negative_log_likelihood", "<="),
        ("accuracy", "min_accuracy", ">="),
    )
    for metric_name, threshold_name, direction in checks:
        value = metrics.get(metric_name)
        bound = thresholds.get(threshold_name)
        if not isinstance(value, int | float) or not isinstance(bound, int | float):
            raise AssertionError(f"calibration audit missing numeric {metric_name}/{threshold_name}")
        if direction == "<=" and value > bound:
            raise AssertionError(f"calibration {metric_name} {value:.4f} > {bound:.4f}")
        if direction == ">=" and value < bound:
            raise AssertionError(f"calibration {metric_name} {value:.4f} < {bound:.4f}")
    return {
        "status": "pass",
        "expected_calibration_error": float(metrics["expected_calibration_error"]),
        "brier_score": float(metrics["brier_score"]),
        "negative_log_likelihood": float(metrics["negative_log_likelihood"]),
        "accuracy": float(metrics["accuracy"]),
    }


def verify(args: argparse.Namespace) -> dict[str, Any]:
    thresholds = DEFAULT_THRESHOLDS
    hard_examples = _load_release_examples("hard", Path(args.hard_data))
    noisy_examples = _load_release_examples("noisy", Path(args.noisy_data))
    hard = _assert_scorecard(
        name="hard",
        card=_read_json(Path(args.hard_scorecard)),
        min_taa=thresholds["hard_min_taa"],
        min_delta_oracle=thresholds["hard_min_delta_oracle"],
        max_oracle=thresholds["max_transcript_oracle"],
    )
    transformer = _assert_scorecard(
        name="transformer_hard",
        card=_read_json(Path(args.transformer_scorecard)),
        min_taa=thresholds["transformer_min_taa"],
        min_delta_oracle=thresholds["transformer_min_delta_oracle"],
        max_oracle=thresholds["max_transcript_oracle"],
    )
    pilot_rule = _assert_scorecard(
        name="pilot_rule",
        card=_read_json(Path(args.pilot_rule_scorecard)),
        min_taa=thresholds["pilot_rule_min_taa"],
        min_delta_oracle=thresholds["pilot_rule_min_delta_oracle"],
        max_oracle=thresholds["pilot_max_transcript_oracle"],
    )
    noisy = _assert_scorecard(
        name="noisy",
        card=_read_json(Path(args.noisy_scorecard)),
        min_taa=thresholds["noisy_min_taa"],
        min_delta_oracle=thresholds["noisy_min_delta_oracle"],
        max_oracle=thresholds["max_transcript_oracle"],
    )
    transcript = {
        "hard": _assert_transcript_baseline(
            Path(args.hard_transcript_scorecard),
            thresholds["max_transcript_pair_separation"],
        ),
        "noisy": _assert_transcript_baseline(
            Path(args.noisy_transcript_scorecard),
            thresholds["max_transcript_pair_separation"],
        ),
    }
    sweeps = {
        "hard": _assert_sweep(
            name="hard",
            path=Path(args.hard_sweep),
            min_taa_mean=thresholds["hard_sweep_min_taa_mean"],
            min_delta_oracle_mean=thresholds["hard_sweep_min_delta_oracle_mean"],
        ),
        "noisy": _assert_sweep(
            name="noisy",
            path=Path(args.noisy_sweep),
            min_taa_mean=thresholds["noisy_sweep_min_taa_mean"],
            min_delta_oracle_mean=thresholds["noisy_sweep_min_delta_oracle_mean"],
        ),
    }
    noisy_timing = _assert_noisy_timing_drop(Path(args.noisy_sweep), thresholds)
    hard_small_model = _assert_hard_small_model(Path(args.hard_sweep), thresholds)
    alias_contract = {
        "hard": _assert_alias_contract("hard", hard_examples),
        "noisy": _assert_alias_contract("noisy", noisy_examples),
    }
    shortcut = _categorical_shortcut_audit(noisy_examples)
    if shortcut["purity"] > thresholds["max_noisy_categorical_purity"]:
        raise AssertionError(
            "noisy shortcut audit failed: "
            f"{shortcut['field']}={shortcut['value']} predicts {shortcut['majority_action']} "
            f"with purity {shortcut['purity']:.4f}"
        )
    timeline = Path(args.timeline)
    if not timeline.exists() or timeline.stat().st_size < 1024:
        raise AssertionError(f"timeline artifact is missing or too small: {timeline}")
    pilot_contract = _assert_pilot_contract(Path(args.pilot_events), Path(args.pilot_data))
    controls = _assert_adversarial_controls(
        Path(args.adversarial_controls),
        thresholds,
        name="noisy_adversarial_controls",
        expected_architecture="gru",
        require_timing_drop=True,
    )
    transformer_controls = _assert_adversarial_controls(
        Path(args.transformer_controls),
        thresholds,
        name="transformer_hard_controls",
        expected_architecture="transformer",
        require_timing_drop=False,
    )
    calibration = _assert_calibration(Path(args.calibration_audit))
    lofo = _assert_lofo(Path(args.lofo_sweep))
    lofo_noisy = _assert_lofo(Path(args.lofo_noisy_sweep))
    return {
        "status": "pass",
        "thresholds": thresholds,
        "hard": hard,
        "noisy": noisy,
        "transformer_hard": transformer,
        "pilot_rule": pilot_rule,
        "pilot_checkpoint_transfer": _summarize_scorecard(Path(args.pilot_scorecard)),
        "transcript_baselines": transcript,
        "sweeps": sweeps,
        "noisy_timing_ablation": noisy_timing,
        "hard_small_model_ablation": hard_small_model,
        "alias_contract": alias_contract,
        "pilot_contract": pilot_contract,
        "adversarial_controls": controls,
        "transformer_hard_controls": transformer_controls,
        "calibration": calibration,
        "lofo": lofo,
        "lofo_noisy": lofo_noisy,
        "noisy_shortcut_audit": shortcut,
        "noisy_timing_shortcut_audit": _timing_shortcut_audit(noisy_examples),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Verify nanoIM release evidence against scientific gates.")
    parser.add_argument("--hard-scorecard", default="reports/hard_scorecard.json")
    parser.add_argument("--noisy-scorecard", default="reports/noisy_scorecard.json")
    parser.add_argument("--transformer-scorecard", default="reports/transformer_hard_scorecard.json")
    parser.add_argument("--transformer-controls", default="reports/transformer_hard_controls.json")
    parser.add_argument("--pilot-scorecard", default="reports/pilot_scorecard.json")
    parser.add_argument("--pilot-rule-scorecard", default="reports/pilot_rule_scorecard.json")
    parser.add_argument("--hard-data", default="data/hard.jsonl")
    parser.add_argument("--noisy-data", default="data/noisy.jsonl")
    parser.add_argument("--pilot-data", default="data/pilot.jsonl")
    parser.add_argument("--pilot-events", default="data/pilot_events.jsonl")
    parser.add_argument("--hard-transcript-scorecard", default="reports/hard_transcript_scorecard.json")
    parser.add_argument("--noisy-transcript-scorecard", default="reports/noisy_transcript_scorecard.json")
    parser.add_argument("--hard-sweep", default="reports/hard_sweep.json")
    parser.add_argument("--noisy-sweep", default="reports/noisy_sweep.json")
    parser.add_argument("--adversarial-controls", default="reports/adversarial_controls.json")
    parser.add_argument("--timeline", default="reports/timeline.html")
    parser.add_argument("--calibration-audit", default="reports/calibration_audit.json")
    parser.add_argument("--lofo-sweep", default="reports/lofo_sweep.json")
    parser.add_argument("--lofo-noisy-sweep", default="reports/lofo_sweep_noisy.json")
    parser.add_argument("--out", default="reports/release_verification.json")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    try:
        result = verify(args)
    except AssertionError as exc:
        print(f"release verification failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
