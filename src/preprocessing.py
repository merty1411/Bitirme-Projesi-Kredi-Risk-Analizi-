"""Veri sızıntısız ön işleme, aykırı değer kırpma ve veri bölme modülü."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, OneToOneFeatureMixin, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.feature_engineering import (
    ALL_MODEL_FEATURES,
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
)


class QuantileClipper(OneToOneFeatureMixin, BaseEstimator, TransformerMixin):
    """Yalnızca eğitim verisinden öğrenilen üst yüzdelik eşikleriyle aykırı değerleri kırpar."""

    def __init__(self, upper_quantile: float = 0.995) -> None:
        self.upper_quantile = upper_quantile
        self.lower_bounds_: np.ndarray | None = None
        self.upper_bounds_: np.ndarray | None = None

    def fit(self, X: Any, y: Any = None) -> "QuantileClipper":
        arr = np.asarray(X, dtype=float)
        self.n_features_in_ = arr.shape[1]
        self.lower_bounds_ = np.nanmin(arr, axis=0)
        self.upper_bounds_ = np.nanquantile(arr, self.upper_quantile, axis=0)
        return self

    def transform(self, X: Any) -> np.ndarray:
        arr = np.asarray(X, dtype=float)
        return np.clip(arr, self.lower_bounds_, self.upper_bounds_)


def split_dataset(
    df: pd.DataFrame,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series]:
    """Veriyi tabakalı (stratified) olarak %70 eğitim, %15 doğrulama, %15 test şeklinde böler."""
    X = df[ALL_MODEL_FEATURES].copy()
    y = df["TARGET"].astype(int).copy()

    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=random_state
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=random_state
    )
    return (
        X_train.reset_index(drop=True),
        X_val.reset_index(drop=True),
        X_test.reset_index(drop=True),
        y_train.reset_index(drop=True),
        y_val.reset_index(drop=True),
        y_test.reset_index(drop=True),
    )


def build_preprocessor() -> ColumnTransformer:
    """Sayısal ve kategorik sütunlar için scikit-learn ColumnTransformer döndürür."""
    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("clipper", QuantileClipper(upper_quantile=0.995)),
        ]
    )
    categorical_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, NUMERIC_FEATURES),
            ("cat", categorical_pipe, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )


def get_transformed_feature_origins(preprocessor: ColumnTransformer) -> list[str]:
    """Dönüştürülmüş her sütunun hangi orijinal özellikten geldiğini listeler."""
    origins: list[str] = []
    origins.extend(NUMERIC_FEATURES)

    cat_encoder: OneHotEncoder = preprocessor.named_transformers_["cat"].named_steps["ohe"]
    for feat_name, categories in zip(CATEGORICAL_FEATURES, cat_encoder.categories_):
        origins.extend([feat_name] * len(categories))
    return origins


def compute_dice_feature_metadata(X_train: pd.DataFrame) -> dict[str, Any]:
    """DiCE ve arayüz doğrulaması için gerçek eğitim verisi aralıklarını çıkarır."""
    ranges: dict[str, dict[str, float]] = {}
    for col in NUMERIC_FEATURES:
        s = X_train[col].dropna()
        ranges[col] = {
            "min": float(s.min()),
            "p01": float(np.quantile(s, 0.01)),
            "median": float(s.median()),
            "p95": float(np.quantile(s, 0.95)),
            "p99": float(np.quantile(s, 0.99)),
            "max": float(s.max()),
        }
    categories = {
        col: sorted(X_train[col].dropna().astype(str).unique().tolist())
        for col in CATEGORICAL_FEATURES
    }
    return {"numeric_ranges": ranges, "categorical_values": categories}


def load_processed_train(
    processed_dir: Path | None = None,
) -> pd.DataFrame:
    """İşlenmiş eğitim özellik matrisini yükler."""
    base = processed_dir or (Path(__file__).resolve().parents[1] / "data" / "processed")
    path = base / "train_features.parquet"
    if not path.exists():
        raise FileNotFoundError(f"İşlenmiş eğitim verisi bulunamadı: {path}")
    return pd.read_parquet(path)

