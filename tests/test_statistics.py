from __future__ import annotations

from nanoim.statistics import bootstrap_ci, paired_permutation_test


def test_bootstrap_ci_on_empty_returns_zeros() -> None:
    result = bootstrap_ci([], n_resamples=100)
    assert result["mean"] == 0.0
    assert result["n_samples"] == 0


def test_bootstrap_ci_on_constants_collapses_to_the_constant() -> None:
    ones = bootstrap_ci([1.0] * 20, n_resamples=1000)
    assert ones["mean"] == 1.0
    assert ones["lower"] == 1.0
    assert ones["upper"] == 1.0

    zeros = bootstrap_ci([0.0] * 20, n_resamples=1000)
    assert zeros["mean"] == 0.0
    assert zeros["lower"] == 0.0
    assert zeros["upper"] == 0.0


def test_bootstrap_ci_brackets_the_mean_for_a_balanced_sample() -> None:
    sample = [1.0, 0.0] * 60
    result = bootstrap_ci(sample, n_resamples=2000)
    assert result["mean"] == 0.5
    assert result["lower"] < 0.5 < result["upper"]
    assert result["upper"] - result["lower"] < 0.25


def test_bootstrap_ci_is_deterministic_under_same_seed() -> None:
    sample = [1.0, 0.0] * 60
    a = bootstrap_ci(sample, n_resamples=1000, seed=42)
    b = bootstrap_ci(sample, n_resamples=1000, seed=42)
    assert a == b


def test_paired_permutation_test_identical_pairs_give_p_one() -> None:
    a = [1.0] * 20
    b = [1.0] * 20
    result = paired_permutation_test(a, b, n_resamples=1000)
    assert result["observed_diff"] == 0.0
    assert result["p_value"] == 1.0


def test_paired_permutation_test_strict_dominance_gives_p_zero() -> None:
    a = [1.0] * 20
    b = [0.0] * 20
    result = paired_permutation_test(a, b, n_resamples=2000)
    assert result["observed_diff"] == 1.0
    assert result["p_value"] == 0.0


def test_paired_permutation_test_rejects_length_mismatch() -> None:
    import pytest

    with pytest.raises(ValueError):
        paired_permutation_test([1.0, 0.0], [1.0, 0.0, 1.0])


def test_paired_permutation_test_is_deterministic_under_same_seed() -> None:
    a = [1.0, 0.0] * 30
    b = [0.0, 1.0] * 30
    first = paired_permutation_test(a, b, n_resamples=500, seed=7)
    second = paired_permutation_test(a, b, n_resamples=500, seed=7)
    assert first == second
