import numpy as np
from scipy.stats import kstest, geom
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import acf as sm_acf
from statsmodels.tsa.stattools import pacf as sm_pacf


def _fit_arima(sums_arr: np.ndarray) -> dict:
    """Fit ARIMA candidates, select by AIC, return forecast + residuals ACF."""
    candidates = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 0, 1), (1, 0, 1)]
    model_aic: list[dict] = []
    best_aic = np.inf
    best_fitted = None
    best_order = (1, 0, 0)

    for order in candidates:
        try:
            fitted = ARIMA(sums_arr, order=order).fit()
            model_aic.append({"order": list(order), "aic": round(float(fitted.aic), 2), "bic": round(float(fitted.bic), 2)})
            if fitted.aic < best_aic:
                best_aic = fitted.aic
                best_fitted = fitted
                best_order = order
        except Exception:
            pass

    if best_fitted is None:
        return {"error": "Não foi possível ajustar ARIMA"}

    forecast = best_fitted.get_forecast(steps=30)
    fc_mean_raw = forecast.predicted_mean
    fc_mean = (fc_mean_raw.values if hasattr(fc_mean_raw, "values") else np.asarray(fc_mean_raw)).tolist()
    ci = forecast.conf_int(alpha=0.05)
    ci_arr = ci.values if hasattr(ci, "values") else np.asarray(ci)
    fc_lower = ci_arr[:, 0].tolist()
    fc_upper = ci_arr[:, 1].tolist()

    resid = best_fitted.resid
    resid_acf = sm_acf(resid, nlags=20, fft=True)[1:].tolist()
    resid_conf = float(1.96 / np.sqrt(len(sums_arr)))

    return {
        "best_order": list(best_order),
        "best_aic": round(float(best_aic), 2),
        "models_compared": model_aic,
        "forecast_mean": fc_mean,
        "forecast_lower": fc_lower,
        "forecast_upper": fc_upper,
        "resid_acf": resid_acf,
        "resid_conf": resid_conf,
    }


def timeseries_analysis(draws, total_numbers, numbers_drawn):
    if len(draws) < 100:
        return {"n_draws": len(draws), "error": "Mínimo de 100 sorteios necessário"}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n = len(draws_sorted)

    mat = np.zeros((n, total_numbers + 1), dtype=np.float32)
    sums = []
    contests = [int(d.contest_number) for d in draws_sorted]

    for t, draw in enumerate(draws_sorted):
        nums = draw.get_numbers()
        for num in nums:
            mat[t, num] = 1.0
        sums.append(float(sum(nums)))

    sums_arr = np.array(sums, dtype=float)
    p_base = numbers_drawn / total_numbers
    nlags = 40
    numbers = list(range(1, total_numbers + 1))

    # ── 1. ACF / PACF ──────────────────────────────────────────────────────────
    acf_vals = sm_acf(sums_arr, nlags=nlags, fft=True)
    pacf_vals = sm_pacf(sums_arr, nlags=nlags, method="ywm")
    confidence = float(1.96 / np.sqrt(n))

    # ── 2. Ljung-Box ───────────────────────────────────────────────────────────
    lb_df = acorr_ljungbox(sums_arr, lags=list(range(1, 21)), return_df=True)
    lb_stats = lb_df["lb_stat"].tolist()
    lb_pvals = lb_df["lb_pvalue"].tolist()

    # ── 3. Markov lag-1 transition per number ─────────────────────────────────
    p_given_appeared = []
    p_given_not_appeared = []
    for num in numbers:
        seq = mat[:, num]
        appeared = seq[:-1].astype(bool)
        nxt = seq[1:].astype(bool)
        p_aa = float(nxt[appeared].mean()) if appeared.any() else p_base
        p_na = float(nxt[~appeared].mean()) if (~appeared).any() else p_base
        p_given_appeared.append(p_aa)
        p_given_not_appeared.append(p_na)

    # ── 4. Gap analysis ────────────────────────────────────────────────────────
    all_gaps: list[int] = []
    for num in numbers:
        positions = np.where(mat[:, num] == 1)[0]
        if len(positions) > 1:
            all_gaps.extend(int(g) for g in np.diff(positions))

    hist_max = 60
    obs_counts, _ = np.histogram(all_gaps, bins=range(1, hist_max + 2))
    expected_counts = np.array(
        [p_base * (1 - p_base) ** (k - 1) * len(all_gaps) for k in range(1, hist_max + 1)]
    )
    ks_stat, ks_pval = kstest(all_gaps, geom(p_base).cdf)

    # ── 5. Lag-1 autocorrelation per number ───────────────────────────────────
    autocorr = []
    for num in numbers:
        seq = mat[:, num].astype(float)
        if seq.std() < 1e-10:
            autocorr.append(0.0)
        else:
            r = float(np.corrcoef(seq[:-1], seq[1:])[0, 1])
            autocorr.append(r if not np.isnan(r) else 0.0)

    # ── 6. Rolling mean of sums ────────────────────────────────────────────────
    window = 50
    rolling_mean = [
        float(np.mean(sums_arr[max(0, i - window + 1) : i + 1]))
        for i in range(n)
    ]

    # ── 7. ARIMA on draw sums ─────────────────────────────────────────────────
    arima_result = _fit_arima(sums_arr)

    return {
        "n_draws": n,
        "arima": arima_result,
        "acf": {
            "lags": list(range(nlags + 1)),
            "values": [float(v) for v in acf_vals],
            "confidence": confidence,
        },
        "pacf": {
            "lags": list(range(nlags + 1)),
            "values": [float(v) for v in pacf_vals],
            "confidence": confidence,
        },
        "ljung_box": {
            "lags": list(range(1, 21)),
            "statistics": [float(v) for v in lb_stats],
            "p_values": [float(v) for v in lb_pvals],
        },
        "markov": {
            "numbers": numbers,
            "p_given_appeared": p_given_appeared,
            "p_given_not_appeared": p_given_not_appeared,
            "base_rate": float(p_base),
        },
        "gaps": {
            "bin_centers": list(range(1, hist_max + 1)),
            "observed": [int(v) for v in obs_counts],
            "expected": [float(v) for v in expected_counts],
            "ks_stat": float(ks_stat),
            "ks_pval": float(ks_pval),
            "mean_gap": float(np.mean(all_gaps)) if all_gaps else 0.0,
            "expected_mean_gap": float(1 / p_base),
        },
        "autocorr_per_number": {
            "numbers": numbers,
            "autocorr": autocorr,
        },
        "sum_trend": {
            "contests": contests,
            "sums": sums,
            "rolling_mean": rolling_mean,
            "theoretical_mean": float(numbers_drawn * (total_numbers + 1) / 2),
            "overall_mean": float(sums_arr.mean()),
        },
    }
