import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve
from sklearn.naive_bayes import BernoulliNB
from sklearn.neural_network import MLPClassifier
from sklearn.svm import LinearSVC

from app.analysis.ml import _build_draw_matrix, _build_feature_matrix

try:
    from xgboost import XGBClassifier
    HAS_XGBOOST = True
except Exception:
    HAS_XGBOOST = False


PALETTE = {
    "Baseline":           "#6b7280",
    "Naive Bayes":        "#f97316",
    "SVM (Linear)":       "#a78bfa",
    "MLP (Rede Neural)":  "#34d399",
    "RNN (janela)":       "#38bdf8",
    "XGBoost":            "#facc15",
}

FEATURE_NAMES = ["freq_10", "freq_20", "freq_50", "atraso", "freq_geral", "últ_sorteio"]


def _make_roc(y_true, y_score, n_pts: int = 200):
    fpr, tpr, _ = roc_curve(y_true, y_score)
    idx = np.round(np.linspace(0, len(fpr) - 1, n_pts)).astype(int)
    return fpr[idx].tolist(), tpr[idx].tolist()


def _sliding_window_features(mat: np.ndarray, X_base: np.ndarray,
                              t_arr: np.ndarray, window: int = 5) -> np.ndarray:
    """Append last-K binary values of each number to base feature matrix."""
    n_samples = len(t_arr)
    total_numbers = mat.shape[1] - 1
    wf = np.zeros((n_samples, window), dtype=np.float32)
    for i in range(n_samples):
        t = int(t_arr[i])
        n = i % total_numbers  # 0-indexed column in mat
        for k, lag in enumerate(range(window, 0, -1)):
            t_lag = t - lag
            if t_lag >= 0:
                wf[i, k] = mat[t_lag, n]
    return np.hstack([X_base, wf])


def _fit_eval(model, X_tr, y_tr, X_te, y_te):
    model.fit(X_tr, y_tr)
    proba = model.predict_proba(X_te)[:, 1]
    auc = float(roc_auc_score(y_te, proba))
    brier = float(brier_score_loss(y_te, proba))
    fpr, tpr = _make_roc(y_te, proba)
    return auc, brier, fpr, tpr, proba


def advanced_models_analysis(draws, total_numbers, numbers_drawn):
    if len(draws) < 150:
        return {"n_draws": len(draws), "error": "Mínimo de 150 sorteios necessário"}

    draws_sorted = sorted(draws, key=lambda d: d.contest_number)
    n = len(draws_sorted)

    mat = _build_draw_matrix(draws_sorted, total_numbers)
    X, y, t_arr = _build_feature_matrix(mat, min_history=50)

    split = int(n * 0.8)
    tr = t_arr < split
    te = ~tr

    X_tr, y_tr = X[tr], y[tr]
    X_te, y_te = X[te], y[te]

    X_seq = _sliding_window_features(mat, X, t_arr, window=5)
    Xs_tr, Xs_te = X_seq[tr], X_seq[te]

    base_rate = numbers_drawn / total_numbers
    results = {}
    rocs = {}

    # ── Baseline ──────────────────────────────────────────────────────────────
    baseline_p = np.full(len(y_te), base_rate)
    results["Baseline"] = {
        "auc": 0.5,
        "brier": float(brier_score_loss(y_te, baseline_p)),
        "description": "Chute aleatório na taxa base (6/60 = 10%) — piso de comparação",
    }

    # ── Naive Bayes ───────────────────────────────────────────────────────────
    auc, brier, fpr, tpr, _ = _fit_eval(BernoulliNB(alpha=1.0), X_tr, y_tr, X_te, y_te)
    results["Naive Bayes"] = {"auc": auc, "brier": brier, "description": "Assume independência condicional entre features dado a classe — modelo probabilístico analítico, sem parâmetros a otimizar"}
    rocs["Naive Bayes"] = {"fpr": fpr, "tpr": tpr, "auc": auc}

    # ── SVM Linear calibrado ──────────────────────────────────────────────────
    svm = CalibratedClassifierCV(LinearSVC(C=0.1, max_iter=2000), cv=3)
    auc, brier, fpr, tpr, _ = _fit_eval(svm, X_tr, y_tr, X_te, y_te)
    results["SVM (Linear)"] = {"auc": auc, "brier": brier, "description": "Hiperplano de margem máxima no espaço de features — calibrado para retornar probabilidades via Platt scaling"}
    rocs["SVM (Linear)"] = {"fpr": fpr, "tpr": tpr, "auc": auc}

    # ── MLP (rede neural totalmente conectada) ────────────────────────────────
    mlp = MLPClassifier(
        hidden_layer_sizes=(64, 32), activation="relu", max_iter=200,
        early_stopping=True, validation_fraction=0.1,
        random_state=42, n_iter_no_change=10,
    )
    auc, brier, fpr, tpr, _ = _fit_eval(mlp, X_tr, y_tr, X_te, y_te)
    results["MLP (Rede Neural)"] = {"auc": auc, "brier": brier, "description": "Rede totalmente conectada: 6 entradas → 64 → 32 → 1 (sigmoid). Treinada com backpropagation e early stopping"}
    rocs["MLP (Rede Neural)"] = {"fpr": fpr, "tpr": tpr, "auc": auc}

    # ── RNN simulada (janela deslizante) ──────────────────────────────────────
    rnn = MLPClassifier(
        hidden_layer_sizes=(64, 32), activation="relu", max_iter=200,
        early_stopping=True, validation_fraction=0.1,
        random_state=42, n_iter_no_change=10,
    )
    auc, brier, fpr, tpr, _ = _fit_eval(rnn, Xs_tr, y_tr, Xs_te, y_te)
    results["RNN (janela)"] = {"auc": auc, "brier": brier, "description": "MLP com features de janela temporal (últimos 5 sorteios). Simula memória recorrente sem TensorFlow/PyTorch. Um LSTM real produziria resultados equivalentes"}
    rocs["RNN (janela)"] = {"fpr": fpr, "tpr": tpr, "auc": auc}

    # ── XGBoost ───────────────────────────────────────────────────────────────
    fi_xgboost = None
    if HAS_XGBOOST:
        xgb = XGBClassifier(
            n_estimators=60, max_depth=3, learning_rate=0.1,
            subsample=0.8, colsample_bytree=0.8,
            n_jobs=-1, random_state=42, verbosity=0,
        )
        auc, brier, fpr, tpr, _ = _fit_eval(xgb, X_tr, y_tr, X_te, y_te)
        results["XGBoost"] = {"auc": auc, "brier": brier, "description": "Gradient boosting de árvores de decisão — estado da arte para dados tabulares estruturados"}
        rocs["XGBoost"] = {"fpr": fpr, "tpr": tpr, "auc": auc}
        fi_xgboost = {"names": FEATURE_NAMES, "values": xgb.feature_importances_.tolist()}

    names = list(results.keys())
    return {
        "n_draws": n,
        "n_train_draws": split,
        "n_test_draws": n - split,
        "feature_names": FEATURE_NAMES,
        "xgboost_available": HAS_XGBOOST,
        "model_comparison": {
            "names": names,
            "auc": [results[k]["auc"] for k in names],
            "brier": [results[k]["brier"] for k in names],
            "descriptions": [results[k]["description"] for k in names],
        },
        "roc_curves": {k: {"fpr": v["fpr"], "tpr": v["tpr"], "auc": v["auc"]} for k, v in rocs.items()},
        "fi_xgboost": fi_xgboost,
        "palette": PALETTE,
    }
