"""
Clasificacion: predecir si un pedido recibira una RESEÑA MALA (score <= 2).

El target esta DESBALANCEADO, por eso NO se reporta accuracy sola: se usan
precision/recall/F1 de la clase positiva y ROC-AUC. Se comparan TRES algoritmos
vistos en clase (Regresion Logistica, Arbol de Decision, K-NN) con class_weight
balanceado donde aplica. El ganador se elige por F1 de la clase "mala".

Salidas:  pipeline/artifacts/review_model.joblib
          pipeline/artifacts/metrics_classification.json
"""
import json
from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (classification_report, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

import dataset
from preprocessing import RANDOM_STATE, make_preprocessor

ART = Path(__file__).resolve().parent / "artifacts"
ART.mkdir(exist_ok=True)
BAD_THRESHOLD = 2


def main():
    df = dataset.load_frame()
    X, y, num, cat = dataset.classification_xy(df, bad_threshold=BAD_THRESHOLD)
    pos_rate = float(y.mean())
    print(f"Filas para clasificacion: {len(X):,}  | reseñas malas: {pos_rate:.1%}")

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )
    pre = make_preprocessor(num, cat)

    candidates = {
        "LogisticRegression": LogisticRegression(
            class_weight="balanced", max_iter=1000, random_state=RANDOM_STATE),
        "DecisionTree": DecisionTreeClassifier(
            max_depth=6, class_weight="balanced", random_state=RANDOM_STATE),
        "KNN": KNeighborsClassifier(n_neighbors=25),
    }

    results, best_name, best_f1, best_pipe = {}, None, -1.0, None
    for name, est in candidates.items():
        pipe = Pipeline([("pre", pre), ("model", est)])
        pipe.fit(X_tr, y_tr)
        pred = pipe.predict(X_te)
        proba = pipe.predict_proba(X_te)[:, 1]
        m = {
            "precision": float(precision_score(y_te, pred, zero_division=0)),
            "recall": float(recall_score(y_te, pred, zero_division=0)),
            "f1": float(f1_score(y_te, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_te, proba)),
            "confusion_matrix": confusion_matrix(y_te, pred).tolist(),
        }
        results[name] = m
        print(f"  {name:20s} F1={m['f1']:.3f}  recall={m['recall']:.3f}  "
              f"AUC={m['roc_auc']:.3f}")
        if m["f1"] > best_f1:
            best_f1, best_name, best_pipe = m["f1"], name, pipe

    print(f"\nGanador (por F1): {best_name}")
    print(classification_report(y_te, best_pipe.predict(X_te),
                                target_names=["buena", "mala"]))

    joblib.dump(best_pipe, ART / "review_model.joblib")
    json.dump({
        "task": "classification", "target": f"review_score <= {BAD_THRESHOLD}",
        "positive_class": "reseña mala", "positive_rate": pos_rate,
        "best_model": best_name, "models": results,
        "n_rows": int(len(X)), "features_num": num, "features_cat": cat,
    }, open(ART / "metrics_classification.json", "w"), indent=2, ensure_ascii=False)
    print("✓ Guardado review_model.joblib + metrics_classification.json")


if __name__ == "__main__":
    main()
