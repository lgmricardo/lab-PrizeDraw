from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

import numpy as np
from scipy import stats


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _draws_to_matrix(draws_sorted: list, total_numbers: int) -> np.ndarray:
    """Binary matrix: rows = draws (oldest→newest), cols = numbers (0-based index for number n = col n-1)."""
    n = len(draws_sorted)
    mat = np.zeros((n, total_numbers), dtype=np.int32)
    for i, draw in enumerate(draws_sorted):
        for num in draw.get_numbers():
            if 1 <= num <= total_numbers:
                mat[i, num - 1] = 1
    return mat


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------

def overview_analysis(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    if not draws:
        return {"n_draws": 0, "date_range": None, "recent_draws": [], "summary": {}}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    sums = np.array([sum(d.get_numbers()) for d in draws_sorted])
    theoretical_mean = numbers_drawn * (total_numbers + 1) / 2

    recent = draws_sorted[-10:][::-1]

    return {
        "n_draws": len(draws_sorted),
        "date_range": {
            "first": draws_sorted[0].draw_date.isoformat(),
            "last": draws_sorted[-1].draw_date.isoformat(),
            "first_contest": draws_sorted[0].contest_number,
            "last_contest": draws_sorted[-1].contest_number,
        },
        "recent_draws": [
            {
                "contest_number": d.contest_number,
                "draw_date": d.draw_date.isoformat(),
                "numbers": d.get_numbers(),
            }
            for d in recent
        ],
        "summary": {
            "mean_sum": round(float(sums.mean()), 1),
            "std_sum": round(float(sums.std()), 1),
            "min_sum": int(sums.min()),
            "max_sum": int(sums.max()),
            "theoretical_mean": round(theoretical_mean, 1),
        },
    }


# ---------------------------------------------------------------------------
# Frequency
# ---------------------------------------------------------------------------

def frequency_analysis(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    if not draws:
        return {
            "n_draws": 0,
            "expected_count": 0,
            "expected_frequency": 0,
            "numbers": [],
            "chi2": None,
            "heatmap": {"years": [], "matrix": []},
        }

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n_draws = len(draws_sorted)
    mat = _draws_to_matrix(draws_sorted, total_numbers)

    counts = mat.sum(axis=0)  # shape (total_numbers,)
    expected_count = n_draws * numbers_drawn / total_numbers
    expected_freq = numbers_drawn / total_numbers

    # Z-score per number: binomial approximation
    std_bin = np.sqrt(n_draws * expected_freq * (1 - expected_freq))
    zscores = (counts - expected_count) / std_bin if std_bin > 0 else np.zeros(total_numbers)

    # Chi-squared test of uniformity
    chi2_stat, p_value = stats.chisquare(counts, f_exp=np.full(total_numbers, expected_count))

    # Delay: draws since last appearance (0 = appeared in most recent draw)
    delay = np.full(total_numbers, n_draws, dtype=int)
    for col in range(total_numbers):
        last_seen = np.where(mat[:, col] == 1)[0]
        if len(last_seen):
            delay[col] = n_draws - 1 - int(last_seen[-1])

    # Trend: count in last 50 / last 100 draws
    w50 = min(50, n_draws)
    w100 = min(100, n_draws)
    last_50 = mat[-w50:].sum(axis=0)
    last_100 = mat[-w100:].sum(axis=0)

    # Heatmap by year: matrix[year_idx][num_idx]
    years_counts: dict[int, np.ndarray] = defaultdict(lambda: np.zeros(total_numbers, dtype=int))
    for i, draw in enumerate(draws_sorted):
        years_counts[draw.draw_date.year] += mat[i]
    sorted_years = sorted(years_counts.keys())
    heatmap_matrix = [years_counts[y].tolist() for y in sorted_years]

    numbers_out = []
    for i in range(total_numbers):
        numbers_out.append({
            "number": i + 1,
            "count": int(counts[i]),
            "frequency": round(float(counts[i]) / n_draws, 4),
            "zscore": round(float(zscores[i]), 3),
            "delay": int(delay[i]),
            "last_50_count": int(last_50[i]),
            "last_100_count": int(last_100[i]),
        })

    return {
        "n_draws": n_draws,
        "expected_count": round(expected_count, 2),
        "expected_frequency": round(expected_freq, 4),
        "numbers": numbers_out,
        "chi2": {
            "statistic": round(float(chi2_stat), 3),
            "p_value": round(float(p_value), 6),
            "dof": total_numbers - 1,
        },
        "heatmap": {
            "years": sorted_years,
            "matrix": heatmap_matrix,  # shape: [n_years][total_numbers]
        },
    }


# ---------------------------------------------------------------------------
# Distribution
# ---------------------------------------------------------------------------

def distribution_analysis(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    if not draws:
        return {
            "n_draws": 0,
            "sums": [],
            "sums_by_year": {},
            "parity": {},
            "decades": {},
            "summary": {},
        }

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n_draws = len(draws_sorted)

    sums: list[int] = []
    even_counts: list[int] = []
    number_counter: Counter = Counter()
    sums_by_year: dict[int, list[int]] = defaultdict(list)

    for draw in draws_sorted:
        nums = draw.get_numbers()
        s = sum(nums)
        sums.append(s)
        even_counts.append(sum(1 for n in nums if n % 2 == 0))
        for n in nums:
            number_counter[n] += 1
        sums_by_year[draw.draw_date.year].append(s)

    sums_arr = np.array(sums)
    even_arr = np.array(even_counts)

    # Decades grouping
    decade_size = 10
    decade_labels: list[str] = []
    decade_counts: list[int] = []
    for start in range(1, total_numbers + 1, decade_size):
        end = min(start + decade_size - 1, total_numbers)
        decade_labels.append(f"{start}–{end}")
        decade_counts.append(sum(number_counter.get(n, 0) for n in range(start, end + 1)))

    expected_per_decade = n_draws * numbers_drawn * decade_size / total_numbers

    # Normality test on sums (requires >= 8 obs)
    normality_p: float | None = None
    if n_draws >= 8:
        _, normality_p = stats.normaltest(sums_arr)

    # Theoretical mean sum: E[sum] = numbers_drawn * (total_numbers+1) / 2
    theoretical_mean = numbers_drawn * (total_numbers + 1) / 2

    # Parity distribution: how many draws had exactly k even numbers
    even_distribution = {str(k): int((even_arr == k).sum()) for k in range(numbers_drawn + 1)}

    return {
        "n_draws": n_draws,
        "sums": [int(s) for s in sums],
        "sums_by_year": {str(y): [int(s) for s in v] for y, v in sorted(sums_by_year.items())},
        "parity": {
            "even_counts_per_draw": [int(e) for e in even_counts],
            "mean_even": round(float(even_arr.mean()), 2),
            "distribution": even_distribution,
        },
        "decades": {
            "labels": decade_labels,
            "counts": decade_counts,
            "expected": round(expected_per_decade, 1),
        },
        "summary": {
            "mean": round(float(sums_arr.mean()), 2),
            "std": round(float(sums_arr.std()), 2),
            "min": int(sums_arr.min()),
            "max": int(sums_arr.max()),
            "median": round(float(np.median(sums_arr)), 1),
            "theoretical_mean": round(theoretical_mean, 2),
            "normality_p_value": round(float(normality_p), 5) if normality_p is not None else None,
        },
    }
