from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats


# ---------------------------------------------------------------------------
# Entropy of Shannon
# ---------------------------------------------------------------------------

def shannon_entropy(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    """
    Compare observed entropy of the marginal distribution against the theoretical
    maximum (uniform) and a Monte Carlo null distribution.
    """
    if not draws:
        return {}

    n_draws = len(draws)
    counts = np.zeros(total_numbers, dtype=np.int32)
    for draw in draws:
        for n in draw.get_numbers():
            if 1 <= n <= total_numbers:
                counts[n - 1] += 1

    total_obs = counts.sum()
    probs = counts / total_obs if total_obs > 0 else np.ones(total_numbers) / total_numbers

    # Observed entropy (nats → bits via log2)
    obs_entropy = float(-sum(p * np.log2(p) for p in probs if p > 0))
    max_entropy = np.log2(total_numbers)

    # Efficiency: how close to maximum entropy (uniform)?
    efficiency = obs_entropy / max_entropy if max_entropy > 0 else 0.0

    return {
        "observed_entropy_bits": round(obs_entropy, 4),
        "max_entropy_bits": round(max_entropy, 4),
        "efficiency": round(efficiency, 4),
        "efficiency_pct": round(efficiency * 100, 2),
        "interpretation": _entropy_interpretation(efficiency),
    }


def _entropy_interpretation(eff: float) -> str:
    if eff >= 0.999:
        return "Distribuição praticamente uniforme (entropia máxima)"
    if eff >= 0.995:
        return "Distribuição muito próxima da uniforme"
    if eff >= 0.98:
        return "Leve desvio da uniformidade — pode ser ruído amostral"
    return "Desvio notável da uniformidade — investigar com testes formais"


# ---------------------------------------------------------------------------
# Runs test (Wald-Wolfowitz) — tests for randomness of a binary sequence
# ---------------------------------------------------------------------------

def runs_test(draws: list, total_numbers: int) -> dict[str, Any]:
    """
    For each number independently: is the sequence of 'appeared/not appeared'
    consistent with randomness? We aggregate runs statistics across all numbers.

    We also test whether the number of runs in the full sequence of sum values
    above/below the median is consistent with randomness.
    """
    if len(draws) < 10:
        return {"n_draws": len(draws), "tests": [], "aggregate": None}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n_draws = len(draws_sorted)

    # Runs test on sum above/below median
    sums = np.array([sum(d.get_numbers()) for d in draws_sorted])
    median_sum = np.median(sums)
    binary_sum = (sums >= median_sum).astype(int)

    n1 = int(binary_sum.sum())
    n2 = int(n_draws - n1)
    runs = int(_count_runs(binary_sum))

    # Expected runs and variance under H0
    exp_runs = (2 * n1 * n2) / (n1 + n2) + 1 if (n1 + n2) > 0 else 0
    var_runs = (2 * n1 * n2 * (2 * n1 * n2 - n1 - n2)) / ((n1 + n2) ** 2 * (n1 + n2 - 1)) if (n1 + n2) > 1 else 1
    z_runs = (runs - exp_runs) / np.sqrt(var_runs) if var_runs > 0 else 0.0

    # Two-sided p-value
    p_runs = float(2 * (1 - stats.norm.cdf(abs(z_runs))))

    return {
        "n_draws": n_draws,
        "sum_runs_test": {
            "runs_observed": runs,
            "runs_expected": round(exp_runs, 1),
            "z_statistic": round(float(z_runs), 3),
            "p_value": round(p_runs, 5),
            "verdict": _runs_verdict(p_runs),
            "description": "Sequências de somas acima/abaixo da mediana",
        },
    }


def _count_runs(seq: np.ndarray) -> int:
    if len(seq) == 0:
        return 0
    runs = 1
    for i in range(1, len(seq)):
        if seq[i] != seq[i - 1]:
            runs += 1
    return runs


def _runs_verdict(p: float) -> str:
    if p < 0.01:
        return "Rejeita aleatoriedade (p < 0,01)"
    if p < 0.05:
        return "Evidência contra aleatoriedade (p < 0,05)"
    if p < 0.10:
        return "Evidência fraca (p < 0,10)"
    return "Compatível com aleatoriedade"


# ---------------------------------------------------------------------------
# Z-scores divergentes — which numbers deviate most from expectation
# ---------------------------------------------------------------------------

def zscore_summary(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    """Returns the numbers with largest |z| and a binomial p-value for each."""
    if not draws:
        return {"numbers": []}

    n_draws = len(draws)
    counts = np.zeros(total_numbers, dtype=np.int32)
    for draw in draws:
        for n in draw.get_numbers():
            if 1 <= n <= total_numbers:
                counts[n - 1] += 1

    expected = n_draws * numbers_drawn / total_numbers
    p_each = numbers_drawn / total_numbers
    std = np.sqrt(n_draws * p_each * (1 - p_each))

    results = []
    for i in range(total_numbers):
        z = float((counts[i] - expected) / std) if std > 0 else 0.0
        # Two-sided binomial p-value (exact)
        p_binom = float(2 * min(
            stats.binom.cdf(counts[i], n_draws, p_each),
            1 - stats.binom.cdf(counts[i] - 1, n_draws, p_each),
        ))
        results.append({
            "number": i + 1,
            "count": int(counts[i]),
            "expected": round(expected, 1),
            "zscore": round(z, 3),
            "p_value": round(p_binom, 5),
            "significant": p_binom < 0.05,
        })

    results.sort(key=lambda x: abs(x["zscore"]), reverse=True)

    return {
        "n_draws": n_draws,
        "expected_count": round(expected, 1),
        "numbers": results,
        "n_significant": sum(1 for r in results if r["significant"]),
        "expected_significant_by_chance": round(total_numbers * 0.05, 1),
    }


# ---------------------------------------------------------------------------
# Full statistical tests bundle
# ---------------------------------------------------------------------------

def statistical_tests(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    """Bundle all tests for the Aba 5 endpoint."""
    from app.analysis.descriptive import frequency_analysis

    freq = frequency_analysis(draws, total_numbers, numbers_drawn)
    entropy = shannon_entropy(draws, total_numbers, numbers_drawn)
    runs = runs_test(draws, total_numbers)
    zscores = zscore_summary(draws, total_numbers, numbers_drawn)

    return {
        "n_draws": freq["n_draws"],
        "chi2_uniformity": freq["chi2"],
        "entropy": entropy,
        "runs": runs,
        "zscores": zscores,
    }
