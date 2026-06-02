"""
Regresion: predecir los DIAS DE ENTREGA de un pedido.

Compara dos modelos (lineal regularizado vs boosting de arboles), reporta con
validacion cruzada sobre TRAIN y evalua una vez en TEST. Sin fuga: el
preprocesamiento vive dentro del Pipeline y se ajusta solo con train.

Salidas:  pipeline/artifacts/delivery_model.joblib
          pipeline/artifacts/metrics_regression.json
"""
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

import dataset
from preprocessing import RANDOM_STATE, make_preprocessor

ART = Path(__file__).resolve().parent / "artifacts"
ART.mkdir(exist_ok=True)


def main():
    df = dataset.load_frame()
    X, y, num, cat = dataset.regression_xy(df)
    print(f"Filas para regresion: {len(X):,}")

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE
    )
    pre = make_preprocessor(num, cat)

    candidates = {
        "Ridge": Ridge(alpha=10.0, random_state=RANDOM_STATE),
        "HistGradientBoosting": HistGradientBoostingRegressor(random_state=RANDOM_STATE),
    }
    kf = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    results, best_name, best_rmse, best_pipe = {}, None, np.inf, None
    for name, est in candidates.items():
        pipe = Pipeline([("pre", pre), ("model", est)])
        cv_rmse = -cross_val_score(pipe, X_tr, y_tr, cv=kf,
                                   scoring="neg_root_mean_squared_error")
        results[name] = {"cv_rmse_mean": float(cv_rmse.mean()),
                         "cv_rmse_std": float(cv_rmse.std())}
        print(f"  {name:22s} CV RMSE = {cv_rmse.mean():.3f} ± {cv_rmse.std():.3f}")
        if cv_rmse.mean() < best_rmse:
            best_rmse, best_name, best_pipe = cv_rmse.mean(), name, pipe

    # Reentrenar el ganador en todo el train y evaluar en test
    best_pipe.fit(X_tr, y_tr)
    pred = best_pipe.predict(X_te)
    test_metrics = {
        "rmse": float(root_mean_squared_error(y_te, pred)),
        "mae": float(mean_absolute_error(y_te, pred)),
        "r2": float(r2_score(y_te, pred)),
    }
    print(f"\nGanador: {best_name}")
    print(f"  TEST RMSE={test_metrics['rmse']:.2f}  MAE={test_metrics['mae']:.2f}  "
          f"R2={test_metrics['r2']:.3f}")

    joblib.dump(best_pipe, ART / "delivery_model.joblib")
    json.dump({
        "task": "regression", "target": "delivery_days",
        "best_model": best_name, "cv": results, "test": test_metrics,
        "n_rows": int(len(X)), "features_num": num, "features_cat": cat,
    }, open(ART / "metrics_regression.json", "w"), indent=2, ensure_ascii=False)
    print("✓ Guardado delivery_model.joblib + metrics_regression.json")


if __name__ == "__main__":
    main()
