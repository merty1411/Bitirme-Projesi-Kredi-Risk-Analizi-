"""XGBoost kredi riski tahmin modelinin eğitimi, hiperparametre optimizasyonu ve değerlendirmesi."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.pipeline import Pipeline

from src.evaluation import evaluate_binary_classifier, find_optimal_f1_threshold
from src.feature_engineering import (
    ALL_MODEL_FEATURES,
    CATEGORICAL_FEATURES,
    FEATURE_LABELS_TR,
    NUMERIC_FEATURES,
)
from src.preprocessing import (
    build_preprocessor,
    compute_dice_feature_metadata,
    get_transformed_feature_origins,
    load_processed_train,
    split_dataset,
)

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
DEFAULT_PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"

# Finansal kredi riskinde iktisadi ve akademik açıdan beklenen tekdüzelik (monotone) yönleri:
# +1: Değer arttıkça temerrüt riski azalamaz; -1: Değer arttıkça temerrüt riski artamaz.
MONOTONE_CONSTRAINTS_MAP: dict[str, int] = {
    "AMT_INCOME_TOTAL": -1,
    "EMPLOYED_YEARS": -1,
    "INST_PAYMENT_RATIO": -1,
    "AMT_CREDIT": 1,
    "CREDIT_INCOME_PERCENT": 1,
    "ANNUITY_INCOME_PERCENT": 1,
    "BUREAU_ACTIVE_LOAN_COUNT": 1,
    "BUREAU_ACTIVE_DEBT_SUM": 1,
    "BUREAU_OVERDUE_SUM": 1,
    "BUREAU_MAX_DPD_MONTHS": 1,
    "DEBT_TO_INCOME_RATIO": 1,
    "CC_BALANCE_MEAN": 1,
    "CC_UTILIZATION_RATIO": 1,
    "INST_LATE_PAYMENT_RATIO": 1,
    "INST_AVG_DPD": 1,
    "POS_DPD_MONTHS_COUNT": 1,
    "PREV_REFUSED_RATIO": 1,
}


def train_and_evaluate(
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
    models_dir: Path = DEFAULT_MODELS_DIR,
    random_state: int = 42,
) -> dict[str, Any]:
    """Modeli eğitir, doğrular, bağımsız test kümesinde değerlendirir ve artefaktları kaydeder."""
    t0 = time.time()
    df = load_processed_train(processed_dir)
    X_train, X_val, X_test, y_train, y_val, y_test = split_dataset(df, random_state=random_state)

    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    imbalance_ratio = neg_count / max(pos_count, 1)
    print(
        f"[TRAIN] Veri bölündü -> Train: {len(X_train):,d} | Val: {len(X_val):,d} | "
        f"Test: {len(X_test):,d} | scale_pos_weight (tam oran): {imbalance_ratio:.2f}"
    )

    preprocessor = build_preprocessor()
    X_train_t = preprocessor.fit_transform(X_train)
    X_val_t = preprocessor.transform(X_val)
    X_test_t = preprocessor.transform(X_test)
    feature_names_out = list(preprocessor.get_feature_names_out())
    feature_origins = get_transformed_feature_origins(preprocessor)
    monotone_tuple = tuple(MONOTONE_CONSTRAINTS_MAP.get(orig, 0) for orig in feature_origins)

    print(f"[TRAIN] Dönüştürülmüş özellik sayısı: {X_train_t.shape[1]}")

    # Hiperparametre ve scale_pos_weight adayları (doğrulama ROC-AUC'ye göre seçim)
    candidates = [
        {
            "name": "xgb_depth4_spw_balanced",
            "max_depth": 4,
            "learning_rate": 0.05,
            "min_child_weight": 20,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "reg_alpha": 1.0,
            "reg_lambda": 5.0,
            "scale_pos_weight": round(imbalance_ratio, 3),
        },
        {
            "name": "xgb_depth5_spw_balanced",
            "max_depth": 5,
            "learning_rate": 0.04,
            "min_child_weight": 25,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "reg_alpha": 1.5,
            "reg_lambda": 6.0,
            "scale_pos_weight": round(imbalance_ratio, 3),
        },
        {
            "name": "xgb_depth6_spw_balanced",
            "max_depth": 6,
            "learning_rate": 0.03,
            "min_child_weight": 30,
            "subsample": 0.8,
            "colsample_bytree": 0.75,
            "reg_alpha": 2.0,
            "reg_lambda": 8.0,
            "scale_pos_weight": round(imbalance_ratio, 3),
        },
        {
            "name": "xgb_depth5_spw_sqrt",
            "max_depth": 5,
            "learning_rate": 0.04,
            "min_child_weight": 25,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "reg_alpha": 1.5,
            "reg_lambda": 6.0,
            "scale_pos_weight": round(float(np.sqrt(imbalance_ratio)), 3),
        },
    ]

    best_model: xgb.XGBClassifier | None = None
    best_cfg: dict[str, Any] = {}
    best_val_auc = -1.0
    trials: list[dict[str, Any]] = []

    for cfg in candidates:
        print(f"[TRAIN] Deneniyor: {cfg['name']} ...")
        model = xgb.XGBClassifier(
            n_estimators=700,
            max_depth=cfg["max_depth"],
            learning_rate=cfg["learning_rate"],
            min_child_weight=cfg["min_child_weight"],
            subsample=cfg["subsample"],
            colsample_bytree=cfg["colsample_bytree"],
            reg_alpha=cfg["reg_alpha"],
            reg_lambda=cfg["reg_lambda"],
            scale_pos_weight=cfg["scale_pos_weight"],
            monotone_constraints=monotone_tuple,
            eval_metric="auc",
            early_stopping_rounds=40,
            tree_method="hist",
            n_jobs=-1,
            random_state=random_state,
        )
        model.fit(
            X_train_t,
            y_train,
            eval_set=[(X_val_t, y_val)],
            verbose=False,
        )
        val_prob = model.predict_proba(X_val_t)[:, 1]
        val_metrics = evaluate_binary_classifier(y_val.to_numpy(), val_prob, threshold=0.50)
        trials.append(
            {
                "name": cfg["name"],
                "best_iteration": int(model.best_iteration),
                "scale_pos_weight": cfg["scale_pos_weight"],
                "val_roc_auc": val_metrics["roc_auc"],
                "val_pr_auc": val_metrics["pr_auc"],
                "val_f1_at_050": val_metrics["f1_score"],
                "val_recall_at_050": val_metrics["recall"],
                "val_precision_at_050": val_metrics["precision"],
            }
        )
        print(
            f"   -> Val ROC-AUC: {val_metrics['roc_auc']:.4f} | "
            f"PR-AUC: {val_metrics['pr_auc']:.4f} | F1@0.50: {val_metrics['f1_score']:.4f} | "
            f"Iter: {model.best_iteration}"
        )
        if val_metrics["roc_auc"] > best_val_auc:
            best_val_auc = val_metrics["roc_auc"]
            best_model = model
            best_cfg = cfg

    assert best_model is not None

    # Bağımsız doğrulama kümesinde F1-optimum eşik ve bağımsız test kümesinde final değerlendirme
    val_prob_best = best_model.predict_proba(X_val_t)[:, 1]
    optimal_threshold = find_optimal_f1_threshold(y_val.to_numpy(), val_prob_best)

    test_prob = best_model.predict_proba(X_test_t)[:, 1]
    test_metrics_050 = evaluate_binary_classifier(y_test.to_numpy(), test_prob, threshold=0.50)
    test_metrics_opt = evaluate_binary_classifier(
        y_test.to_numpy(), test_prob, threshold=optimal_threshold
    )

    # Risk skorunu ve sınıf kesim noktalarını doğrulama dağılımına göre kalibre et (istatistiksel kesim)
    q_low, q_med = np.quantile(val_prob_best, [0.55, 0.82])

    # Tam sklearn Pipeline paketlemesi (DiCE ve inference ile uyumlu; early_stopping kapatılarak predict için temiz)
    best_model.set_params(early_stopping_rounds=None)
    full_pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", best_model),
        ]
    )

    models_dir.mkdir(parents=True, exist_ok=True)
    pipeline_path = models_dir / "xgb_credit_pipeline.joblib"
    joblib.dump(full_pipeline, pipeline_path, compress=3)

    # DiCE için 4.000 satırlık tabakalı referans alt kümesi kaydet
    dice_ref = X_train.copy()
    dice_ref["TARGET"] = y_train.values
    sample_parts = [
        dice_ref[dice_ref["TARGET"] == cls_val].sample(
            min(int((dice_ref["TARGET"] == cls_val).sum()), 2000),
            random_state=random_state,
        )
        for cls_val in (0, 1)
    ]
    dice_sample = pd.concat(sample_parts, axis=0).sample(frac=1.0, random_state=random_state).reset_index(drop=True)
    dice_ref_path = processed_dir / "dice_reference.parquet"
    dice_sample.to_parquet(dice_ref_path, index=False)

    dice_meta = compute_dice_feature_metadata(X_train)
    feature_metadata = {
        "all_features": ALL_MODEL_FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "feature_labels_tr": FEATURE_LABELS_TR,
        "transformed_feature_names": feature_names_out,
        "transformed_feature_origins": feature_origins,
        "decision_threshold": optimal_threshold,
        "risk_cutoffs": {
            "low_max_prob": round(float(q_low), 4),
            "medium_max_prob": round(float(q_med), 4),
        },
        "dice_metadata": dice_meta,
    }
    with (models_dir / "feature_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(feature_metadata, f, ensure_ascii=False, indent=2)

    metrics_payload = {
        "dataset_splits": {
            "train_rows": len(X_train),
            "val_rows": len(X_val),
            "test_rows": len(X_test),
            "train_default_rate_pct": round(float(y_train.mean() * 100), 3),
            "scale_pos_weight_full": round(imbalance_ratio, 3),
        },
        "selected_model": {
            **best_cfg,
            "best_iteration": int(best_model.best_iteration),
            "monotone_constraints_applied": True,
        },
        "validation_trials": trials,
        "test_metrics_default_050": test_metrics_050,
        "test_metrics_optimal_f1": test_metrics_opt,
        "training_seconds": round(time.time() - t0, 2),
    }
    with (models_dir / "model_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, ensure_ascii=False, indent=2)

    print(
        f"\n[TRAIN] Seçilen Model: {best_cfg['name']} | "
        f"Test ROC-AUC: {test_metrics_050['roc_auc']:.4f} | "
        f"Test F1@0.50: {test_metrics_050['f1_score']:.4f} | "
        f"Test F1@{optimal_threshold}: {test_metrics_opt['f1_score']:.4f}"
    )
    return metrics_payload


if __name__ == "__main__":
    train_and_evaluate()