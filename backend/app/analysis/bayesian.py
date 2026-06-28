from __future__ import annotations

from typing import Any

import numpy as np
from scipy.special import betaln
from scipy.stats import beta as beta_dist


# ---------------------------------------------------------------------------
# Jeffreys' scale helpers
# ---------------------------------------------------------------------------

def _bf_category(log10_bf: float) -> str:
    if log10_bf > 2.0:   return "Decisivo para H₁"
    if log10_bf > 1.0:   return "Muito forte para H₁"
    if log10_bf > 0.5:   return "Forte para H₁"
    if log10_bf > 0.0:   return "Fraco para H₁"
    if log10_bf > -0.5:  return "Fraco para H₀"
    if log10_bf > -1.0:  return "Forte para H₀"
    return "Muito forte para H₀"


def _bf_color(log10_bf: float) -> str:
    if log10_bf > 1.0:   return "#ef4444"   # red
    if log10_bf > 0.5:   return "#f97316"   # orange
    if log10_bf > 0.0:   return "#facc15"   # yellow
    if log10_bf > -0.5:  return "#6b7280"   # gray
    if log10_bf > -1.0:  return "#38bdf8"   # sky
    return "#6366f1"                         # indigo


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------

def bayesian_analysis(
    draws: list,
    total_numbers: int,
    numbers_drawn: int,
    prior_strength: float = 1.0,
) -> dict[str, Any]:
    """
    Beta-Binomial Bayesian analysis.

    Independent prior: Beta(prior_strength, prior_strength) per number.
    Hierarchical prior: empirical Bayes — hyperparams estimated from all 60 numbers.

    Bayes factor BF₁₀:
      H₀: p = k/N  (uniform null)
      H₁: p ~ Beta(prior_strength, prior_strength)  (free)
      BF₁₀ = P(data | H₁) / P(data | H₀)
    """
    if not draws:
        return {"n_draws": 0, "p_null": 0.0, "prior_strength": prior_strength, "numbers": [],
                "hyperparams": {}, "shrinkage_summary": {}, "posterior_pdfs": []}

    n_draws = len(draws)
    counts = np.zeros(total_numbers, dtype=np.int32)
    for draw in draws:
        for n in draw.get_numbers():
            if 1 <= n <= total_numbers:
                counts[n - 1] += 1

    p_null = numbers_drawn / total_numbers
    alpha_0 = prior_strength
    beta_0 = prior_strength

    # ── Naive (independent) Beta posteriors ──────────────────────────────────
    naive_a = alpha_0 + counts.astype(float)
    naive_b = beta_0 + (n_draws - counts).astype(float)
    naive_mean = naive_a / (naive_a + naive_b)
    naive_lower = beta_dist.ppf(0.025, naive_a, naive_b)
    naive_upper = beta_dist.ppf(0.975, naive_a, naive_b)

    # ── Hierarchical: empirical Bayes via method of moments ──────────────────
    mle = counts / n_draws
    mu_hat = float(mle.mean())
    var_hat = float(mle.var())

    if var_hat > 0 and mu_hat * (1 - mu_hat) > var_hat:
        kappa = mu_hat * (1 - mu_hat) / var_hat - 1
        kappa = max(float(kappa), 0.5)
    else:
        kappa = float(n_draws)  # high concentration → strong shrinkage

    hier_a0 = mu_hat * kappa
    hier_b0 = (1 - mu_hat) * kappa
    hier_a = hier_a0 + counts.astype(float)
    hier_b = hier_b0 + (n_draws - counts).astype(float)
    hier_mean = hier_a / (hier_a + hier_b)
    hier_lower = beta_dist.ppf(0.025, hier_a, hier_b)
    hier_upper = beta_dist.ppf(0.975, hier_a, hier_b)

    # ── Shrinkage factor ──────────────────────────────────────────────────────
    # How much does the hierarchical estimate pull toward the population mean?
    diff_mle = np.abs(mle - mu_hat)
    diff_hier = np.abs(hier_mean - mu_hat)
    shrinkage = np.where(
        diff_mle > 1e-10,
        1.0 - diff_hier / diff_mle,
        0.0,
    )
    shrinkage = np.clip(shrinkage, 0, 1)

    # ── Bayes factors (log-scale for numerical stability) ────────────────────
    # log BF₁₀ = log P(data|H₁) - log P(data|H₀)
    # log P(H₁) = betaln(k+α₀, n-k+β₀) - betaln(α₀, β₀)
    # log P(H₀) = k·log(p₀) + (n-k)·log(1-p₀)
    log_p_h0 = counts * np.log(p_null) + (n_draws - counts) * np.log(1 - p_null)
    log_p_h1 = (
        betaln(counts + alpha_0, n_draws - counts + beta_0)
        - betaln(alpha_0, beta_0)
    )
    log10_bf = (log_p_h1 - log_p_h0) / np.log(10)

    # ── Per-number results ────────────────────────────────────────────────────
    numbers_out = []
    for i in range(total_numbers):
        lbf = float(log10_bf[i])
        numbers_out.append({
            "number":           i + 1,
            "count":            int(counts[i]),
            "mle":              round(float(mle[i]), 6),
            "naive_mean":       round(float(naive_mean[i]), 6),
            "naive_lower":      round(float(naive_lower[i]), 6),
            "naive_upper":      round(float(naive_upper[i]), 6),
            "hier_mean":        round(float(hier_mean[i]), 6),
            "hier_lower":       round(float(hier_lower[i]), 6),
            "hier_upper":       round(float(hier_upper[i]), 6),
            "shrinkage":        round(float(shrinkage[i]), 4),
            "log10_bf":         round(lbf, 4),
            "bf_category":      _bf_category(lbf),
            "bf_color":         _bf_color(lbf),
        })

    numbers_out.sort(key=lambda x: abs(x["log10_bf"]), reverse=True)

    # ── Posterior PDFs for top-10 most divergent numbers ─────────────────────
    top_idxs = sorted(range(total_numbers), key=lambda i: abs(float(log10_bf[i])), reverse=True)[:10]
    posterior_pdfs = []
    for i in top_idxs:
        a_n, b_n = float(naive_a[i]), float(naive_b[i])
        a_h, b_h = float(hier_a[i]), float(hier_b[i])
        mn = a_n / (a_n + b_n)
        std_n = float(np.sqrt(a_n * b_n / ((a_n + b_n) ** 2 * (a_n + b_n + 1))))
        lo = max(1e-5, mn - 5 * std_n)
        hi = min(1 - 1e-5, mn + 5 * std_n)
        x_grid = np.linspace(lo, hi, 80)
        posterior_pdfs.append({
            "number": i + 1,
            "x":      x_grid.round(7).tolist(),
            "y_naive": beta_dist.pdf(x_grid, a_n, b_n).round(2).tolist(),
            "y_hier":  beta_dist.pdf(x_grid, a_h, b_h).round(2).tolist(),
        })

    return {
        "n_draws":        n_draws,
        "p_null":         round(p_null, 6),
        "prior_strength": prior_strength,
        "numbers":        numbers_out,
        "hyperparams": {
            "alpha": round(hier_a0, 4),
            "beta":  round(hier_b0, 4),
            "kappa": round(kappa, 4),
            "mu":    round(mu_hat, 6),
        },
        "shrinkage_summary": {
            "mean_pct": round(float(shrinkage.mean()) * 100, 2),
            "max_pct":  round(float(shrinkage.max()) * 100, 2),
        },
        "posterior_pdfs": posterior_pdfs,
    }
