from __future__ import annotations

from nanoim.baselines import RuleHarnessBaseline
from nanoim.controls import mismatch_streams, scramble_timing
from nanoim.data.pilot import events_to_examples


EVENTS = [
    {"event_id": "e0", "t_ms": 30, "kind": "text", "text": "compare"},
    {"event_id": "e1", "t_ms": 50, "kind": "text", "text": "the"},
    {"event_id": "e2", "t_ms": 70, "kind": "text", "text": "release"},
    {"event_id": "e3", "t_ms": 90, "kind": "text", "text": "options"},
    {"event_id": "e4", "t_ms": 140, "kind": "vad", "state": "hesitation"},
    {"event_id": "e5", "t_ms": 160, "kind": "tool_start", "tool": "local_check"},
    {"event_id": "e6", "t_ms": 240, "kind": "tool_result", "tool": "local_check"},
    {"event_id": "e7", "t_ms": 250, "kind": "policy", "event": "approval_required"},
    {"event_id": "e8", "t_ms": 260, "kind": "visual", "event": "screen_region_change"},
]


def test_pilot_importer_creates_alias_pairs_without_transcript_leakage() -> None:
    examples = events_to_examples(EVENTS)

    assert len(examples) == 4
    by_pair = {pair_id: [example for example in examples if example.pair_id == pair_id] for pair_id in {ex.pair_id for ex in examples}}
    assert set(by_pair) == {"pilot:tool_result_timing", "pilot:approval_visual"}

    for pair in by_pair.values():
        assert len({example.flattened_transcript for example in pair}) == 1
        assert len({example.target_action for example in pair}) == 2
        assert all(example.split == "test" for example in pair)


def test_adversarial_controls_preserve_transcript_surface() -> None:
    examples = events_to_examples(EVENTS)

    scrambled = scramble_timing(examples)
    mismatched = mismatch_streams(examples, seed=3)

    assert [example.flattened_transcript for example in scrambled] == [example.flattened_transcript for example in examples]
    assert [example.target_action for example in scrambled] == [example.target_action for example in examples]
    assert [turn.t_ms for turn in scrambled[0].turns] != [turn.t_ms for turn in examples[0].turns]

    assert [example.flattened_transcript for example in mismatched] == [example.flattened_transcript for example in examples]
    assert [example.target_action for example in mismatched] == [example.target_action for example in examples]


def test_rule_harness_separates_regenerated_pilot_alias_pairs() -> None:
    examples = events_to_examples(EVENTS)
    predictor = RuleHarnessBaseline().fit(examples)

    predictions = {example.example_id: predictor.predict_one(example) for example in examples}

    assert predictions == {
        "pilot:approval_visual:a": "REQUEST_APPROVAL",
        "pilot:approval_visual:b": "ASK_CLARIFICATION",
        "pilot:tool_result_timing:a": "WAIT",
        "pilot:tool_result_timing:b": "RESUME_WITH_RESULT",
    }
