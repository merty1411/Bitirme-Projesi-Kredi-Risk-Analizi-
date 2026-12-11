"""Home Credit Default Risk veri seti için kapsamlı keşifçi veri analizi (EDA)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

EXPECTED_TABLES = [
    "application_train.csv",
    "application_test.csv",
    "bureau.csv",
    "bureau_balance.csv",
    "credit_card_balance.csv",
    "installments_payments.csv",
    "previous_application.csv",
    "POS_CASH_balance.csv",
]

DEFAULT_RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
DEFAULT_PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"


def check_raw_tables(raw_dir: Path = DEFAULT_RAW_DIR) -> dict[str, bool]:
    """Ham veri klasöründeki beklenen 8 tablonun varlığını kontrol eder."""
    return {name: (raw_dir / name).exists() for name in EXPECTED_TABLES}


def analyze_table(csv_path: Path, sample_nrows: int | None = None) -> dict[str, Any]:
    """Tek bir CSV tablosunun boyut, eksik veri ve temel değişken özetini çıkarır."""
    df = pd.read_csv(csv_path, nrows=sample_nrows, low_memory=False)
    missing_pct = (df.isna().mean() * 100).round(2)
    top_missing = (
        missing_pct[missing_pct > 0]
        .sort_values(ascending=False)
        .head(15)
        .to_dict()
    )

    dtype_counts = df.dtypes.astype(str).value_counts().to_dict()

    info: dict[str, Any] = {
        "rows": int(df.shape[0]),
        "cols": int(df.shape[1]),
        "memory_mb": round(float(df.memory_usage(deep=True).sum() / (1024 * 1024)), 2),
        "columns_with_missing": int((df.isna().sum() > 0).sum()),
        "top_missing_pct": top_missing,
        "dtype_counts": dtype_counts,
        "columns": list(df.columns),
    }

    for key_col in ("SK_ID_CURR", "SK_ID_BUREAU", "SK_ID_PREV"):
        if key_col in df.columns:
            info[f"unique_{key_col}"] = int(df[key_col].nunique())

    if "TARGET" in df.columns:
        target_counts = df["TARGET"].value_counts().to_dict()
        target_rate = float(df["TARGET"].mean() * 100)
        info["target_distribution"] = {str(k): int(v) for k, v in target_counts.items()}
        info["default_rate_pct"] = round(target_rate, 3)

    if "DAYS_EMPLOYED" in df.columns:
        anomaly_count = int((df["DAYS_EMPLOYED"] == 365243).sum())
        info["days_employed_365243_count"] = anomaly_count

    if "DAYS_BIRTH" in df.columns:
        ages = (-df["DAYS_BIRTH"] / 365.25).describe().round(2).to_dict()
        info["age_years_summary"] = {k: float(v) for k, v in ages.items()}

    for col in ("AMT_INCOME_TOTAL", "AMT_CREDIT", "AMT_ANNUITY"):
        if col in df.columns:
            s = df[col].dropna()
            info[f"{col}_summary"] = {
                "min": round(float(s.min()), 2),
                "median": round(float(s.median()), 2),
                "mean": round(float(s.mean()), 2),
                "p99": round(float(np.percentile(s, 99)), 2),
                "max": round(float(s.max()), 2),
            }

    return info


def run_eda(
    raw_dir: Path = DEFAULT_RAW_DIR,
    output_path: Path = DEFAULT_PROCESSED_DIR / "eda_summary.json",
) -> dict[str, Any]:
    """Tüm Home Credit tablolarını analiz eder ve JSON özetini kaydeder."""
    presence = check_raw_tables(raw_dir)
    missing_files = [name for name, exists in presence.items() if not exists]
    if missing_files:
        raise FileNotFoundError(
            f"Eksik Home Credit tabloları ({raw_dir}): {', '.join(missing_files)}"
        )

    summary: dict[str, Any] = {"raw_dir": str(raw_dir), "tables": {}}
    for table_name in EXPECTED_TABLES:
        print(f"[EDA] Analiz ediliyor: {table_name} ...")
        summary["tables"][table_name] = analyze_table(raw_dir / table_name)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"[EDA] Özet kaydedildi: {output_path}")
    return summary


if __name__ == "__main__":
    result = run_eda()
    for name, meta in result["tables"].items():
        print(
            f" - {name:28s} | satır: {meta['rows']:>10,d} | sütun: {meta['cols']:>3d} | "
            f"eksik sütun: {meta['columns_with_missing']:>3d} | bellek: {meta['memory_mb']:>7.1f} MB"
        )
    train_meta = result["tables"]["application_train.csv"]
    print(
        f"\n[TARGET] Dağılım: {train_meta.get('target_distribution')} | "
        f"Temerrüt oranı: %{train_meta.get('default_rate_pct')}"
    )
    print(f"[ANOMALİ] DAYS_EMPLOYED == 365243 sayısı: {train_meta.get('days_employed_365243_count')}")

