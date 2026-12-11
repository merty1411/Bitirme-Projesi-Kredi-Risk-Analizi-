"""Eğitilmiş XGBoost boru hattını yükleyerek kredi riski tahmini üreten modül."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.feature_engineering import ALL_MODEL_FEATURES, user_input_to_model_df

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[1] / "models"


def get_model_mtime(models_dir: str | Path = DEFAULT_MODELS_DIR) -> float:
    """Eğitilmiş model dosyasının son değiştirilme zamanını döndürür."""
    pipe_path = Path(models_dir) / "xgb_credit_pipeline.joblib"
    if not pipe_path.exists():
        return 0.0
    return float(pipe_path.stat().st_mtime)


@lru_cache(maxsize=2)
def _load_pipeline_cached(models_dir_str: str, _mtime: float) -> tuple[Any, dict[str, Any]]:
    base = Path(models_dir_str)
    pipe_path = base / "xgb_credit_pipeline.joblib"
    meta_path = base / "feature_metadata.json"
    if not pipe_path.exists() or not meta_path.exists():
        raise FileNotFoundError(
            "Eğitilmiş model dosyaları bulunamadı. Önce `python -m src.train` çalıştırın."
        )
    pipeline = joblib.load(pipe_path)
    with meta_path.open("r", encoding="utf-8") as f:
        metadata = json.load(f)
    return pipeline, metadata


def load_pipeline_and_metadata(
    models_dir: str | Path = DEFAULT_MODELS_DIR,
) -> tuple[Any, dict[str, Any]]:
    """Kaydedilmiş sklearn/XGBoost pipeline ve özellik meta verisini bellekten yükler."""
    return _load_pipeline_cached(str(models_dir), get_model_mtime(models_dir))


def load_model_metrics(models_dir: str | Path = DEFAULT_MODELS_DIR) -> dict[str, Any]:
    """Kayıtlı model değerlendirme metriklerini döndürür."""
    path = Path(models_dir) / "model_metrics.json"
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def probability_to_grade_and_score(
    prob: float,
    risk_cutoffs: dict[str, float] | None = None,
) -> tuple[int, str, str, str]:
    """
    Modelin temerrüt olasılığını kredi puanına (0-1000), harf notuna ve Türkçe risk sınıfına çevirir.
    Not: scale_pos_weight nedeniyle olasılık kesim noktaları doğrulama dağılımından gelir.
    """
    low_max = (risk_cutoffs or {}).get("low_max_prob", 0.42)
    med_max = (risk_cutoffs or {}).get("medium_max_prob", 0.65)

    p = float(np.clip(prob, 0.001, 0.999))
    score = int(round((1.0 - p) * 1000))

    if p <= low_max * 0.60:
        grade = "A+"
        label = "Düşük Risk"
        summary = "Finansal göstergeleriniz çok güçlü; ödeme yükü ve kredi geçmişi dengeli görünüyor."
    elif p <= low_max:
        grade = "A"
        label = "Düşük Risk"
        summary = "Temel finansal göstergeleriniz sağlıklı ve yönetilebilir bir risk profiline işaret ediyor."
    elif p <= (low_max + med_max) / 2.0:
        grade = "B+"
        label = "Orta Risk"
        summary = "Genel olarak düzenli bir yapı var; borç/gelir veya kredi tutarı optimizasyonu ile daha üst seviyeye çıkabilirsiniz."
    elif p <= med_max:
        grade = "B"
        label = "Orta Risk"
        summary = "Dikkat edilmesi gereken birkaç risk faktörü bulunuyor; taksit yükü ve kart kullanımını dengelemek faydalı olabilir."
    elif p <= min(med_max + 0.14, 0.88):
        grade = "C"
        label = "Yüksek Risk"
        summary = "Mevcut kredi yükü veya geçmiş ödeme sinyalleri geri ödeme güçlüğü riskini artırıyor."
    else:
        grade = "D"
        label = "Yüksek Risk"
        summary = "Model yüksek geri ödeme güçlüğü olasılığı öngörüyor; alternatif senaryoları incelemeniz önerilir."

    return score, grade, label, summary


def predict_from_user_input(
    user_input: dict[str, Any],
    models_dir: str | Path = DEFAULT_MODELS_DIR,
) -> dict[str, Any]:
    """Kullanıcı girdisini modelin beklediği formata çevirip XGBoost tahmini üretir."""
    model_df = user_input_to_model_df(user_input)
    return predict_from_model_df(model_df, models_dir=models_dir)


def predict_from_model_df(
    model_df: pd.DataFrame,
    models_dir: str | Path = DEFAULT_MODELS_DIR,
) -> dict[str, Any]:
    """Model özellik DataFrame'i üzerinde XGBoost tahmini ve risk puanlaması üretir."""
    pipeline, metadata = load_pipeline_and_metadata(str(models_dir))
    ordered_df = model_df[ALL_MODEL_FEATURES].copy()
    prob = float(pipeline.predict_proba(ordered_df)[0, 1])
    threshold = float(metadata.get("decision_threshold", 0.50))
    score, grade, risk_label, summary_text = probability_to_grade_and_score(
        prob, metadata.get("risk_cutoffs")
    )

    row = ordered_df.iloc[0].to_dict()
    return {
        "default_probability": round(prob, 4),
        "default_probability_pct": round(prob * 100.0, 1),
        "decision_threshold": threshold,
        "predicted_class": int(prob >= threshold),
        "risk_score": score,
        "grade": grade,
        "risk_label": risk_label,
        "summary_text": summary_text,
        "model_features": row,
    }

