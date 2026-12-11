"""SHAP (TreeExplainer) ile global ve lokal açıklanabilir yapay zekâ modülü."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import shap

from src.feature_engineering import ALL_MODEL_FEATURES, FEATURE_LABELS_TR
from src.prediction import get_model_mtime, load_pipeline_and_metadata

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
DEFAULT_PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"


@lru_cache(maxsize=2)
def _get_tree_explainer_cached(models_dir_str: str, _mtime: float) -> shap.TreeExplainer:
    pipeline, _ = load_pipeline_and_metadata(models_dir_str)
    xgb_model = pipeline.named_steps["model"]
    return shap.TreeExplainer(xgb_model)


def _get_tree_explainer(models_dir: str | Path = DEFAULT_MODELS_DIR) -> shap.TreeExplainer:
    return _get_tree_explainer_cached(str(models_dir), get_model_mtime(models_dir))


@lru_cache(maxsize=2)
def _compute_global_shap_cached(
    models_dir_str: str,
    processed_dir_str: str,
    sample_size: int,
    _mtime: float,
) -> list[dict[str, Any]]:
    pipeline, metadata = load_pipeline_and_metadata(models_dir_str)
    ref_path = Path(processed_dir_str) / "dice_reference.parquet"
    if not ref_path.exists():
        return []

    ref_df = pd.read_parquet(ref_path)[ALL_MODEL_FEATURES]
    if len(ref_df) > sample_size:
        ref_df = ref_df.sample(sample_size, random_state=42)

    X_t = pipeline.named_steps["preprocessor"].transform(ref_df)
    explainer = _get_tree_explainer(models_dir_str)
    shap_vals = np.asarray(explainer.shap_values(X_t))
    if shap_vals.ndim == 3:
        shap_vals = shap_vals[:, :, 1]

    origins = metadata["transformed_feature_origins"]
    grouped = {feat: np.zeros(len(ref_df), dtype=float) for feat in ALL_MODEL_FEATURES}
    for col_idx, origin_feat in enumerate(origins):
        grouped[origin_feat] += shap_vals[:, col_idx]

    items: list[dict[str, Any]] = []
    for feat, vals in grouped.items():
        items.append(
            {
                "feature": feat,
                "label_tr": FEATURE_LABELS_TR.get(feat, feat),
                "mean_abs_shap": round(float(np.mean(np.abs(vals))), 4),
            }
        )
    items.sort(key=lambda x: x["mean_abs_shap"], reverse=True)
    return items


def compute_global_shap_importance(
    models_dir: str | Path = DEFAULT_MODELS_DIR,
    processed_dir: str | Path = DEFAULT_PROCESSED_DIR,
    sample_size: int = 800,
) -> list[dict[str, Any]]:
    """Referans veri alt kümesi üzerinde gerçek global SHAP değişken önemini hesaplar."""
    return _compute_global_shap_cached(
        str(models_dir),
        str(processed_dir),
        sample_size,
        get_model_mtime(models_dir),
    )


def explain_single_prediction(
    model_df: pd.DataFrame,
    models_dir: str | Path = DEFAULT_MODELS_DIR,
) -> dict[str, Any]:
    """Tek bir kullanıcı tahmini için lokal SHAP değerlerini ve Türkçe açıklamaları üretir."""
    pipeline, metadata = load_pipeline_and_metadata(str(models_dir))
    ordered_df = model_df[ALL_MODEL_FEATURES].copy()
    X_t = pipeline.named_steps["preprocessor"].transform(ordered_df)

    explainer = _get_tree_explainer(str(models_dir))
    raw_shap = np.asarray(explainer.shap_values(X_t))
    if raw_shap.ndim == 3:
        raw_shap = raw_shap[0, :, 1]
    elif raw_shap.ndim == 2:
        raw_shap = raw_shap[0]

    expected_val = explainer.expected_value
    if isinstance(expected_val, (list, np.ndarray)):
        base_value = float(np.asarray(expected_val).ravel()[-1])
    else:
        base_value = float(expected_val)

    origins = metadata["transformed_feature_origins"]
    agg_shap: dict[str, float] = {feat: 0.0 for feat in ALL_MODEL_FEATURES}
    for idx, origin in enumerate(origins):
        agg_shap[origin] += float(raw_shap[idx])

    row_dict = ordered_df.iloc[0].to_dict()
    contributions: list[dict[str, Any]] = []
    for feat, val in agg_shap.items():
        raw_val = row_dict[feat]
        direction = "Riski Artırıyor" if val > 0.005 else ("Riski Azaltıyor" if val < -0.005 else "Nötr")
        contributions.append(
            {
                "feature": feat,
                "label_tr": FEATURE_LABELS_TR.get(feat, feat),
                "value": _format_feature_value(feat, raw_val),
                "raw_value": raw_val,
                "shap_value": round(val, 4),
                "abs_shap": round(abs(val), 4),
                "direction": direction,
                "explanation_tr": _build_turkish_reason(feat, raw_val, val),
            }
        )

    contributions.sort(key=lambda x: x["abs_shap"], reverse=True)
    domain_cards = _build_domain_factor_cards(contributions, row_dict)

    return {
        "base_value_log_odds": round(base_value, 4),
        "total_shap_log_odds": round(float(sum(agg_shap.values())), 4),
        "contributions": contributions,
        "top_risk_drivers": [c for c in contributions if c["shap_value"] > 0][:5],
        "top_protective_drivers": [c for c in contributions if c["shap_value"] < 0][:5],
        "domain_cards": domain_cards,
    }


def _format_feature_value(feature: str, val: Any) -> str:
    if isinstance(val, (int, float, np.number)):
        fval = float(val)
        if feature in ("AMT_INCOME_TOTAL", "AMT_CREDIT", "AMT_ANNUITY", "BUREAU_ACTIVE_DEBT_SUM", "BUREAU_OVERDUE_SUM", "CC_LIMIT_MEAN", "CC_BALANCE_MEAN"):
            return f"₺{fval:,.0f}".replace(",", ".")
        if feature in ("CC_UTILIZATION_RATIO", "INST_LATE_PAYMENT_RATIO", "PREV_REFUSED_RATIO", "ANNUITY_INCOME_PERCENT", "INST_PAYMENT_RATIO"):
            return f"%{fval * 100:.1f}"
        if feature in ("CREDIT_INCOME_PERCENT", "DEBT_TO_INCOME_RATIO"):
            return f"{fval:.2f}x"
        if feature in ("AGE_YEARS", "EMPLOYED_YEARS", "CREDIT_TERM_MONTHS", "INST_AVG_DPD"):
            return f"{fval:.1f}"
        if feature in ("FLAG_OWN_CAR", "FLAG_OWN_REALTY", "IS_UNEMPLOYED"):
            return "Evet" if int(round(fval)) == 1 else "Hayır"
        return f"{fval:.0f}"
    tr_cat = {
        "Cash loans": "Nakit Kredi",
        "Revolving loans": "Döner Limitli Kredi",
        "Higher education": "Lisans",
        "Academic degree": "Yüksek Lisans / Doktora",
        "Incomplete higher": "Ön Lisans / Üniversite Terk",
        "Secondary / secondary special": "Lise",
        "Lower secondary": "Ortaokul ve Altı",
        "Married": "Evli",
        "Single / not married": "Bekar",
        "Civil marriage": "Birlikte Yaşam",
        "Separated": "Boşanmış",
        "Widow": "Dul",
        "House / apartment": "Kendi Evi / Apartman",
        "Rented apartment": "Kira",
        "With parents": "Aile Evi",
        "Municipal apartment": "Lojman / Kamu",
    }
    return tr_cat.get(str(val), str(val))


def _build_turkish_reason(feature: str, raw_val: Any, shap_val: float) -> str:
    label = FEATURE_LABELS_TR.get(feature, feature)
    formatted = _format_feature_value(feature, raw_val)
    if shap_val > 0.08:
        return f"{label} ({formatted}) değeri, modelin geri ödeme güçlüğü riski öngörüsünü belirgin biçimde yükseltti."
    if shap_val > 0.01:
        return f"{label} ({formatted}) göstergesi risk puanı üzerinde yukarı yönlü (olumsuz) etki oluşturdu."
    if shap_val < -0.08:
        return f"{label} ({formatted}) değeri risk puanınızı güçlü şekilde düşürerek olumlu katkı sağladı."
    if shap_val < -0.01:
        return f"{label} ({formatted}) göstergesi finansal profilinizi destekleyerek riski azalttı."
    return f"{label} ({formatted}) göstergesi risk tahmini üzerinde nötr/dengeli bir etkiye sahip."


def _build_domain_factor_cards(
    contributions: list[dict[str, Any]],
    row: dict[str, Any],
) -> list[dict[str, Any]]:
    """Hesap Basit akordeon bileşeniyle uyumlu 4 ana finansal etken kartı üretir."""
    by_feat = {c["feature"]: c for c in contributions}

    groups = [
        {
            "title": "Ödeme disiplini ve gecikme geçmişi",
            "features": [
                "INST_LATE_PAYMENT_RATIO",
                "INST_AVG_DPD",
                "INST_PAYMENT_RATIO",
                "BUREAU_OVERDUE_SUM",
                "BUREAU_MAX_DPD_MONTHS",
                "POS_DPD_MONTHS_COUNT",
            ],
        },
        {
            "title": "Kredi limitini ve kart kullanım oranı",
            "features": ["CC_UTILIZATION_RATIO", "CC_BALANCE_MEAN", "CC_LIMIT_MEAN"],
        },
        {
            "title": "Gelir, taksit yükü ve talep tutarı",
            "features": [
                "AMT_INCOME_TOTAL",
                "AMT_CREDIT",
                "AMT_ANNUITY",
                "CREDIT_INCOME_PERCENT",
                "ANNUITY_INCOME_PERCENT",
                "CREDIT_TERM_MONTHS",
            ],
        },
        {
            "title": "Mevcut kredi yükü ve çalışma istikrarı",
            "features": [
                "BUREAU_ACTIVE_DEBT_SUM",
                "DEBT_TO_INCOME_RATIO",
                "BUREAU_ACTIVE_LOAN_COUNT",
                "PREV_REFUSED_RATIO",
                "EMPLOYED_YEARS",
                "IS_UNEMPLOYED",
            ],
        },
    ]

    cards: list[dict[str, Any]] = []
    for grp in groups:
        net_shap = sum(by_feat[f]["shap_value"] for f in grp["features"] if f in by_feat)
        abs_impact = sum(by_feat[f]["abs_shap"] for f in grp["features"] if f in by_feat)

        if net_shap <= -0.15:
            grade, level_idx = "A+", 4
        elif net_shap <= -0.02:
            grade, level_idx = "A", 3
        elif net_shap <= 0.08:
            grade, level_idx = "B", 2
        elif net_shap <= 0.25:
            grade, level_idx = "C", 1
        else:
            grade, level_idx = "D", 0

        impact_label = (
            "Çok etkili" if abs_impact >= 0.30 else ("Etkili" if abs_impact >= 0.12 else "Sınırlı etki")
        )
        top_sub = sorted(
            [by_feat[f] for f in grp["features"] if f in by_feat],
            key=lambda x: x["abs_shap"],
            reverse=True,
        )[:2]
        summary_parts = [item["explanation_tr"] for item in top_sub]

        cards.append(
            {
                "title": grp["title"],
                "grade": grade,
                "level_index": level_idx,
                "net_shap": round(net_shap, 4),
                "impact_label": f"Finansal durum etkisi: {impact_label}",
                "summary_tr": " ".join(summary_parts),
            }
        )
    return cards

