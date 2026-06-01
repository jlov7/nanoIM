"""Invariant tests for the deterministic data generator across many seeds.

These assert the contract that holds regardless of seed:
- Every pair in every suite must have exactly two members.
- Both members must share the identical flattened transcript.
- Both members must have different target actions.
- Both members must have the same number of micro-turns.
- t_ms must be monotonic non-decreasing across every example's turns.
- dt_ms must be the canonical cadence on every turn.
- The transcript must not contain any of the forbidden metadata fields.
"""

from __future__ import annotations

from collections import defaultdict

import pytest

from nanoim.constants import DT_MS, TASK_FAMILIES, TRANSCRIPT_FORBIDDEN_KEYS
from nanoim.data.generate import generate_examples
from nanoim.features import transcript_features


SEEDS = (1, 3, 7, 11, 13, 17, 23, 29, 31, 37, 41, 43)
SUITES = ("mini", "hard", "noisy")


@pytest.mark.parametrize("suite", SUITES)
@pytest.mark.parametrize("seed", SEEDS)
def test_alias_pair_contract_holds_for_every_suite_and_seed(
    suite: str, seed: int
) -> None:
    examples = generate_examples(suite, seed=seed)
    grouped: dict[str, list] = defaultdict(list)
    for example in examples:
        grouped[example.pair_id].append(example)

    assert grouped, f"{suite}/{seed} produced no examples"
    for pair_id, pair in grouped.items():
        assert len(pair) == 2, f"{suite}/{seed} pair {pair_id} has {len(pair)} members"
        assert pair[0].flattened_transcript == pair[1].flattened_transcript, (
            f"{suite}/{seed} pair {pair_id} has mismatched transcripts"
        )
        assert pair[0].target_action != pair[1].target_action, (
            f"{suite}/{seed} pair {pair_id} has identical target actions"
        )
        assert len(pair[0].turns) == len(pair[1].turns), (
            f"{suite}/{seed} pair {pair_id} has unequal turn counts"
        )
        assert pair[0].critical_timestep == pair[1].critical_timestep, (
            f"{suite}/{seed} pair {pair_id} has unequal critical timesteps"
        )


@pytest.mark.parametrize("suite", SUITES)
@pytest.mark.parametrize("seed", SEEDS)
def test_t_ms_is_monotonic_for_every_example(suite: str, seed: int) -> None:
    for example in generate_examples(suite, seed=seed):
        times = [turn.t_ms for turn in example.turns]
        assert times == sorted(times), (
            f"{suite}/{seed} {example.example_id} has non-monotonic t_ms: {times}"
        )


@pytest.mark.parametrize("suite", SUITES)
@pytest.mark.parametrize("seed", SEEDS)
def test_dt_ms_is_the_canonical_cadence(suite: str, seed: int) -> None:
    for example in generate_examples(suite, seed=seed):
        for turn in example.turns:
            assert turn.dt_ms == DT_MS, (
                f"{suite}/{seed} {example.example_id} has dt_ms={turn.dt_ms} "
                f"(expected {DT_MS})"
            )


@pytest.mark.parametrize("suite", SUITES)
@pytest.mark.parametrize("seed", SEEDS)
def test_transcript_features_never_leak_forbidden_metadata(
    suite: str, seed: int
) -> None:
    for example in generate_examples(suite, seed=seed):
        features = transcript_features(example)
        for forbidden in TRANSCRIPT_FORBIDDEN_KEYS:
            assert forbidden not in features, (
                f"{suite}/{seed} {example.example_id} leaks {forbidden} "
                f"in transcript features"
            )


@pytest.mark.parametrize("suite", SUITES)
@pytest.mark.parametrize("seed", SEEDS)
def test_every_task_family_is_covered(suite: str, seed: int) -> None:
    examples = generate_examples(suite, seed=seed)
    seen_families = {example.task_family for example in examples}
    missing: set[str] = set(TASK_FAMILIES) - seen_families
    assert not missing, f"{suite}/{seed} missing families: {sorted(missing)}"


@pytest.mark.parametrize("suite", SUITES)
def test_generator_is_deterministic_under_fixed_seed(suite: str) -> None:
    first = generate_examples(suite, seed=7)
    second = generate_examples(suite, seed=7)
    assert len(first) == len(second)
    for left, right in zip(first, second, strict=True):
        assert left.example_id == right.example_id
        assert left.pair_id == right.pair_id
        assert left.target_action == right.target_action
        assert left.flattened_transcript == right.flattened_transcript
        assert len(left.turns) == len(right.turns)
        for lt, rt in zip(left.turns, right.turns, strict=True):
            assert lt.t_ms == rt.t_ms
            assert lt.target_action == rt.target_action
            assert lt.user_audio_state == rt.user_audio_state
