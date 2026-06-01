"""Smoke tests for the new experiment modules.

These exercise the helper-level functions without re-running training,
so they stay fast.
"""

from __future__ import annotations

from pathlib import Path

from nanoim.experiments.occlusion import _evaluate as occ_evaluate, run_occlusion
from nanoim.experiments.statistical_tests import (
    _correct_vector,
    _paired_separation_vector,
    run_statistical_tests,
)
from nanoim.schema import read_jsonl


def test_correct_vector_matches_targets() -> None:
    examples = [e for e in read_jsonl(Path("data/hard.jsonl")) if e.split == "test"][:6]

    class _AlwaysCorrect:
        def predict_one(self, example) -> str:
            return example.target_action

    class _AlwaysWrong:
        def predict_one(self, example) -> str:
            return "_NOT_AN_ACTION_"

    assert _correct_vector(_AlwaysCorrect(), examples) == [1.0] * len(examples)
    assert _correct_vector(_AlwaysWrong(), examples) == [0.0] * len(examples)


def test_paired_separation_vector_groups_by_pair() -> None:
    examples = [e for e in read_jsonl(Path("data/hard.jsonl")) if e.split == "test"][
        :12
    ]

    class _AlwaysCorrect:
        def predict_one(self, example) -> str:
            return example.target_action

    paired = _paired_separation_vector(examples, _AlwaysCorrect())
    # When the predictor is always right, every pair separates.
    assert paired
    assert all(value == 1.0 for value in paired)


def test_statistical_tests_writes_pass_artifact(tmp_path: Path) -> None:
    out = tmp_path / "statistical_tests.json"
    result = run_statistical_tests(
        data_path=Path("data/hard.jsonl"),
        checkpoint_path=Path("runs/hard/full/seed_7/best.pt"),
        transformer_path=Path("runs/transformer/hard/seed_7/best.pt"),
        out=out,
        n_resamples=200,
        seed=7,
    )
    assert out.exists()
    assert result["split"] == "test"
    assert result["n_test_examples"] > 0
    # Stream-aware methods should be tight at TAA 1.0 in this committed snapshot.
    gru_ci = result["confidence_intervals_95pct"]["tiny_gru"][
        "temporal_aliasing_accuracy"
    ]
    assert gru_ci["mean"] == 1.0
    # Transcript-only method's CI should sit at or below the 0.5 oracle bound.
    majority_ci = result["confidence_intervals_95pct"]["transcript_majority"][
        "temporal_aliasing_accuracy"
    ]
    assert majority_ci["upper"] <= 0.5 or majority_ci["mean"] <= 0.5
    # The permutation test for GRU vs majority should reject the null at p < 0.05.
    p = result["paired_permutation_tests"]["tiny_gru"]["vs_transcript_majority_taa"][
        "p_value"
    ]
    assert p < 0.05


def test_occlusion_runs_clean_on_committed_checkpoints(tmp_path: Path) -> None:
    out = tmp_path / "occlusion.json"
    result = run_occlusion(
        data_path=Path("data/hard.jsonl"),
        checkpoints={
            "tiny_gru": Path("runs/hard/full/seed_7/best.pt"),
            "tiny_transformer": Path("runs/transformer/hard/seed_7/best.pt"),
        },
        out=out,
    )
    assert out.exists()
    # Baseline TAA on the committed full-model checkpoints should saturate at 1.0.
    assert (
        result["results"]["tiny_gru"]["baseline"]["temporal_aliasing_accuracy"] == 1.0
    )
    assert (
        result["results"]["tiny_transformer"]["baseline"]["temporal_aliasing_accuracy"]
        == 1.0
    )
    # user_audio_state should be the field with the largest TAA drop for both
    # architectures; the importance ranking exposes that.
    top = result["importance_ranking"][0]
    assert top["field"] == "audio"


def test_occ_evaluate_returns_expected_keys() -> None:
    examples = [e for e in read_jsonl(Path("data/hard.jsonl")) if e.split == "test"][:4]

    class _AlwaysWait:
        def predict_one(self, example) -> str:
            return "WAIT"

    metrics = occ_evaluate(_AlwaysWait(), examples)
    assert set(metrics) == {
        "temporal_aliasing_accuracy",
        "paired_separation_rate",
        "action_accuracy",
        "n_examples",
    }
    assert metrics["n_examples"] == len(examples)
