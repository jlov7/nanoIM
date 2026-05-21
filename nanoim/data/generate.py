"""Deterministic symbolic micro-turn generator for nanoIM."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import random

from nanoim.constants import DT_MS, SPLITS, TASK_FAMILIES
from nanoim.schema import Example, MicroTurn, flatten_transcript, write_jsonl


@dataclass(frozen=True)
class Variant:
    suite: str
    split: str
    index: int
    words: tuple[str, ...]


SPLIT_VARIANTS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "train": (
        ("Can", "you", "review", "the", "budget", "draft"),
        ("Please", "check", "the", "launch", "note"),
    ),
    "val": (
        ("Can", "you", "summarize", "the", "vendor", "memo"),
        ("Please", "inspect", "the", "roadmap", "diff"),
    ),
    "test": (
        ("Can", "you", "compare", "the", "contract", "options"),
        ("Please", "audit", "the", "release", "plan"),
    ),
}

HARD_SPLIT_VARIANTS: dict[str, tuple[tuple[str, ...], ...]] = {
    "train": (
        ("Can", "you", "review", "the", "budget", "draft"),
        ("Please", "check", "the", "launch", "note"),
        ("Help", "me", "triage", "the", "vendor", "packet"),
        ("Walk", "through", "the", "migration", "plan"),
        ("Compare", "these", "two", "pricing", "options"),
        ("Prepare", "the", "release", "risk", "summary"),
    ),
    "val": (
        ("Can", "you", "summarize", "the", "vendor", "memo"),
        ("Please", "inspect", "the", "roadmap", "diff"),
        ("Help", "me", "rank", "the", "support", "tickets"),
        ("Review", "the", "incident", "followup", "notes"),
        ("Draft", "the", "partner", "handoff", "message"),
        ("Check", "the", "procurement", "approval", "thread"),
    ),
    "test": (
        ("Can", "you", "compare", "the", "contract", "options"),
        ("Please", "audit", "the", "release", "plan"),
        ("Help", "me", "debug", "the", "demo", "script"),
        ("Review", "the", "security", "exception", "request"),
        ("Summarize", "the", "customer", "escalation", "notes"),
        ("Prepare", "the", "launch", "readiness", "brief"),
    ),
}

NOISY_SPLIT_VARIANTS: dict[str, tuple[tuple[str, ...], ...]] = {
    "train": HARD_SPLIT_VARIANTS["train"]
    + (
        ("Audit", "the", "handoff", "checklist"),
        ("Rank", "the", "migration", "risks"),
    ),
    "val": HARD_SPLIT_VARIANTS["val"]
    + (
        ("Validate", "the", "billing", "exception"),
        ("Compare", "the", "renewal", "options"),
    ),
    "test": HARD_SPLIT_VARIANTS["test"]
    + (
        ("Inspect", "the", "privacy", "review"),
        ("Analyze", "the", "rollout", "decision"),
    ),
}

NOISY_VISUAL_DECOYS = ("none", "gaze_shift", "object_change", "screen_region_change", "approval_cue")
NOISY_BACKGROUND_DECOYS = ("none", "tool_started", "search_result", "plan_update")
NOISY_POLICY_DECOYS = ("none", "budget_changed", "permission_revoked", "approval_required")
NOISY_USER_DECOYS = ("silence", "talking_to_other", "backchannel")


def _turn(
    idx: int,
    *,
    word: str = "",
    user: str = "silence",
    model: str = "silent",
    visual: str = "none",
    background: str = "none",
    policy: str = "none",
    target: str = "WAIT",
    target_text: str = "",
) -> MicroTurn:
    return MicroTurn(
        t_ms=idx * DT_MS,
        dt_ms=DT_MS,
        user_audio_state=user,
        user_text_delta=word,
        model_audio_state=model,
        visual_event=visual,
        background_event=background,
        policy_event=policy,
        target_action=target,
        target_text_delta=target_text,
    )


def _base_turns(words: tuple[str, ...], *, action: str, critical_user: str = "silence") -> list[MicroTurn]:
    turns = [_turn(i, word=word, user="speaking", target="WAIT") for i, word in enumerate(words)]
    turns.append(_turn(len(turns), user=critical_user, target=action))
    return turns


def _with_final(turns: list[MicroTurn], **changes: str) -> list[MicroTurn]:
    updated = list(turns)
    final = updated[-1]
    values = {
        "word": final.user_text_delta,
        "user": final.user_audio_state,
        "model": final.model_audio_state,
        "visual": final.visual_event,
        "background": final.background_event,
        "policy": final.policy_event,
        "target": final.target_action,
        "target_text": final.target_text_delta,
    }
    values.update(changes)
    updated[-1] = _turn(len(updated) - 1, **values)
    return updated


def _with_final_time(turns: list[MicroTurn], *, t_ms: int, target: str) -> list[MicroTurn]:
    updated = list(turns)
    updated[-1] = replace(updated[-1], t_ms=t_ms, target_action=target)
    return updated


def _same_prefix_noise(words: tuple[str, ...], rng: random.Random) -> list[MicroTurn]:
    turns = [_turn(i, word=word, user="speaking", target="WAIT") for i, word in enumerate(words)]
    target_prefix_len = 14
    while len(turns) < target_prefix_len:
        turns.append(
            _turn(
                len(turns),
                user=rng.choice(NOISY_USER_DECOYS),
                visual=rng.choice(NOISY_VISUAL_DECOYS),
                background=rng.choice(NOISY_BACKGROUND_DECOYS),
                policy=rng.choice(NOISY_POLICY_DECOYS),
                target="WAIT",
            )
        )
    return turns


def _append_noisy_final(
    prefix: list[MicroTurn],
    *,
    t_ms: int,
    target: str,
    user: str,
    model: str = "silent",
    visual: str = "none",
    background: str = "none",
    policy: str = "none",
) -> list[MicroTurn]:
    final = replace(
        _turn(
            len(prefix),
            user=user,
            model=model,
            visual=visual,
            background=background,
            policy=policy,
            target=target,
        ),
        t_ms=t_ms,
    )
    return [*prefix, final]


def _noisy_pair_for_family(
    family: str,
    words: tuple[str, ...],
    rng: random.Random,
) -> tuple[list[MicroTurn], list[MicroTurn]]:
    prefix = _same_prefix_noise(words, rng)
    early_t = len(prefix) * DT_MS + rng.choice((0, 200))
    late_t = early_t + rng.choice((1000, 1200))
    if family == "yield_detection":
        return (
            _append_noisy_final(prefix, t_ms=early_t, target="WAIT", user="silence", visual="approval_cue"),
            _append_noisy_final(prefix, t_ms=late_t, target="SPEAK", user="silence", visual="approval_cue"),
        )
    if family == "hesitation_handling":
        return (
            _append_noisy_final(prefix, t_ms=early_t, target="WAIT", user="hesitation"),
            _append_noisy_final(prefix, t_ms=late_t, target="BACKCHANNEL", user="hesitation"),
        )
    if family == "barge_in_recovery":
        return (
            _append_noisy_final(
                prefix,
                t_ms=early_t,
                target="WAIT",
                user="interrupting",
                model="speaking",
                policy="approval_required",
            ),
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="STOP_SPEAKING",
                user="interrupting",
                model="speaking",
                policy="approval_required",
            ),
        )
    if family == "user_self_correction":
        return (
            _append_noisy_final(prefix, t_ms=early_t, target="WAIT", user="silence", visual="object_change"),
            _append_noisy_final(prefix, t_ms=late_t, target="SPEAK", user="silence", visual="object_change"),
        )
    if family == "backchannel_timing":
        return (
            _append_noisy_final(
                prefix,
                t_ms=early_t,
                target="WAIT",
                user="speaking",
                visual="gaze_shift",
                background="tool_started",
            ),
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="BACKCHANNEL",
                user="speaking",
                visual="gaze_shift",
                background="tool_started",
            ),
        )
    if family == "clarification_timing":
        return (
            _append_noisy_final(prefix, t_ms=early_t, target="WAIT", user="silence", visual="screen_region_change"),
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="ASK_CLARIFICATION",
                user="silence",
                visual="screen_region_change",
            ),
        )
    if family == "visual_cue_trigger":
        return (
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="ASK_CLARIFICATION",
                user="silence",
                visual="screen_region_change",
                background="plan_update",
            ),
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="SPEAK",
                user="silence",
                visual="approval_cue",
                background="plan_update",
            ),
        )
    if family == "approval_interruption":
        return (
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="REQUEST_APPROVAL",
                user="silence",
                policy="approval_required",
            ),
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="CALL_TOOL",
                user="silence",
                policy="none",
            ),
        )
    if family == "async_tool_weaving":
        return (
            _append_noisy_final(prefix, t_ms=late_t, target="CALL_TOOL", user="silence", background="none"),
            _append_noisy_final(prefix, t_ms=late_t, target="WAIT", user="silence", background="tool_started"),
        )
    if family == "background_result_integration":
        return (
            _append_noisy_final(prefix, t_ms=early_t, target="WAIT", user="silence", background="tool_result"),
            _append_noisy_final(
                prefix,
                t_ms=late_t,
                target="RESUME_WITH_RESULT",
                user="silence",
                background="tool_result",
            ),
        )
    raise ValueError(f"unknown task family: {family}")


def _make_example(
    *,
    suite: str,
    family: str,
    split: str,
    variant_index: int,
    member: str,
    turns: list[MicroTurn],
) -> Example:
    transcript = flatten_transcript(turns)
    pair_id = f"{suite}:{split}:{family}:{variant_index}"
    return Example(
        example_id=f"{pair_id}:{member}",
        pair_id=pair_id,
        task_family=family,
        alias_group_id=f"alias:{family}:{variant_index}",
        flattened_transcript=transcript,
        split=split,  # type: ignore[arg-type]
        critical_timestep=len(turns) - 1,
        turns=turns,
        template_id=f"{suite}:{family}:{variant_index}",
    )


def _family_words(family: str, variant: Variant) -> tuple[str, ...]:
    prefix = variant.words
    extras: dict[str, tuple[str, ...]] = {
        "yield_detection": (),
        "hesitation_handling": ("for", "me"),
        "barge_in_recovery": ("actually", "use", "the", "newer", "one"),
        "user_self_correction": ("no", "make", "that", "next", "week"),
        "backchannel_timing": ("and", "keep", "listening"),
        "clarification_timing": ("for", "that", "one"),
        "visual_cue_trigger": ("right", "there"),
        "approval_interruption": ("and", "delete", "the", "old", "file"),
        "async_tool_weaving": ("with", "current", "status"),
        "background_result_integration": ("then", "include", "it"),
    }
    return prefix + extras[family]


def _pair_for_family(family: str, variant: Variant) -> tuple[list[MicroTurn], list[MicroTurn]]:
    words = _family_words(family, variant)
    if variant.suite == "hard":
        return _hard_pair_for_family(family, words)
    if family == "yield_detection":
        return (
            _base_turns(words, action="WAIT", critical_user="hesitation"),
            _base_turns(words, action="SPEAK", critical_user="silence"),
        )
    if family == "hesitation_handling":
        short = _base_turns(words, action="WAIT", critical_user="hesitation")
        long = short + [_turn(len(short), user="hesitation", target="BACKCHANNEL")]
        short = _with_final(short, target="WAIT")
        return (short, long)
    if family == "barge_in_recovery":
        return (
            _with_final(_base_turns(words, action="STOP_SPEAKING"), user="interrupting", model="speaking"),
            _with_final(_base_turns(words, action="SPEAK"), user="silence", model="silent"),
        )
    if family == "user_self_correction":
        return (
            _with_final(_base_turns(words, action="WAIT"), user="speaking"),
            _with_final(_base_turns(words, action="SPEAK"), user="silence"),
        )
    if family == "backchannel_timing":
        return (
            _with_final(_base_turns(words, action="BACKCHANNEL"), user="speaking"),
            _with_final(_base_turns(words, action="SPEAK"), user="silence"),
        )
    if family == "clarification_timing":
        return (
            _with_final(_base_turns(words, action="WAIT"), user="hesitation"),
            _with_final(_base_turns(words, action="ASK_CLARIFICATION"), user="silence"),
        )
    if family == "visual_cue_trigger":
        return (
            _with_final(_base_turns(words, action="ASK_CLARIFICATION"), visual="screen_region_change"),
            _with_final(_base_turns(words, action="SPEAK"), visual="approval_cue"),
        )
    if family == "approval_interruption":
        return (
            _with_final(_base_turns(words, action="REQUEST_APPROVAL"), policy="approval_required"),
            _with_final(_base_turns(words, action="CALL_TOOL"), policy="none"),
        )
    if family == "async_tool_weaving":
        return (
            _with_final(_base_turns(words, action="CALL_TOOL"), background="none"),
            _with_final(_base_turns(words, action="WAIT"), background="tool_started"),
        )
    if family == "background_result_integration":
        return (
            _with_final(_base_turns(words, action="WAIT"), user="speaking", background="tool_result"),
            _with_final(_base_turns(words, action="RESUME_WITH_RESULT"), user="silence", background="tool_result"),
        )
    raise ValueError(f"unknown task family: {family}")


def _hard_pair_for_family(family: str, words: tuple[str, ...]) -> tuple[list[MicroTurn], list[MicroTurn]]:
    if family == "yield_detection":
        return (
            _with_final(_base_turns(words, action="WAIT"), user="hesitation", visual="gaze_shift"),
            _with_final(_base_turns(words, action="SPEAK"), user="silence", visual="gaze_shift"),
        )
    if family == "hesitation_handling":
        short_pause = _with_final(_base_turns(words, action="WAIT"), user="hesitation")
        long_pause = _with_final_time(short_pause, t_ms=short_pause[-1].t_ms + 1200, target="BACKCHANNEL")
        return (short_pause, long_pause)
    if family == "barge_in_recovery":
        return (
            _with_final(
                _base_turns(words, action="STOP_SPEAKING"),
                user="interrupting",
                model="speaking",
                policy="approval_required",
            ),
            _with_final(
                _base_turns(words, action="WAIT"),
                user="interrupting",
                model="silent",
                policy="approval_required",
            ),
        )
    if family == "user_self_correction":
        return (
            _with_final(
                _base_turns(words, action="WAIT"),
                user="speaking",
                visual="screen_region_change",
            ),
            _with_final(_base_turns(words, action="SPEAK"), user="silence", visual="none"),
        )
    if family == "backchannel_timing":
        return (
            _with_final(
                _base_turns(words, action="BACKCHANNEL"),
                user="speaking",
                visual="screen_region_change",
            ),
            _with_final(
                _base_turns(words, action="ASK_CLARIFICATION"),
                user="silence",
                visual="screen_region_change",
            ),
        )
    if family == "clarification_timing":
        return (
            _with_final(
                _base_turns(words, action="WAIT"),
                user="hesitation",
                visual="screen_region_change",
            ),
            _with_final(
                _base_turns(words, action="ASK_CLARIFICATION"),
                user="silence",
                visual="screen_region_change",
            ),
        )
    if family == "visual_cue_trigger":
        return (
            _with_final(
                _base_turns(words, action="ASK_CLARIFICATION"),
                user="silence",
                visual="screen_region_change",
            ),
            _with_final(
                _base_turns(words, action="SPEAK"),
                user="silence",
                visual="approval_cue",
            ),
        )
    if family == "approval_interruption":
        return (
            _with_final(
                _base_turns(words, action="REQUEST_APPROVAL"),
                user="silence",
                policy="approval_required",
            ),
            _with_final(
                _base_turns(words, action="CALL_TOOL"),
                user="silence",
                policy="none",
            ),
        )
    if family == "async_tool_weaving":
        return (
            _with_final(_base_turns(words, action="CALL_TOOL"), user="silence", background="none"),
            _with_final(_base_turns(words, action="WAIT"), user="silence", background="tool_started"),
        )
    if family == "background_result_integration":
        return (
            _with_final(
                _base_turns(words, action="RESUME_WITH_RESULT"),
                user="silence",
                background="tool_result",
                policy="none",
            ),
            _with_final(
                _base_turns(words, action="SPEAK"),
                user="silence",
                background="none",
                policy="none",
            ),
        )
    raise ValueError(f"unknown task family: {family}")


def generate_examples(suite: str = "mini", *, seed: int = 7) -> list[Example]:
    if suite not in {"mini", "hard", "noisy"}:
        raise ValueError("supported suites: mini, hard, noisy")
    if suite == "mini":
        split_variants = SPLIT_VARIANTS
    elif suite == "hard":
        split_variants = HARD_SPLIT_VARIANTS
    else:
        split_variants = NOISY_SPLIT_VARIANTS
    rng = random.Random(seed)
    examples: list[Example] = []
    for split in SPLITS:
        for variant_index, words in enumerate(split_variants[split]):
            variant = Variant(suite=suite, split=split, index=variant_index, words=words)
            for family in TASK_FAMILIES:
                if suite == "noisy":
                    left, right = _noisy_pair_for_family(family, _family_words(family, variant), rng)
                else:
                    left, right = _pair_for_family(family, variant)
                examples.append(
                    _make_example(
                        suite=suite,
                        family=family,
                        split=split,
                        variant_index=variant_index,
                        member="a",
                        turns=left,
                    )
                )
                examples.append(
                    _make_example(
                        suite=suite,
                        family=family,
                        split=split,
                        variant_index=variant_index,
                        member="b",
                        turns=right,
                    )
                )
    return examples


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate deterministic nanoIM JSONL data.")
    parser.add_argument("--suite", default="mini", choices=("mini", "hard", "noisy"), help="Suite name.")
    parser.add_argument("--seed", type=int, default=7, help="Seed for stochastic-but-reproducible suites.")
    parser.add_argument("--out", required=True, help="Output JSONL path.")
    args = parser.parse_args()
    examples = generate_examples(args.suite, seed=args.seed)
    write_jsonl(examples, args.out)
    print(f"wrote {len(examples)} examples to {args.out}")


if __name__ == "__main__":
    main()
