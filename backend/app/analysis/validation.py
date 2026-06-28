from __future__ import annotations

from typing import Any

import numpy as np

from app.analysis.ml import _build_draw_matrix, _build_feature_matrix


# ---------------------------------------------------------------------------
# Walk-forward validation
# ---------------------------------------------------------------------------

def validation_analysis(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    """
    Time-based train/test evaluation of lottery prediction models.

    Educational goal: demonstrate that AUC ≈ 0.50 for all models,
    confirming that lottery draws are serially independent.
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import roc_auc_score, brier_score_loss, roc_curve, log_loss
    from sklearn.calibration import calibration_curve

    if len(draws) < 200:
        return {"n_draws": len(draws), "error": "Insufficient draws (need ≥ 200)"}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n_draws = len(draws_sorted)
    p_null  = numbers_drawn / total_numbers

    mat = _build_draw_matrix(draws_sorted, total_numbers)
    X, y, t_arr = _build_feature_matrix(mat, min_history=50)

    # ── 80 / 20 time split ────────────────────────────────────────────────────
    split_t = int(n_draws * 0.8)
    train_m = t_arr < split_t
    test_m  = t_arr >= split_t

    X_tr, y_tr = X[train_m], y[train_m]
    X_te, y_te = X[test_m],  y[test_m]
    t_te = t_arr[test_m]

    # ── Train models ──────────────────────────────────────────────────────────
    lr = LogisticRegression(max_iter=500, C=1.0, random_state=42, n_jobs=-1)
    lr.fit(X_tr, y_tr)
    y_lr = lr.predict_proba(X_te)[:, 1]

    rf = RandomForestClassifier(n_estimators=30, max_depth=4, n_jobs=-1, random_state=42)
    rf.fit(X_tr, y_tr)
    y_rf = rf.predict_proba(X_te)[:, 1]

    y_base = np.full(len(y_te), p_null, dtype=np.float32)

    # ── Global metrics ────────────────────────────────────────────────────────
    auc_lr = float(roc_auc_score(y_te, y_lr))
    auc_rf = float(roc_auc_score(y_te, y_rf))
    brier_base = float(brier_score_loss(y_te, y_base))
    brier_lr   = float(brier_score_loss(y_te, y_lr))
    brier_rf   = float(brier_score_loss(y_te, y_rf))
    ll_base = float(log_loss(y_te, y_base, labels=[0, 1]))
    ll_lr   = float(log_loss(y_te, y_lr,   labels=[0, 1]))
    ll_rf   = float(log_loss(y_te, y_rf,   labels=[0, 1]))

    # ── ROC curves (subsample to keep payload small: 200 points) ─────────────
    def _roc_compact(y_true, y_pred, n_pts=200):
        fpr, tpr, _ = roc_curve(y_true, y_pred)
        idx = np.linspace(0, len(fpr) - 1, min(n_pts, len(fpr)), dtype=int)
        return fpr[idx].round(4).tolist(), tpr[idx].round(4).tolist()

    fpr_lr, tpr_lr = _roc_compact(y_te, y_lr)
    fpr_rf, tpr_rf = _roc_compact(y_te, y_rf)

    # ── Calibration curves ────────────────────────────────────────────────────
    def _calib(y_true, y_pred):
        try:
            pt, pp = calibration_curve(y_true, y_pred, n_bins=10, strategy="quantile")
            return pp.round(4).tolist(), pt.round(4).tolist()
        except Exception:
            return [], []

    pp_lr, pt_lr = _calib(y_te, y_lr)
    pp_rf, pt_rf = _calib(y_te, y_rf)

    # ── Rolling AUC (window = 50 consecutive test draws, step = 10) ───────────
    test_draws = sorted(set(t_te.tolist()))
    W, STEP = 50, 10
    rolling: dict[str, list] = {"contests": [], "lr": [], "rf": []}

    for i in range(0, len(test_draws) - W, STEP):
        wd = test_draws[i:i + W]
        wm = np.isin(t_te, wd)
        if wm.sum() < W * 2:
            continue
        try:
            auc_w_lr = float(roc_auc_score(y_te[wm], y_lr[wm]))
            auc_w_rf = float(roc_auc_score(y_te[wm], y_rf[wm]))
        except ValueError:
            continue
        rolling["contests"].append(draws_sorted[wd[0]].contest_number)
        rolling["lr"].append(round(auc_w_lr, 3))
        rolling["rf"].append(round(auc_w_rf, 3))

    # ── AUC per number ────────────────────────────────────────────────────────
    n_td = len(test_draws)
    auc_lr_num, auc_rf_num = [], []

    if n_td >= 30:
        draw_idx_map = {d: i for i, d in enumerate(test_draws)}
        y_mat   = np.zeros((n_td, total_numbers), dtype=np.float32)
        plr_mat = np.zeros_like(y_mat)
        prf_mat = np.zeros_like(y_mat)

        for si in range(len(y_te)):
            di = draw_idx_map.get(int(t_te[si]), -1)
            ni = si % total_numbers
            if di >= 0:
                y_mat[di, ni]   = float(y_te[si])
                plr_mat[di, ni] = float(y_lr[si])
                prf_mat[di, ni] = float(y_rf[si])

        for ni in range(total_numbers):
            try:
                auc_lr_num.append(round(float(roc_auc_score(y_mat[:, ni], plr_mat[:, ni])), 3))
                auc_rf_num.append(round(float(roc_auc_score(y_mat[:, ni], prf_mat[:, ni])), 3))
            except ValueError:
                auc_lr_num.append(0.5)
                auc_rf_num.append(0.5)

    # ── AUC histogram bins ────────────────────────────────────────────────────
    def _hist_bins(aucs, n_bins=20):
        if not aucs:
            return [], []
        arr = np.array(aucs)
        counts, edges = np.histogram(arr, bins=n_bins, range=(0.3, 0.7))
        centres = ((edges[:-1] + edges[1:]) / 2).round(3).tolist()
        return centres, counts.tolist()

    hist_x, hist_lr = _hist_bins(auc_lr_num)
    _,       hist_rf = _hist_bins(auc_rf_num)

    # ── Periods ───────────────────────────────────────────────────────────────
    train_first = draws_sorted[0].draw_date.isoformat()
    train_last  = draws_sorted[split_t - 1].draw_date.isoformat()
    test_first  = draws_sorted[split_t].draw_date.isoformat()
    test_last   = draws_sorted[-1].draw_date.isoformat()

    max_auc = max(auc_lr, auc_rf)
    if max_auc < 0.510:
        verdict = "Nenhum modelo supera o baseline (AUC ≈ 0,50). A Mega-Sena é serialmente independente — o histórico não prediz o futuro."
    elif max_auc < 0.530:
        verdict = "Melhora marginal sobre o baseline — dentro da variação estatística esperada. Sem evidência de previsibilidade real."
    else:
        verdict = "AUC acima do esperado — investigar possível overfitting ou vazamento de dados."

    return {
        "n_draws":      n_draws,
        "n_train":      split_t,
        "n_test":       n_draws - split_t,
        "train_period": {"first": train_first, "last": train_last},
        "test_period":  {"first": test_first,  "last": test_last},
        "model_results": {
            "Baseline": {
                "auc":      0.500,
                "brier":    round(brier_base, 4),
                "log_loss": round(ll_base, 4),
                "description": f"Sempre prediz p = {p_null:.3f}",
            },
            "Regressão Logística": {
                "auc":      round(auc_lr, 3),
                "brier":    round(brier_lr, 4),
                "log_loss": round(ll_lr, 4),
                "description": "Modelo linear, regularização L2",
            },
            "Random Forest": {
                "auc":      round(auc_rf, 3),
                "brier":    round(brier_rf, 4),
                "log_loss": round(ll_rf, 4),
                "description": "30 árvores, profundidade máx. 4",
            },
        },
        "roc_curves": {
            "lr": {"fpr": fpr_lr, "tpr": tpr_lr, "auc": round(auc_lr, 3)},
            "rf": {"fpr": fpr_rf, "tpr": tpr_rf, "auc": round(auc_rf, 3)},
        },
        "calibration": {
            "lr": {"prob_pred": pp_lr, "prob_true": pt_lr},
            "rf": {"prob_pred": pp_rf, "prob_true": pt_rf},
        },
        "rolling_auc":   rolling,
        "auc_per_number": {
            "numbers": list(range(1, total_numbers + 1)),
            "lr":      auc_lr_num,
            "rf":      auc_rf_num,
            "hist_x":  hist_x,
            "hist_lr": hist_lr,
            "hist_rf": hist_rf,
        },
        "verdict": verdict,
    }
