from __future__ import annotations

import unittest

from nanoim.baselines import FieldLookupBaseline, RuleHarnessBaseline, TranscriptMajorityBaseline
from nanoim.data.generate import generate_examples
from nanoim.eval import build_scorecard, compute_metrics, compute_sequence_metrics


class EvalMetricTests(unittest.TestCase):
    def setUp(self) -> None:
        self.examples = generate_examples("mini")
        self.required_metrics = {
            "temporal_aliasing_accuracy",
            "paired_separation_rate",
            "action_accuracy",
            "wait_vs_speak_accuracy",
            "false_interrupt_rate",
            "missed_interrupt_rate",
            "barge_in_recovery_time",
            "clarification_timing_score",
            "tool_weaving_score",
            "turn_based_baseline_delta",
            "trajectory_action_accuracy",
            "sequence_action_accuracy",
            "premature_action_rate",
            "premature_action_timestep_rate",
            "premature_action_ms",
            "action_latency_ms",
            "target_onset_latency_ms",
            "missed_target_rate",
            "stop_latency_ms",
            "barge_in_recovery_latency_ms",
            "premature_clarification_rate",
            "tool_resume_latency_ms",
        }

    def test_compute_metrics_exposes_required_keys(self) -> None:
        predictions = {example.example_id: example.target_action for example in self.examples}
        metrics = compute_metrics(self.examples, predictions, transcript_alias_accuracy=0.5)
        self.assertEqual(self.required_metrics, set(metrics))
        self.assertEqual(metrics["temporal_aliasing_accuracy"], 1.0)
        self.assertEqual(metrics["paired_separation_rate"], 1.0)
        self.assertEqual(metrics["turn_based_baseline_delta"], 0.5)

    def test_sequence_metrics_known_cases(self) -> None:
        example = next(
            example
            for example in self.examples
            if example.task_family == "barge_in_recovery" and example.target_action == "STOP_SPEAKING"
        )
        perfect_steps = {example.example_id: [turn.target_action for turn in example.turns]}
        premature_steps = {example.example_id: ["SPEAK", *[turn.target_action for turn in example.turns[1:]]]}
        missed_steps = {example.example_id: ["WAIT" for _ in example.turns]}

        perfect = compute_sequence_metrics([example], perfect_steps)
        premature = compute_sequence_metrics([example], premature_steps)
        missed = compute_sequence_metrics([example], missed_steps)

        self.assertEqual(perfect["sequence_action_accuracy"], 1.0)
        self.assertEqual(perfect["target_onset_latency_ms"], 0.0)
        self.assertEqual(perfect["missed_target_rate"], 0.0)
        self.assertGreater(premature["premature_action_rate"], 0.0)
        self.assertGreater(premature["premature_action_ms"], 0.0)
        self.assertEqual(missed["missed_target_rate"], 1.0)
        self.assertGreater(missed["barge_in_recovery_latency_ms"], 0.0)

    def test_transcript_majority_cannot_separate_alias_pairs(self) -> None:
        baseline = TranscriptMajorityBaseline().fit(self.examples)
        predictions = {example.example_id: baseline.predict_one(example) for example in self.examples}
        metrics = compute_metrics(self.examples, predictions)
        self.assertEqual(metrics["paired_separation_rate"], 0.0)
        self.assertLess(metrics["temporal_aliasing_accuracy"], 1.0)

    def test_rule_harness_uses_microturn_information(self) -> None:
        train = [example for example in self.examples if example.split == "train"]
        baseline = RuleHarnessBaseline().fit(train)
        predictions = {example.example_id: baseline.predict_one(example) for example in self.examples}
        transcript = TranscriptMajorityBaseline().fit(train)
        transcript_predictions = {
            example.example_id: transcript.predict_one(example) for example in self.examples
        }
        transcript_alias = compute_metrics(self.examples, transcript_predictions)[
            "temporal_aliasing_accuracy"
        ]
        metrics = compute_metrics(self.examples, predictions, transcript_alias_accuracy=transcript_alias)
        self.assertGreater(metrics["temporal_aliasing_accuracy"], transcript_alias)
        self.assertGreater(metrics["turn_based_baseline_delta"], 0.25)

    def test_field_lookup_is_a_strong_non_transcript_oracle(self) -> None:
        examples = generate_examples("noisy")
        train = [example for example in examples if example.split == "train"]
        test = [example for example in examples if example.split == "test"]
        baseline = FieldLookupBaseline().fit(train)
        predictions = {example.example_id: baseline.predict_one(example) for example in test}
        metrics = compute_metrics(test, predictions)

        self.assertEqual(metrics["temporal_aliasing_accuracy"], 1.0)
        self.assertEqual(metrics["paired_separation_rate"], 1.0)

    def test_scorecard_shape(self) -> None:
        baseline = RuleHarnessBaseline().fit(self.examples)
        scorecard = build_scorecard(
            examples=self.examples,
            predictor=baseline,
            suite="mini",
            baseline_name=baseline.name,
        )
        self.assertTrue(self.required_metrics.issubset(set(scorecard["metrics"])))
        self.assertIn("transcript_upper_bound", scorecard)
        self.assertIn("transcript_naive_bayes", scorecard)
        self.assertIn("by_task_family", scorecard)
        self.assertIn("by_split", scorecard)
        self.assertIn("failure_examples", scorecard)

    def test_breakdown_delta_matches_split_baseline(self) -> None:
        train = [example for example in self.examples if example.split == "train"]
        baseline = RuleHarnessBaseline().fit(train)
        scorecard = build_scorecard(
            examples=self.examples,
            predictor=baseline,
            suite="mini",
            baseline_name=baseline.name,
            eval_split="test",
        )
        self.assertEqual(
            scorecard["metrics"]["turn_based_baseline_delta"],
            scorecard["by_split"]["test"]["turn_based_baseline_delta"],
        )


if __name__ == "__main__":
    unittest.main()
