import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from app.analysis.ml import _build_draw_matrix

try:
    from mlxtend.frequent_patterns import apriori, association_rules
    HAS_MLXTEND = True
except ImportError:
    HAS_MLXTEND = False


def rules_analysis(draws, total_numbers, numbers_drawn):
    if len(draws) < 100:
        return {"n_draws": len(draws), "error": "Mínimo de 100 sorteios necessário"}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n = len(draws_sorted)

    mat = _build_draw_matrix(draws_sorted, total_numbers)
    numbers = list(range(1, total_numbers + 1))

    # ── 1. DBSCAN ─────────────────────────────────────────────────────────────
    # Matrix of number appearances: rows = numbers, cols = draws
    num_mat = mat.T.astype(float)  # (total_numbers, n_draws) — mat is 0-indexed

    pca2 = PCA(n_components=2)
    coords_2d = pca2.fit_transform(num_mat)  # (60, 2)
    coords_scaled = StandardScaler().fit_transform(coords_2d)

    # Try eps values, pick one with ~10-30% noise
    best_labels = None
    best_eps = 0.8
    for eps in [0.5, 0.8, 1.0, 1.2, 1.5]:
        lbls = DBSCAN(eps=eps, min_samples=3).fit_predict(coords_scaled)
        noise_frac = float(np.sum(lbls == -1)) / total_numbers
        if 0.05 <= noise_frac <= 0.40:
            best_labels = lbls
            best_eps = eps
            break
    if best_labels is None:
        best_labels = DBSCAN(eps=0.8, min_samples=2).fit_predict(coords_scaled)

    n_clusters = int(len(set(best_labels)) - (1 if -1 in best_labels else 0))
    n_noise = int(np.sum(best_labels == -1))
    noise_fraction = n_noise / total_numbers

    non_noise_mask = best_labels != -1
    sil_score = 0.0
    if n_clusters > 1 and non_noise_mask.sum() > n_clusters:
        try:
            sil_score = float(silhouette_score(coords_scaled[non_noise_mask], best_labels[non_noise_mask]))
        except Exception:
            sil_score = 0.0

    # Cluster profiles
    cluster_profiles: dict[str, dict] = {}
    for lbl in sorted(set(best_labels)):
        mask = best_labels == lbl
        cluster_nums = [numbers[i] for i in np.where(mask)[0]]
        label_key = "ruído" if lbl == -1 else str(lbl)
        cluster_profiles[label_key] = {
            "numbers": cluster_nums,
            "count": len(cluster_nums),
            "mean_freq": float(mat[:, np.where(mask)[0]].mean()),
        }

    dbscan_result = {
        "numbers": numbers,
        "x": coords_2d[:, 0].tolist(),
        "y": coords_2d[:, 1].tolist(),
        "labels": best_labels.tolist(),
        "n_clusters": n_clusters,
        "n_noise": n_noise,
        "noise_fraction": noise_fraction,
        "silhouette": sil_score,
        "eps_used": best_eps,
        "cluster_profiles": cluster_profiles,
    }

    # ── 2. Apriori / Regras de Associação ────────────────────────────────────
    apriori_result: dict = {"available": HAS_MLXTEND}

    if HAS_MLXTEND:
        # Transaction matrix: rows = draws, cols = numbers
        col_names = [f"n{i}" for i in range(1, total_numbers + 1)]
        df_tx = pd.DataFrame(mat.astype(bool), columns=col_names)

        # min_support chosen so we get manageable itemsets
        # P(any pair) ≈ 0.85%; use 0.6% to capture near-chance pairs
        min_sup = max(0.005, 10 / n)

        try:
            freq_items = apriori(df_tx, min_support=min_sup, use_colnames=True, max_len=3)
            rules_df = association_rules(freq_items, num_itemsets=len(freq_items), metric="lift", min_threshold=1.0)

            def itemset_to_nums(fs):
                return sorted(int(x[1:]) for x in fs)

            top_rules = (
                rules_df.sort_values("lift", ascending=False)
                .head(50)
                .apply(
                    lambda r: {
                        "antecedents": itemset_to_nums(r["antecedents"]),
                        "consequents": itemset_to_nums(r["consequents"]),
                        "support": round(float(r["support"]), 5),
                        "confidence": round(float(r["confidence"]), 4),
                        "lift": round(float(r["lift"]), 4),
                    },
                    axis=1,
                )
                .tolist()
            )

            # Frequent 2-itemsets support distribution
            pairs = freq_items[freq_items["itemsets"].apply(len) == 2]
            pair_supports = pairs["support"].tolist()

            # Expected support for a pair under independence: p^2 where p = numbers_drawn/total_numbers
            p = numbers_drawn / total_numbers
            expected_pair_support = p * p

            apriori_result.update({
                "n_freq_items": len(freq_items),
                "n_rules": len(rules_df),
                "n_top_rules": len(top_rules),
                "rules": top_rules,
                "pair_support_hist": {
                    "values": pair_supports[:200],  # cap to avoid huge payload
                    "expected": float(expected_pair_support),
                    "mean": float(np.mean(pair_supports)) if pair_supports else 0.0,
                },
                "min_support_used": float(min_sup),
                "expected_pair_support": float(expected_pair_support),
            })
        except Exception as exc:
            apriori_result["error"] = str(exc)

    return {
        "n_draws": n,
        "dbscan": dbscan_result,
        "apriori": apriori_result,
    }
