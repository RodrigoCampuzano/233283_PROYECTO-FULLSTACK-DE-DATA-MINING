"""
Pipeline de preprocesamiento PARAMETRIZADO y REUTILIZABLE.

Una sola fabrica (make_preprocessor) la usan los dos modelos. Va DENTRO del
Pipeline de sklearn, asi se ajusta SOLO con datos de train en cada fold/split
(no hay fuga de datos). Maneja datos imperfectos de Olist:
  - numericas: imputa la mediana + escala
  - categoricas: imputa la moda + one-hot (ignora categorias nuevas en test)
"""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RANDOM_STATE = 42


def make_preprocessor(numeric, categorical):
    numeric_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        # sparse_output=False -> matriz densa, compatible con todos los modelos
        # (HistGradientBoosting no acepta entradas dispersas).
        ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=0.01,
                                 sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", numeric_pipe, numeric),
        ("cat", categorical_pipe, categorical),
    ])
