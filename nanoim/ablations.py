"""Feature ablations for nanoIM streams."""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Iterable

from nanoim.constants import DT_MS
from nanoim.schema import Example, MicroTurn

VALID_ABLATIONS = (
    "no_timing",
    "no_audio",
    "no_model_state",
    "no_visual",
    "no_background",
    "no_policy",
)


def normalize_ablations(value: Any) -> tuple[str, ...]:
    if value in (None, "", (), []):
        return ()
    if isinstance(value, str):
        raw = [item.strip() for item in value.split(",")]
    elif isinstance(value, Iterable):
        raw = [str(item).strip() for item in value]
    else:
        raise TypeError(f"unsupported ablations value: {value!r}")
    ablations = tuple(item for item in raw if item and item != "full")
    unknown = sorted(set(ablations) - set(VALID_ABLATIONS))
    if unknown:
        raise ValueError(f"unknown ablation(s): {', '.join(unknown)}")
    return ablations


def ablation_name(ablations: Iterable[str]) -> str:
    items = tuple(ablations)
    return "full" if not items else "+".join(items)


def ablate_turn(turn: MicroTurn, ablations: Iterable[str]) -> MicroTurn:
    active = set(ablations)
    return replace(
        turn,
        t_ms=0 if "no_timing" in active else turn.t_ms,
        dt_ms=DT_MS,
        user_audio_state="silence" if "no_audio" in active else turn.user_audio_state,
        model_audio_state="silent" if "no_model_state" in active else turn.model_audio_state,
        visual_event="none" if "no_visual" in active else turn.visual_event,
        background_event="none" if "no_background" in active else turn.background_event,
        policy_event="none" if "no_policy" in active else turn.policy_event,
    )


def ablate_example(example: Example, ablations: Iterable[str]) -> Example:
    active = normalize_ablations(ablations)
    if not active:
        return example
    return replace(example, turns=[ablate_turn(turn, active) for turn in example.turns])


def ablate_examples(examples: Iterable[Example], ablations: Iterable[str]) -> list[Example]:
    active = normalize_ablations(ablations)
    if not active:
        return list(examples)
    return [ablate_example(example, active) for example in examples]


def ablate_mapping(example: dict[str, Any], ablations: Iterable[str]) -> dict[str, Any]:
    active = normalize_ablations(ablations)
    if not active:
        return dict(example)
    payload = dict(example)
    for key in ("turns", "timesteps"):
        turns = payload.get(key)
        if isinstance(turns, list):
            payload[key] = [_ablate_turn_mapping(turn, active) for turn in turns]
    return payload


def ablate_mappings(examples: Iterable[dict[str, Any]], ablations: Iterable[str]) -> list[dict[str, Any]]:
    active = normalize_ablations(ablations)
    if not active:
        return [dict(example) for example in examples]
    return [ablate_mapping(example, active) for example in examples]


def _ablate_turn_mapping(turn: Any, ablations: Iterable[str]) -> Any:
    if not isinstance(turn, dict):
        return turn
    active = set(ablations)
    payload = dict(turn)
    if "no_timing" in active:
        payload["t_ms"] = 0
        payload["dt_ms"] = DT_MS
    if "no_audio" in active:
        payload["user_audio_state"] = "silence"
    if "no_model_state" in active:
        payload["model_audio_state"] = "silent"
    if "no_visual" in active:
        payload["visual_event"] = "none"
    if "no_background" in active:
        payload["background_event"] = "none"
    if "no_policy" in active:
        payload["policy_event"] = "none"
    return payload

