"""Dataclasses and JSON helpers for symbolic micro-turn examples."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Iterable, Literal

from nanoim.constants import (
    ACTIONS,
    BACKGROUND_EVENTS,
    DT_MS,
    MODEL_AUDIO_STATES,
    POLICY_EVENTS,
    USER_AUDIO_STATES,
    VISUAL_EVENTS,
)

Split = Literal["train", "val", "test"]


@dataclass(frozen=True)
class MicroTurn:
    t_ms: int
    dt_ms: int
    user_audio_state: str
    user_text_delta: str
    model_audio_state: str
    visual_event: str
    background_event: str
    policy_event: str
    target_action: str
    target_text_delta: str = ""

    def __post_init__(self) -> None:
        if self.dt_ms != DT_MS:
            raise ValueError(f"dt_ms must be {DT_MS}, got {self.dt_ms}")
        if self.user_audio_state not in USER_AUDIO_STATES:
            raise ValueError(f"invalid user_audio_state: {self.user_audio_state}")
        if self.model_audio_state not in MODEL_AUDIO_STATES:
            raise ValueError(f"invalid model_audio_state: {self.model_audio_state}")
        if self.visual_event not in VISUAL_EVENTS:
            raise ValueError(f"invalid visual_event: {self.visual_event}")
        if self.background_event not in BACKGROUND_EVENTS:
            raise ValueError(f"invalid background_event: {self.background_event}")
        if self.policy_event not in POLICY_EVENTS:
            raise ValueError(f"invalid policy_event: {self.policy_event}")
        if self.target_action not in ACTIONS:
            raise ValueError(f"invalid target_action: {self.target_action}")


@dataclass(frozen=True)
class Example:
    example_id: str
    pair_id: str
    task_family: str
    alias_group_id: str
    flattened_transcript: str
    split: Split
    critical_timestep: int
    turns: list[MicroTurn]
    template_id: str = ""

    @property
    def target_action(self) -> str:
        return self.turns[self.critical_timestep].target_action

    @property
    def critical_turn(self) -> MicroTurn:
        return self.turns[self.critical_timestep]


def flatten_transcript(turns: Iterable[MicroTurn]) -> str:
    tokens = [turn.user_text_delta.strip() for turn in turns if turn.user_text_delta.strip()]
    return " ".join(tokens)


def example_to_dict(example: Example) -> dict[str, Any]:
    data = asdict(example)
    data["timesteps"] = data["turns"]
    data["target_action"] = example.target_action
    return data


def example_from_dict(data: dict[str, Any]) -> Example:
    raw_turns = data.get("turns") or data.get("timesteps")
    if not isinstance(raw_turns, list):
        raise ValueError("example is missing turns/timesteps")
    turns = [MicroTurn(**turn) for turn in raw_turns]
    payload = dict(data)
    payload.pop("target_action", None)
    payload.pop("timesteps", None)
    payload["turns"] = turns
    payload.setdefault("pair_id", payload.get("example_id", "unpaired"))
    payload.setdefault("task_family", "unknown")
    payload.setdefault("alias_group_id", payload["pair_id"])
    payload.setdefault("flattened_transcript", flatten_transcript(turns))
    payload.setdefault("split", "train")
    payload.setdefault("critical_timestep", len(turns) - 1)
    payload.setdefault("template_id", "")
    return Example(**payload)


def write_jsonl(examples: Iterable[Example], path: str | Path) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for example in examples:
            handle.write(json.dumps(example_to_dict(example), sort_keys=True) + "\n")


def read_jsonl(path: str | Path) -> list[Example]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return [example_from_dict(json.loads(line)) for line in handle if line.strip()]
