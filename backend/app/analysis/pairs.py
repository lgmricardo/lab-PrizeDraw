from __future__ import annotations

from itertools import combinations
from typing import Any

import numpy as np
from scipy import stats


def pairs_analysis(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    """Co-occurrence analysis: how often each pair of numbers appears together."""
    if not draws:
        return {"n_draws": 0, "matrix": [], "top_pairs": [], "bottom_pairs": [], "hub_numbers": []}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n_draws = len(draws_sorted)

    # Build co-occurrence matrix (symmetric, 0-indexed)
    co_matrix = np.zeros((total_numbers, total_numbers), dtype=np.int32)
    for draw in draws_sorted:
        nums = [n - 1 for n in draw.get_numbers() if 1 <= n <= total_numbers]
        for a, b in combinations(nums, 2):
            co_matrix[a, b] += 1
            co_matrix[b, a] += 1

    # Expected co-occurrence under uniformity:
    # P(a and b both drawn) = C(N-2, k-2) / C(N, k) = k*(k-1) / (N*(N-1))
    expected_pair = n_draws * numbers_drawn * (numbers_drawn - 1) / (total_numbers * (total_numbers - 1))

    # Standard deviation under binomial approximation
    p_pair = numbers_drawn * (numbers_drawn - 1) / (total_numbers * (total_numbers - 1))
    std_pair = np.sqrt(n_draws * p_pair * (1 - p_pair)) if n_draws > 0 else 1.0

    # All unique pairs with stats
    pairs: list[dict] = []
    for a, b in combinations(range(total_numbers), 2):
        count = int(co_matrix[a, b])
        z = (count - expected_pair) / std_pair if std_pair > 0 else 0.0
        lift = count / expected_pair if expected_pair > 0 else 0.0
        pairs.append({
            "a": a + 1,
            "b": b + 1,
            "count": count,
            "expected": round(expected_pair, 2),
            "zscore": round(float(z), 3),
            "lift": round(float(lift), 3),
        })

    pairs.sort(key=lambda p: p["count"], reverse=True)

    # Hub numbers: degree centrality — how many "strong pairs" each number has (lift > 1.2)
    hub_scores = np.zeros(total_numbers)
    for p in pairs:
        if p["lift"] > 1.2:
            hub_scores[p["a"] - 1] += 1
            hub_scores[p["b"] - 1] += 1

    hub_numbers = [
        {"number": int(i) + 1, "strong_pair_count": int(hub_scores[i])}
        for i in np.argsort(hub_scores)[::-1][:20]
    ]

    return {
        "n_draws": n_draws,
        "expected_pair": round(expected_pair, 2),
        "matrix": co_matrix.tolist(),
        "top_pairs": pairs[:50],
        "bottom_pairs": pairs[-20:],
        "hub_numbers": hub_numbers,
    }
