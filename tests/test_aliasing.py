from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import replace
import unittest

from nanoim.baselines import TranscriptMajorityBaseline
from nanoim.constants import DT_MS, TASK_FAMILIES, TRANSCRIPT_FORBIDDEN_KEYS
from nanoim.data.generate import generate_examples
from nanoim.features import microturn_features, transcript_features


class AliasingGeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.examples = generate_examples("mini")

    def test_has_at_least_ten_task_families(self) -> None:
        self.assertEqual(set(TASK_FAMILIES), {example.task_family for example in self.examples})
        self.assertGreaterEqual(len({example.task_family for example in self.examples}), 10)

    def test_alias_pairs_share_transcript_and_differ_in_target(self) -> None:
        grouped = defaultdict(list)
        for example in self.examples:
            grouped[example.pair_id].append(example)

        self.assertTrue(grouped)
        for pair in grouped.values():
            self.assertEqual(len(pair), 2)
            self.assertEqual(len({example.flattened_transcript for example in pair}), 1)
            self.assertEqual(len({example.target_action for example in pair}), 2)

    def test_transcript_features_are_identical_for_pairs_and_do_not_leak_labels(self) -> None:
        grouped = defaultdict(list)
        for example in self.examples:
            grouped[example.pair_id].append(example)

        for pair in grouped.values():
            left, right = pair
            self.assertEqual(transcript_features(left), transcript_features(right))
            encoded = json.dumps(transcript_features(left), sort_keys=True)
            for forbidden in TRANSCRIPT_FORBIDDEN_KEYS:
                self.assertNotIn(forbidden, encoded)
            self.assertNotIn("[hesitation]", encoded)
            self.assertNotIn("[interrupt]", encoded)
            self.assertNotIn("[tool_result]", encoded)
            self.assertNotIn("[visual_cue]", encoded)

    def test_microturn_features_differ_for_alias_pairs(self) -> None:
        grouped = defaultdict(list)
        for example in self.examples:
            grouped[example.pair_id].append(example)

        for pair in grouped.values():
            left, right = pair
            self.assertNotEqual(microturn_features(left), microturn_features(right))

    def test_test_split_uses_held_out_transcripts(self) -> None:
        train_transcripts = {
            example.flattened_transcript for example in self.examples if example.split == "train"
        }
        test_transcripts = {
            example.flattened_transcript for example in self.examples if example.split == "test"
        }
        self.assertTrue(train_transcripts)
        self.assertTrue(test_transcripts)
        self.assertTrue(train_transcripts.isdisjoint(test_transcripts))

    def test_hard_suite_preserves_alias_contract(self) -> None:
        examples = generate_examples("hard")
        grouped = defaultdict(list)
        for example in examples:
            grouped[example.pair_id].append(example)

        self.assertEqual(len(examples), 360)
        for pair in grouped.values():
            self.assertEqual(len(pair), 2)
            self.assertEqual(len({example.flattened_transcript for example in pair}), 1)
            self.assertEqual(len({example.target_action for example in pair}), 2)

        train_transcripts = {
            example.flattened_transcript for example in examples if example.split == "train"
        }
        test_transcripts = {
            example.flattened_transcript for example in examples if example.split == "test"
        }
        self.assertTrue(train_transcripts.isdisjoint(test_transcripts))

    def test_noisy_suite_is_seeded_and_preserves_alias_contract(self) -> None:
        first = generate_examples("noisy", seed=13)
        second = generate_examples("noisy", seed=13)
        different = generate_examples("noisy", seed=17)

        self.assertEqual(
            [json.dumps(example, default=str) for example in first],
            [json.dumps(example, default=str) for example in second],
        )
        self.assertNotEqual(
            [example_to_signature(example) for example in first],
            [example_to_signature(example) for example in different],
        )

        grouped = defaultdict(list)
        for example in first:
            grouped[example.pair_id].append(example)

        self.assertEqual(len(first), 480)
        for pair in grouped.values():
            self.assertEqual(len(pair), 2)
            self.assertEqual(len({example.flattened_transcript for example in pair}), 1)
            self.assertEqual(len({example.target_action for example in pair}), 2)
            self.assertEqual(len({len(example.turns) for example in pair}), 1)
            self.assertEqual(transcript_features(pair[0]), transcript_features(pair[1]))

        train_transcripts = {
            example.flattened_transcript for example in first if example.split == "train"
        }
        test_transcripts = {
            example.flattened_transcript for example in first if example.split == "test"
        }
        self.assertTrue(train_transcripts.isdisjoint(test_transcripts))

    def test_noisy_suite_transcripts_do_not_contain_event_or_seed_markers(self) -> None:
        examples = generate_examples("noisy", seed=19)
        forbidden_text = {
            "hesitation",
            "interrupt",
            "tool_result",
            "tool_started",
            "approval_required",
            "screen_region_change",
            "seed",
            "member",
        }
        for example in examples:
            transcript = example.flattened_transcript.lower()
            for marker in forbidden_text:
                self.assertNotIn(marker, transcript)
            encoded = json.dumps(transcript_features(example), sort_keys=True)
            for forbidden in TRANSCRIPT_FORBIDDEN_KEYS:
                self.assertNotIn(forbidden, encoded)

    def test_transcript_baseline_is_invariant_to_metadata_and_event_poisoning(self) -> None:
        examples = generate_examples("hard") + generate_examples("noisy", seed=7)
        train = [example for example in examples if example.split == "train"]
        baseline = TranscriptMajorityBaseline().fit(train)

        for example in [example for example in examples if example.split == "test"][:40]:
            poisoned_turns = [
                replace(
                    turn,
                    t_ms=999_999,
                    user_audio_state="interrupting",
                    model_audio_state="speaking",
                    visual_event="approval_cue",
                    background_event="tool_result",
                    policy_event="approval_required",
                    target_action="CALL_TOOL",
                )
                for turn in example.turns
            ]
            poisoned = replace(
                example,
                pair_id="poisoned-pair-id",
                task_family="poisoned_task_family",
                alias_group_id="poisoned-alias",
                template_id="poisoned-template",
                critical_timestep=len(poisoned_turns) - 1,
                turns=poisoned_turns,
            )
            self.assertEqual(transcript_features(example), transcript_features(poisoned))
            self.assertEqual(baseline.predict_one(example), baseline.predict_one(poisoned))


    def test_alias_pairs_have_equal_turn_counts_in_every_suite(self) -> None:
        # Members of an alias pair must differ only in micro-turn semantics, never in
        # structural sequence length, or a model could separate them by counting turns.
        for suite in ("mini", "hard", "noisy"):
            examples = generate_examples(suite, seed=7)
            grouped = defaultdict(list)
            for example in examples:
                grouped[example.pair_id].append(example)
            for pair_id, pair in grouped.items():
                self.assertEqual(
                    len({len(example.turns) for example in pair}),
                    1,
                    f"{suite} pair {pair_id} has unequal turn counts",
                )
                self.assertEqual(
                    len({example.critical_timestep for example in pair}),
                    1,
                    f"{suite} pair {pair_id} has unequal critical_timestep",
                )

    def test_timestamps_are_monotonic_and_dt_ms_is_canonical_cadence(self) -> None:
        # t_ms is the authoritative event clock: it never goes backwards, and a pause
        # (e.g. hesitation) appears as a forward jump in t_ms. dt_ms is the fixed
        # sampling cadence (DT_MS), not the inter-event delta, so it stays constant
        # even across a pause. This is the invariant to check instead of assuming
        # dt_ms == t_ms[i] - t_ms[i-1].
        for suite in ("mini", "hard", "noisy"):
            for example in generate_examples(suite, seed=7):
                times = [turn.t_ms for turn in example.turns]
                self.assertEqual(times, sorted(times), f"{suite} {example.example_id} has non-monotonic t_ms")
                for turn in example.turns:
                    self.assertEqual(turn.dt_ms, DT_MS, f"{suite} {example.example_id} dt_ms is not the canonical cadence")


def example_to_signature(example) -> tuple[object, ...]:
    return (
        example.example_id,
        example.flattened_transcript,
        example.target_action,
        tuple(
            (
                turn.t_ms,
                turn.user_audio_state,
                turn.model_audio_state,
                turn.visual_event,
                turn.background_event,
                turn.policy_event,
                turn.target_action,
            )
            for turn in example.turns
        ),
    )


if __name__ == "__main__":
    unittest.main()
