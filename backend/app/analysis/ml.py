from __future__ import annotations

from typing import Any

import numpy as np


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _build_draw_matrix(draws_sorted: list, total_numbers: int) -> np.ndarray:
    n = len(draws_sorted)
    mat = np.zeros((n, total_numbers), dtype=np.float32)
    for i, draw in enumerate(draws_sorted):
        for num in draw.get_numbers():
            if 1 <= num <= total_numbers:
                mat[i, num - 1] = 1.0
    return mat


def _build_feature_matrix(mat: np.ndarray, min_history: int = 50):
    """
    Build feature matrix for binary lottery prediction.

    For each draw index t in [min_history, n_draws), for each number n:
      Features (using only draws 0..t-1):
        f1  = relative freq in last 10 draws
        f2  = relative freq in last 20 draws
        f3  = relative freq in last 50 draws
        f4  = normalized delay (draws since last appearance / t)
        f5  = overall historical frequency
        f6  = appeared in immediately previous draw

      Target: did number n appear in draw t?

    Returns:
      X        (n_samples, 6)   float32
      y        (n_samples,)     float32
      t_arr    (n_samples,)     int32   — draw index for each sample
    """
    n_draws, n_numbers = mat.shape

    # Padded cumulative sum: cumsum_p[t] = sum of draws 0..t-1  (row 0 is all-zeros)
    cumsum_p = np.zeros((n_draws + 1, n_numbers), dtype=np.float32)
    cumsum_p[1:] = np.cumsum(mat, axis=0)

    # last_seen[t, n] = most recent draw index < t where n appeared (-1 if never)
    last_seen = np.full((n_draws, n_numbers), -1, dtype=np.int32)
    for t in range(1, n_draws):
        appeared = mat[t - 1] > 0
        last_seen[t] = np.where(appeared, t - 1, last_seen[t - 1])

    X_parts, y_parts, t_parts = [], [], []

    for t in range(min_history, n_draws):
        s = cumsum_p[t]                                   # sum draws 0..t-1  (n_numbers,)
        f1 = (s - cumsum_p[max(0, t - 10)]) / 10.0       # last-10 freq
        f2 = (s - cumsum_p[max(0, t - 20)]) / 20.0       # last-20 freq
        f3 = (s - cumsum_p[max(0, t - 50)]) / 50.0       # last-50 freq
        f5 = s / float(t)                                  # overall freq
        f6 = mat[t - 1]                                   # last draw
        ls = last_seen[t]
        f4 = np.where(ls >= 0, (t - ls) / float(t), 1.0).astype(np.float32)

        X_parts.append(np.column_stack([f1, f2, f3, f4, f5, f6]))
        y_parts.append(mat[t])
        t_parts.extend([t] * n_numbers)

    return (
        np.vstack(X_parts).astype(np.float32),
        np.concatenate(y_parts).astype(np.float32),
        np.array(t_parts, dtype=np.int32),
    )


# ---------------------------------------------------------------------------
# PCA
# ---------------------------------------------------------------------------

def pca_analysis(draws: list, total_numbers: int) -> dict[str, Any]:
    from sklearn.decomposition import PCA

    if len(draws) < 50:
        return {}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    mat = _build_draw_matrix(draws_sorted, total_numbers)          # (n, 60)
    years = [d.draw_date.year for d in draws_sorted]
    contests = [d.contest_number for d in draws_sorted]

    # PCA on draws (rows = sorteios)
    n_comp = min(10, mat.shape[1])
    pca = PCA(n_components=n_comp, random_state=42)
    pca.fit(mat)
    draw_coords = pca.transform(mat)

    # PCA on numbers (rows = números, cols = sorteios)
    pca2 = PCA(n_components=2, random_state=42)
    num_coords = pca2.fit_transform((mat.T - mat.T.mean(axis=1, keepdims=True)))

    return {
        "explained_variance_ratio": pca.explained_variance_ratio_.round(4).tolist(),
        "cumulative_variance": np.cumsum(pca.explained_variance_ratio_).round(4).tolist(),
        "draw_scatter_2d": {
            "x":        draw_coords[:, 0].round(3).tolist(),
            "y":        draw_coords[:, 1].round(3).tolist(),
            "years":    years,
            "contests": contests,
        },
        "number_scatter_2d": {
            "x":       num_coords[:, 0].round(3).tolist(),
            "y":       num_coords[:, 1].round(3).tolist(),
            "numbers": list(range(1, total_numbers + 1)),
        },
    }


# ---------------------------------------------------------------------------
# Number Clustering (K-Means on appearance vectors)
# ---------------------------------------------------------------------------

def clustering_analysis(draws: list, total_numbers: int, n_clusters: int = 5) -> dict[str, Any]:
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA
    from sklearn.metrics import silhouette_score

    if len(draws) < 50:
        return {}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    mat = _build_draw_matrix(draws_sorted, total_numbers)
    mat_T = mat.T                                                    # (n_numbers, n_draws)

    # Centre each number's vector (removes frequency difference, keeps pattern)
    mat_centred = mat_T - mat_T.mean(axis=1, keepdims=True)

    # Reduce dimension before clustering (removes noise)
    n_pc = min(20, mat_centred.shape[1] - 1)
    pca_pre = PCA(n_components=n_pc, random_state=42)
    mat_pca = pca_pre.fit_transform(mat_centred)

    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(mat_pca)

    sil = float(silhouette_score(mat_pca, labels)) if len(set(labels)) > 1 else 0.0

    # 2D coords for visualisation (project centred matrix)
    pca2d = PCA(n_components=2, random_state=42)
    coords = pca2d.fit_transform(mat_centred)

    # Per-cluster profile
    cluster_profiles: dict[str, Any] = {}
    overall_freqs = mat_T.mean(axis=1)                               # (n_numbers,)
    for k in range(n_clusters):
        mask = labels == k
        cluster_profiles[str(k)] = {
            "numbers":   [i + 1 for i in range(total_numbers) if mask[i]],
            "mean_freq": round(float(overall_freqs[mask].mean()), 4),
            "count":     int(mask.sum()),
        }

    return {
        "n_clusters":       n_clusters,
        "labels":           labels.tolist(),
        "silhouette_score": round(sil, 3),
        "numbers":          list(range(1, total_numbers + 1)),
        "x_2d":             coords[:, 0].round(3).tolist(),
        "y_2d":             coords[:, 1].round(3).tolist(),
        "cluster_profiles": cluster_profiles,
    }


# ---------------------------------------------------------------------------
# Predictive Model Comparison (LR vs RF vs Baseline)
# ---------------------------------------------------------------------------

def predictive_models_analysis(
    draws: list,
    total_numbers: int,
    numbers_drawn: int,
) -> dict[str, Any]:
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import roc_auc_score, brier_score_loss

    if len(draws) < 150:
        return {"error": "Insufficient draws (need ≥ 150)"}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n_draws = len(draws_sorted)
    mat = _build_draw_matrix(draws_sorted, total_numbers)

    X, y, t_arr = _build_feature_matrix(mat, min_history=50)

    # Time-based 80/20 split
    split_t = int(n_draws * 0.8)
    train_m = t_arr < split_t
    test_m  = t_arr >= split_t

    X_tr, y_tr = X[train_m], y[train_m]
    X_te, y_te = X[test_m],  y[test_m]

    p_null = numbers_drawn / total_numbers

    # ── Baseline ──────────────────────────────────────────────────────────────
    y_base = np.full(len(y_te), p_null, dtype=np.float32)
    base_brier = float(brier_score_loss(y_te, y_base))

    # ── Logistic Regression ───────────────────────────────────────────────────
    lr = LogisticRegression(max_iter=500, C=1.0, random_state=42, n_jobs=-1)
    lr.fit(X_tr, y_tr)
    y_lr = lr.predict_proba(X_te)[:, 1]
    lr_auc   = float(roc_auc_score(y_te, y_lr))
    lr_brier = float(brier_score_loss(y_te, y_lr))

    # ── Random Forest ─────────────────────────────────────────────────────────
    rf = RandomForestClassifier(n_estimators=30, max_depth=4, n_jobs=-1, random_state=42)
    rf.fit(X_tr, y_tr)
    y_rf = rf.predict_proba(X_te)[:, 1]
    rf_auc   = float(roc_auc_score(y_te, y_rf))
    rf_brier = float(brier_score_loss(y_te, y_rf))

    # ── Per-number AUC ────────────────────────────────────────────────────────
    t_te = t_arr[test_m]
    test_draw_list = sorted(set(t_te.tolist()))
    n_td = len(test_draw_list)

    auc_lr_per = []
    auc_rf_per = []
    if n_td >= 30:
        y_mat   = np.zeros((n_td, total_numbers), dtype=np.float32)
        plr_mat = np.zeros_like(y_mat)
        prf_mat = np.zeros_like(y_mat)

        draw_to_idx = {d: i for i, d in enumerate(test_draw_list)}
        sample_draw_idx = np.array([draw_to_idx[t] for t in t_te.tolist()], dtype=np.int32)
        num_idx_arr     = np.tile(np.arange(total_numbers, dtype=np.int32), n_td)

        for si in range(len(y_te)):
            di = sample_draw_idx[si]
            ni = num_idx_arr[si]
            y_mat[di, ni]   = y_te[si]
            plr_mat[di, ni] = float(y_lr[si])
            prf_mat[di, ni] = float(y_rf[si])

        for ni in range(total_numbers):
            try:
                auc_lr_per.append(round(float(roc_auc_score(y_mat[:, ni], plr_mat[:, ni])), 3))
                auc_rf_per.append(round(float(roc_auc_score(y_mat[:, ni], prf_mat[:, ni])), 3))
            except ValueError:
                auc_lr_per.append(0.5)
                auc_rf_per.append(0.5)

    feature_names = [
        "freq_últimos_10",
        "freq_últimos_20",
        "freq_últimos_50",
        "atraso_normalizado",
        "freq_histórica",
        "apareceu_no_último_sorteio",
    ]

    return {
        "n_train_samples": int(train_m.sum()),
        "n_test_samples":  int(test_m.sum()),
        "n_train_draws":   split_t - 50,
        "n_test_draws":    n_draws - split_t,
        "feature_names":   feature_names,
        "models": {
            "Baseline": {
                "auc":         0.500,
                "brier":       round(base_brier, 4),
                "description": f"Sempre prediz p = {p_null:.3f} (uniforme)",
            },
            "Regressão Logística": {
                "auc":         round(lr_auc, 3),
                "brier":       round(lr_brier, 4),
                "description": "Modelo linear, regularização L2",
            },
            "Random Forest": {
                "auc":         round(rf_auc, 3),
                "brier":       round(rf_brier, 4),
                "description": "30 árvores, profundidade máx. 4",
            },
        },
        "rf_feature_importance": {
            "names":  feature_names,
            "values": rf.feature_importances_.round(4).tolist(),
        },
        "auc_per_number": {
            "numbers": list(range(1, total_numbers + 1)),
            "lr":      auc_lr_per,
            "rf":      auc_rf_per,
        },
    }


# ---------------------------------------------------------------------------
# Bundle
# ---------------------------------------------------------------------------

def ml_analysis(draws: list, total_numbers: int, numbers_drawn: int) -> dict[str, Any]:
    if not draws:
        return {"n_draws": 0, "pca": {}, "clustering": {}, "models": {}}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)

    return {
        "n_draws":    len(draws_sorted),
        "pca":        pca_analysis(draws, total_numbers),
        "clustering": clustering_analysis(draws, total_numbers),
        "models":     predictive_models_analysis(draws, total_numbers, numbers_drawn),
    }
