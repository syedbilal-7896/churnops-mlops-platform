"""Plan independent-customer counts without accessing data or fitted models."""

from math import ceil, sqrt
from statistics import NormalDist

from scipy.stats import binom

Z = NormalDist().inv_cdf(0.975)


def width_bound(count: int) -> float:
    """Largest possible half-width of a nominal 95% Wilson interval."""
    if count < 1:
        raise ValueError("Require one or more observations")
    return Z / (2 * sqrt(count + Z**2))


def class_size(half_width: float) -> int:
    if not 0 < half_width < 0.5:
        raise ValueError("Specify a proportion between zero and one half")
    return ceil(Z**2 * (1 / (4 * half_width**2) - 1))


def sufficient_probability(n: int, minimum: int, prevalence: float) -> float:
    """Probability of at least minimum events AND minimum non-events."""
    if n < 0 or minimum < 1 or not 0 < prevalence < 1:
        raise ValueError("Invalid count or prevalence")
    if n < 2 * minimum:
        return 0.0
    lower = binom.cdf(minimum - 1, n, prevalence)
    upper = binom.sf(n - minimum, n, prevalence)
    return float(max(0, 1 - lower - upper))


def required_total(minimum: int, prevalence: float, assurance: float) -> int:
    """Smallest planned total under independent identically distributed labels."""
    if not 0 < assurance < 1:
        raise ValueError("Invalid assurance")
    lo, hi = 0, 2 * minimum
    while sufficient_probability(hi, minimum, prevalence) < assurance:
        hi *= 2
        if hi > 10**9:
            raise ValueError("Outside supported planning range")
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if sufficient_probability(mid, minimum, prevalence) >= assurance:
            hi = mid
        else:
            lo = mid
    return hi


if __name__ == "__main__":
    target = class_size(0.05)
    print(f"At 30 per class the half-width bound is {width_bound(30):.2%}")
    print(f"Target per class for five points is {target}")
    for rate in (0.05, 0.10, 0.15, 0.20):
        print(
            f"{rate:.0%} assumed prevalence → {required_total(target, rate, 0.95):,} customers"
        )
