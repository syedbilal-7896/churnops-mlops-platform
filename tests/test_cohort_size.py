import pytest

from scripts.cohort_size import (
    class_size,
    required_total,
    sufficient_probability,
    width_bound,
)


def test_wilson_bound():
    n = class_size(0.05)
    assert n == 381
    assert width_bound(n) <= 0.05 < width_bound(n - 1)
    assert width_bound(30) > 0.16


def test_joint_assurance_counts_both_tails():
    assert sufficient_probability(3, 2, 0.5) == 0
    assert sufficient_probability(4, 2, 0.5) == pytest.approx(6 / 16)
    assert required_total(1, 0.5, 0.5) == 2


@pytest.mark.parametrize("rate", [0.05, 0.10, 0.15, 0.20, 0.95])
def test_total_is_minimal(rate):
    n = required_total(381, rate, 0.95)
    assert sufficient_probability(n, 381, rate) >= 0.95
    assert sufficient_probability(n - 1, 381, rate) < 0.95


def test_invalid_assumptions():
    for value in [0, 1, float("nan")]:
        with pytest.raises(ValueError):
            required_total(381, value, 0.95)
        with pytest.raises(ValueError):
            required_total(381, 0.15, value)
        with pytest.raises(ValueError):
            class_size(value)
    with pytest.raises(ValueError):
        width_bound(0)
