"""Instrumented local pilot traces mapped into nanoIM micro-turn examples."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from typing import Any

from nanoim.constants import DT_MS
from nanoim.schema import Example, MicroTurn, flatten_transcript, write_jsonl


SCRIPTED_EVENTS = (
    ("text", 0.03, {"text": "compare"}),
    ("text", 0.02, {"text": "the"}),
    ("text", 0.02, {"text": "release"}),
    ("text", 0.02, {"text": "options"}),
    ("vad", 0.05, {"state": "hesitation"}),
    ("tool_start", 0.02, {"tool": "local_check"}),
    ("tool_result", 0.08, {"tool": "local_check"}),
    ("policy", 0.01, {"event": "approval_required"}),
    ("visual", 0.01, {"event": "screen_region_change"}),
)


def deterministic_events() -> list[dict[str, Any]]:
    elapsed_ms = 0
    rows: list[dict[str, Any]] = []
    for index, (kind, delay_s, payload) in enumerate(SCRIPTED_EVENTS):
        elapsed_ms += int(round(delay_s * 1000))
        rows.append(
            {
                "event_id": f"pilot-event-{index:02d}",
                "t_ms": elapsed_ms,
                "kind": kind,
                **payload,
            }
        )
    return rows


def capture_events() -> list[dict[str, Any]]:
    start = time.perf_counter()
    rows: list[dict[str, Any]] = []
    for index, (kind, delay_s, payload) in enumerate(SCRIPTED_EVENTS):
        time.sleep(delay_s)
        rows.append(
            {
                "event_id": f"pilot-event-{index:02d}",
                "t_ms": int(round((time.perf_counter() - start) * 1000)),
                "kind": kind,
                **payload,
            }
        )
    return rows


def write_events(events: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in events) + "\n", encoding="utf-8")


def read_events(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _turn(
    *,
    idx: int,
    t_ms: int,
    text: str = "",
    user: str = "silence",
    model: str = "silent",
    visual: str = "none",
    background: str = "none",
    policy: str = "none",
    target: str = "WAIT",
) -> MicroTurn:
    return MicroTurn(
        t_ms=max(0, t_ms),
        dt_ms=DT_MS,
        user_audio_state=user,
        user_text_delta=text,
        model_audio_state=model,
        visual_event=visual,
        background_event=background,
        policy_event=policy,
        target_action=target,
    )


def _prefix(events: list[dict[str, Any]]) -> list[MicroTurn]:
    turns: list[MicroTurn] = []
    for index, event in enumerate(events):
        kind = event["kind"]
        text = event.get("text", "") if kind == "text" else ""
        user = "speaking" if kind == "text" else event.get("state", "silence") if kind == "vad" else "silence"
        background = "tool_started" if kind == "tool_start" else "tool_result" if kind == "tool_result" else "none"
        policy = event.get("event", "none") if kind == "policy" else "none"
        visual = event.get("event", "none") if kind == "visual" else "none"
        turns.append(
            _turn(
                idx=index,
                t_ms=int(event["t_ms"]),
                text=text,
                user=user,
                visual=visual,
                background=background,
                policy=policy,
            )
        )
    return turns


def _example(
    *,
    pair: str,
    member: str,
    turns: list[MicroTurn],
    target: str,
    user: str,
    visual: str = "none",
    background: str = "none",
    policy: str = "none",
    delay_ms: int = 0,
) -> Example:
    final_t = turns[-1].t_ms + delay_ms + DT_MS
    final = _turn(
        idx=len(turns),
        t_ms=final_t,
        user=user,
        visual=visual,
        background=background,
        policy=policy,
        target=target,
    )
    full_turns = [*turns, final]
    return Example(
        example_id=f"pilot:{pair}:{member}",
        pair_id=f"pilot:{pair}",
        task_family=pair,
        alias_group_id=f"pilot-alias:{pair}",
        flattened_transcript=flatten_transcript(full_turns),
        split="test",
        critical_timestep=len(full_turns) - 1,
        turns=full_turns,
        template_id=f"pilot:{pair}",
    )


def events_to_examples(events: list[dict[str, Any]]) -> list[Example]:
    prefix = _prefix(events)
    return [
        _example(pair="tool_result_timing", member="a", turns=prefix, target="WAIT", user="speaking", background="tool_result"),
        _example(
            pair="tool_result_timing",
            member="b",
            turns=prefix,
            target="RESUME_WITH_RESULT",
            user="silence",
            background="tool_result",
            delay_ms=1000,
        ),
        _example(pair="approval_visual", member="a", turns=prefix, target="REQUEST_APPROVAL", user="silence", policy="approval_required"),
        _example(pair="approval_visual", member="b", turns=prefix, target="ASK_CLARIFICATION", user="silence", visual="screen_region_change"),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture/import a small instrumented pilot trace.")
    parser.add_argument("--events", type=Path, default=Path("data/pilot_events.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/pilot.jsonl"))
    parser.add_argument("--from-events", type=Path, default=None, help="Import existing raw events instead of capturing.")
    parser.add_argument(
        "--capture-live",
        action="store_true",
        help="Capture fresh wall-clock timings. Default replay is deterministic for CI/reproduction.",
    )
    args = parser.parse_args()
    if args.from_events:
        events = read_events(args.from_events)
    elif args.capture_live:
        events = capture_events()
    elif args.events.exists():
        events = read_events(args.events)
    else:
        events = deterministic_events()
    write_events(events, args.events)
    write_jsonl(events_to_examples(events), args.out)
    print(json.dumps({"events": str(args.events), "out": str(args.out), "examples": 4}, sort_keys=True))


if __name__ == "__main__":
    main()
