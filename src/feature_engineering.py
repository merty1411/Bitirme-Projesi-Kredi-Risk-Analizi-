"""Home Credit çoklu tablolarından müşteri bazlı özellik mühendisliği ve UI-model eşleştirme modülü."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

DEFAULT_RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
DEFAULT_PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"

NUMERIC_FEATURES: list[str] = [
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "CREDIT_INCOME_PERCENT",
    "ANNUITY_INCOME_PERCENT",
    "CREDIT_TERM_MONTHS",
    "AGE_YEARS",
    "EMPLOYED_YEARS",
    "IS_UNEMPLOYED",
    "EMPLOYED_TO_AGE_RATIO",
    "CNT_CHILDREN",
    "CNT_FAM_MEMBERS",
    "FLAG_OWN_CAR",
    "FLAG_OWN_REALTY",
    "REGION_RATING_CLIENT",
    "BUREAU_ACTIVE_LOAN_COUNT",
    "BUREAU_CLOSED_LOAN_COUNT",
    "BUREAU_ACTIVE_DEBT_SUM",
    "BUREAU_OVERDUE_SUM",
    "BUREAU_MAX_DPD_MONTHS",
    "DEBT_TO_INCOME_RATIO",
    "CC_LIMIT_MEAN",
    "CC_BALANCE_MEAN",
    "CC_UTILIZATION_RATIO",
    "INST_LATE_PAYMENT_RATIO",
    "INST_AVG_DPD",
    "INST_PAYMENT_RATIO",
    "POS_DPD_MONTHS_COUNT",
    "PREV_APP_COUNT",
    "PREV_REFUSED_RATIO",
]

CATEGORICAL_FEATURES: list[str] = [
    "NAME_CONTRACT_TYPE",
    "NAME_EDUCATION_TYPE",
    "NAME_FAMILY_STATUS",
    "NAME_HOUSING_TYPE",
    "OCCUPATION_TYPE",
]

ALL_MODEL_FEATURES: list[str] = NUMERIC_FEATURES + CATEGORICAL_FEATURES

FEATURE_LABELS_TR: dict[str, str] = {
    "AMT_INCOME_TOTAL": "Yıllık Net Gelir",
    "AMT_CREDIT": "Talep Edilen Kredi Tutarı",
    "AMT_ANNUITY": "Aylık Taksit Tutarı",
    "CREDIT_INCOME_PERCENT": "Kredi Tutarı / Yıllık Gelir Oranı",
    "ANNUITY_INCOME_PERCENT": "Yıllık Taksit / Gelir Yükü",
    "CREDIT_TERM_MONTHS": "Tahmini Vade Süresi (Ay)",
    "AGE_YEARS": "Yaş",
    "EMPLOYED_YEARS": "Çalışma Süresi (Yıl)",
    "IS_UNEMPLOYED": "Çalışma Durumu (Çalışmıyor/Emekli)",
    "EMPLOYED_TO_AGE_RATIO": "Çalışma Süresi / Yaş Oranı",
    "CNT_CHILDREN": "Çocuk Sayısı",
    "CNT_FAM_MEMBERS": "Hane Birey Sayısı",
    "FLAG_OWN_CAR": "Araç Sahipliği",
    "FLAG_OWN_REALTY": "Konut Mülkiyeti",
    "REGION_RATING_CLIENT": "Bölge Sosyoekonomik Derecesi",
    "BUREAU_ACTIVE_LOAN_COUNT": "Aktif Kredi Sayısı",
    "BUREAU_CLOSED_LOAN_COUNT": "Kapanmış Kredi Sayısı",
    "BUREAU_ACTIVE_DEBT_SUM": "Mevcut Toplam Kredi Borcu",
    "BUREAU_OVERDUE_SUM": "Gecikmiş Borç Tutarı",
    "BUREAU_MAX_DPD_MONTHS": "Büro Gecikmeli Ay Sayısı",
    "DEBT_TO_INCOME_RATIO": "Mevcut Borç / Yıllık Gelir Oranı",
    "CC_LIMIT_MEAN": "Kredi Kartı Limiti",
    "CC_BALANCE_MEAN": "Güncel Kredi Kartı Borcu",
    "CC_UTILIZATION_RATIO": "Kredi Kartı Limit Kullanım Oranı",
    "INST_LATE_PAYMENT_RATIO": "Gecikmiş Taksit Oranı",
    "INST_AVG_DPD": "Ortalama Taksit Gecikmesi (Gün)",
    "INST_PAYMENT_RATIO": "Taksit Ödeme Tamamlama Oranı",
    "POS_DPD_MONTHS_COUNT": "Taksitli Alışveriş Gecikme Ayı",
    "PREV_APP_COUNT": "Önceki Kredi Başvuru Sayısı",
    "PREV_REFUSED_RATIO": "Önceki Başvuru Red Oranı",
    "NAME_CONTRACT_TYPE": "Kredi Türü",
    "NAME_EDUCATION_TYPE": "Eğitim Durumu",
    "NAME_FAMILY_STATUS": "Medeni Hal",
    "NAME_HOUSING_TYPE": "Konut Durumu",
    "OCCUPATION_TYPE": "Meslek Grubu",
}


def aggregate_bureau(raw_dir: Path = DEFAULT_RAW_DIR) -> pd.DataFrame:
    """bureau.csv ve bureau_balance.csv tablolarından müşteri bazlı kredi yükü göstergeleri üretir."""
    print("[FE] bureau & bureau_balance işleniyor...")
    bb = pd.read_csv(
        raw_dir / "bureau_balance.csv",
        usecols=["SK_ID_BUREAU", "STATUS"],
    )
    bb["IS_DPD"] = bb["STATUS"].isin(["1", "2", "3", "4", "5"]).astype(np.int8)
    bb_agg = bb.groupby("SK_ID_BUREAU", as_index=False)["IS_DPD"].sum().rename(
        columns={"IS_DPD": "BB_DPD_MONTHS"}
    )
    del bb

    bureau = pd.read_csv(
        raw_dir / "bureau.csv",
        usecols=[
            "SK_ID_CURR",
            "SK_ID_BUREAU",
            "CREDIT_ACTIVE",
            "AMT_CREDIT_SUM_DEBT",
            "AMT_CREDIT_SUM_OVERDUE",
        ],
    )
    bureau = bureau.merge(bb_agg, on="SK_ID_BUREAU", how="left")
    del bb_agg

    bureau["IS_ACTIVE"] = (bureau["CREDIT_ACTIVE"] == "Active").astype(np.int8)
    bureau["IS_CLOSED"] = (bureau["CREDIT_ACTIVE"] == "Closed").astype(np.int8)
    bureau["ACTIVE_DEBT"] = np.where(
        bureau["CREDIT_ACTIVE"] == "Active",
        bureau["AMT_CREDIT_SUM_DEBT"].clip(lower=0).fillna(0.0),
        0.0,
    )
    bureau["OVERDUE_CLEAN"] = bureau["AMT_CREDIT_SUM_OVERDUE"].clip(lower=0).fillna(0.0)
    bureau["BB_DPD_MONTHS"] = bureau["BB_DPD_MONTHS"].fillna(0.0)

    agg = bureau.groupby("SK_ID_CURR", as_index=False).agg(
        BUREAU_ACTIVE_LOAN_COUNT=("IS_ACTIVE", "sum"),
        BUREAU_CLOSED_LOAN_COUNT=("IS_CLOSED", "sum"),
        BUREAU_ACTIVE_DEBT_SUM=("ACTIVE_DEBT", "sum"),
        BUREAU_OVERDUE_SUM=("OVERDUE_CLEAN", "sum"),
        BUREAU_MAX_DPD_MONTHS=("BB_DPD_MONTHS", "max"),
    )
    return agg


def aggregate_credit_card(raw_dir: Path = DEFAULT_RAW_DIR) -> pd.DataFrame:
    """credit_card_balance.csv tablosundan kart limiti, bakiye ve kullanım oranı çıkarır."""
    print("[FE] credit_card_balance işleniyor...")
    cc = pd.read_csv(
        raw_dir / "credit_card_balance.csv",
        usecols=["SK_ID_CURR", "AMT_BALANCE", "AMT_CREDIT_LIMIT_ACTUAL"],
    )
    cc["AMT_BALANCE"] = cc["AMT_BALANCE"].clip(lower=0).fillna(0.0)
    cc["AMT_CREDIT_LIMIT_ACTUAL"] = cc["AMT_CREDIT_LIMIT_ACTUAL"].clip(lower=0).fillna(0.0)
    agg = cc.groupby("SK_ID_CURR", as_index=False).agg(
        CC_LIMIT_MEAN=("AMT_CREDIT_LIMIT_ACTUAL", "mean"),
        CC_BALANCE_MEAN=("AMT_BALANCE", "mean"),
    )
    agg["CC_UTILIZATION_RATIO"] = np.where(
        agg["CC_LIMIT_MEAN"] > 0,
        (agg["CC_BALANCE_MEAN"] / agg["CC_LIMIT_MEAN"]).clip(0.0, 2.0),
        0.0,
    )
    return agg


def aggregate_installments(raw_dir: Path = DEFAULT_RAW_DIR) -> pd.DataFrame:
    """installments_payments.csv tablosundan taksit gecikme ve ödeme disiplin göstergeleri üretir."""
    print("[FE] installments_payments işleniyor...")
    inst = pd.read_csv(
        raw_dir / "installments_payments.csv",
        usecols=["SK_ID_CURR", "DAYS_INSTALMENT", "DAYS_ENTRY_PAYMENT", "AMT_INSTALMENT", "AMT_PAYMENT"],
    )
    dpd = (inst["DAYS_ENTRY_PAYMENT"] - inst["DAYS_INSTALMENT"]).fillna(0.0).clip(lower=0.0)
    inst["DPD"] = dpd
    inst["IS_LATE"] = (dpd > 0).astype(np.int8)
    inst["PAY_RATIO"] = np.where(
        inst["AMT_INSTALMENT"] > 0,
        (inst["AMT_PAYMENT"].fillna(0.0) / inst["AMT_INSTALMENT"]).clip(0.0, 2.0),
        1.0,
    )
    agg = inst.groupby("SK_ID_CURR", as_index=False).agg(
        INST_LATE_PAYMENT_RATIO=("IS_LATE", "mean"),
        INST_AVG_DPD=("DPD", "mean"),
        INST_PAYMENT_RATIO=("PAY_RATIO", "mean"),
    )
    return agg


def aggregate_pos_cash(raw_dir: Path = DEFAULT_RAW_DIR) -> pd.DataFrame:
    """POS_CASH_balance.csv tablosundan gecikmeli ay sayısını çıkarır."""
    print("[FE] POS_CASH_balance işleniyor...")
    pos = pd.read_csv(
        raw_dir / "POS_CASH_balance.csv",
        usecols=["SK_ID_CURR", "SK_DPD"],
    )
    pos["POS_HAS_DPD"] = (pos["SK_DPD"].fillna(0) > 0).astype(np.int8)
    return pos.groupby("SK_ID_CURR", as_index=False).agg(
        POS_DPD_MONTHS_COUNT=("POS_HAS_DPD", "sum")
    )


def aggregate_previous_applications(raw_dir: Path = DEFAULT_RAW_DIR) -> pd.DataFrame:
    """previous_application.csv tablosundan önceki kredi başvuru ve red oranı göstergelerini üretir."""
    print("[FE] previous_application işleniyor...")
    prev = pd.read_csv(
        raw_dir / "previous_application.csv",
        usecols=["SK_ID_CURR", "SK_ID_PREV", "NAME_CONTRACT_STATUS"],
    )
    prev["IS_REFUSED"] = (prev["NAME_CONTRACT_STATUS"] == "Refused").astype(np.int8)
    agg = prev.groupby("SK_ID_CURR", as_index=False).agg(
        PREV_APP_COUNT=("SK_ID_PREV", "count"),
        PREV_REFUSED_RATIO=("IS_REFUSED", "mean"),
    )
    return agg


def engineer_application_features(app_df: pd.DataFrame) -> pd.DataFrame:
    """Ana başvuru tablosundan aykırı değerleri temizlenmiş, UI uyumlu sütunları türetir."""
    df = pd.DataFrame(index=app_df.index)
    df["SK_ID_CURR"] = app_df["SK_ID_CURR"].values
    if "TARGET" in app_df.columns:
        df["TARGET"] = app_df["TARGET"].astype(int).values

    income = app_df["AMT_INCOME_TOTAL"].clip(lower=1.0)
    credit = app_df["AMT_CREDIT"].clip(lower=1.0)
    annuity = app_df["AMT_ANNUITY"].fillna(credit / 20.0).clip(lower=1.0)

    df["AMT_INCOME_TOTAL"] = income
    df["AMT_CREDIT"] = credit
    df["AMT_ANNUITY"] = annuity
    df["CREDIT_INCOME_PERCENT"] = (credit / income).clip(0.0, 40.0)
    df["ANNUITY_INCOME_PERCENT"] = ((annuity * 12.0) / income).clip(0.0, 10.0)
    df["CREDIT_TERM_MONTHS"] = (credit / annuity).clip(1.0, 120.0)

    age_years = (-app_df["DAYS_BIRTH"] / 365.25).clip(18.0, 80.0)
    df["AGE_YEARS"] = age_years

    is_unemployed = (
        (app_df["DAYS_EMPLOYED"] == 365243)
        | (app_df["DAYS_EMPLOYED"] > 0)
        | app_df["NAME_INCOME_TYPE"].isin(["Pensioner", "Unemployed", "Student"])
    ).astype(int)
    employed_days = app_df["DAYS_EMPLOYED"].where(app_df["DAYS_EMPLOYED"] <= 0, np.nan)
    employed_years = (-employed_days / 365.25).clip(0.0, 55.0).fillna(0.0)

    df["IS_UNEMPLOYED"] = is_unemployed
    df["EMPLOYED_YEARS"] = np.where(is_unemployed == 1, 0.0, employed_years)
    df["EMPLOYED_TO_AGE_RATIO"] = (df["EMPLOYED_YEARS"] / age_years).clip(0.0, 0.85)

    df["CNT_CHILDREN"] = app_df["CNT_CHILDREN"].fillna(0).clip(0, 10).astype(int)
    df["CNT_FAM_MEMBERS"] = (
        app_df["CNT_FAM_MEMBERS"].fillna(df["CNT_CHILDREN"] + 1).clip(1, 15).astype(float)
    )
    df["FLAG_OWN_CAR"] = (app_df["FLAG_OWN_CAR"] == "Y").astype(int)
    df["FLAG_OWN_REALTY"] = (app_df["FLAG_OWN_REALTY"] == "Y").astype(int)
    df["REGION_RATING_CLIENT"] = app_df["REGION_RATING_CLIENT"].fillna(2).clip(1, 3).astype(int)

    df["NAME_CONTRACT_TYPE"] = app_df["NAME_CONTRACT_TYPE"].fillna("Cash loans").astype(str)
    df["NAME_EDUCATION_TYPE"] = (
        app_df["NAME_EDUCATION_TYPE"].fillna("Secondary / secondary special").astype(str)
    )
    fam = app_df["NAME_FAMILY_STATUS"].replace({"Unknown": "Single / not married"})
    df["NAME_FAMILY_STATUS"] = fam.fillna("Single / not married").astype(str)
    df["NAME_HOUSING_TYPE"] = app_df["NAME_HOUSING_TYPE"].fillna("House / apartment").astype(str)
    df["OCCUPATION_TYPE"] = app_df["OCCUPATION_TYPE"].fillna("Belirtilmemiş").astype(str)
    return df


def build_feature_dataset(
    raw_dir: Path = DEFAULT_RAW_DIR,
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tüm tablolardan temizlenmiş eğitim ve test özellik matrislerini üretir ve kaydeder."""
    bureau_agg = aggregate_bureau(raw_dir)
    cc_agg = aggregate_credit_card(raw_dir)
    inst_agg = aggregate_installments(raw_dir)
    pos_agg = aggregate_pos_cash(raw_dir)
    prev_agg = aggregate_previous_applications(raw_dir)

    outputs: list[pd.DataFrame] = []
    for split_name in ("application_train.csv", "application_test.csv"):
        print(f"[FE] {split_name} birleştiriliyor...")
        raw_app = pd.read_csv(raw_dir / split_name, low_memory=False)
        base = engineer_application_features(raw_app)

        merged = (
            base.merge(bureau_agg, on="SK_ID_CURR", how="left")
            .merge(cc_agg, on="SK_ID_CURR", how="left")
            .merge(inst_agg, on="SK_ID_CURR", how="left")
            .merge(pos_agg, on="SK_ID_CURR", how="left")
            .merge(prev_agg, on="SK_ID_CURR", how="left")
        )

        zero_fill_cols = [
            "BUREAU_ACTIVE_LOAN_COUNT",
            "BUREAU_CLOSED_LOAN_COUNT",
            "BUREAU_ACTIVE_DEBT_SUM",
            "BUREAU_OVERDUE_SUM",
            "BUREAU_MAX_DPD_MONTHS",
            "CC_LIMIT_MEAN",
            "CC_BALANCE_MEAN",
            "CC_UTILIZATION_RATIO",
            "INST_LATE_PAYMENT_RATIO",
            "INST_AVG_DPD",
            "POS_DPD_MONTHS_COUNT",
            "PREV_APP_COUNT",
            "PREV_REFUSED_RATIO",
        ]
        for col in zero_fill_cols:
            merged[col] = merged[col].fillna(0.0)

        merged["INST_PAYMENT_RATIO"] = merged["INST_PAYMENT_RATIO"].fillna(1.0)
        merged["DEBT_TO_INCOME_RATIO"] = (
            merged["BUREAU_ACTIVE_DEBT_SUM"] / merged["AMT_INCOME_TOTAL"].clip(lower=1.0)
        ).clip(0.0, 50.0)
        outputs.append(merged)

    train_df, test_df = outputs
    processed_dir.mkdir(parents=True, exist_ok=True)
    train_path = processed_dir / "train_features.parquet"
    test_path = processed_dir / "test_features.parquet"
    train_df.to_parquet(train_path, index=False)
    test_df.to_parquet(test_path, index=False)
    print(f"[FE] Tamamlandı -> Train: {train_df.shape}, Test: {test_df.shape}")
    return train_df, test_df


def resolve_reference_monthly_rate(amount: float, term_months: int) -> float:
    """Türkiye tüketici kredisi piyasası için tutar/vade kademeli referans aylık faiz oranını (%) döner."""
    if amount <= 125_000.0 and term_months <= 12:
        return 3.49
    if amount <= 250_000.0 and term_months <= 24:
        return 3.69
    return 3.89


def estimate_turkish_loan_installment(
    amount: float,
    term_months: int,
    monthly_rate_pct: float | None = None,
) -> tuple[float, float]:
    """
    %15 KKDF ve %15 BSMV dahil (vergi çarpanı 1.30) gerçekçi aylık taksit tutarını
    ve uygulanan nominal aylık faiz oranını (%) hesaplar.
    """
    p = max(float(amount), 1000.0)
    n = max(int(round(term_months)), 1)
    r_nom = float(monthly_rate_pct) if monthly_rate_pct is not None else resolve_reference_monthly_rate(p, n)
    r_eff = (max(r_nom, 0.0) * 1.30) / 100.0
    if r_eff <= 0.0:
        return round(p / n, 2), r_nom
    factor = (1.0 + r_eff) ** n
    installment = p * (r_eff * factor) / (factor - 1.0)
    return round(installment, 2), r_nom


def user_input_to_model_df(user_input: dict[str, Any]) -> pd.DataFrame:
    """Arayüzden gelen kullanıcı finansal verisini modelin beklediği tek satırlık DataFrame'e dönüştürür."""
    monthly_income = max(float(user_input.get("monthly_income", 15000.0)), 100.0)
    annual_income = monthly_income * 12.0

    credit_amount = max(float(user_input.get("credit_amount", 250000.0)), 1000.0)
    term_months = max(int(round(float(user_input.get("credit_term_months", 24.0)))), 1)
    if user_input.get("monthly_annuity") is not None:
        monthly_annuity = float(user_input["monthly_annuity"])
    else:
        monthly_annuity, _ = estimate_turkish_loan_installment(credit_amount, term_months)
    monthly_annuity = max(monthly_annuity, 100.0)

    age_years = float(np.clip(float(user_input.get("age_years", 32.0)), 18.0, 80.0))
    is_unemployed = 1 if user_input.get("employment_status") == "Çalışmıyorum" else 0
    years_employed = 0.0 if is_unemployed else float(
        np.clip(float(user_input.get("years_employed", 3.0)), 0.0, max(age_years - 18.0, 0.0))
    )

    cnt_children = int(np.clip(int(user_input.get("cnt_children", 0)), 0, 10))
    family_status_raw = str(user_input.get("family_status", "Bekar"))
    family_map = {
        "Evli": "Married",
        "Bekar": "Single / not married",
        "Resmi Olmayan Birliktelik": "Civil marriage",
        "Boşanmış": "Separated",
        "Dul": "Widow",
    }
    family_status = family_map.get(family_status_raw, "Single / not married")
    base_adults = 2 if family_status in ("Married", "Civil marriage") else 1
    cnt_fam = float(base_adults + cnt_children)

    housing_map = {
        "Kendi evim": ("House / apartment", 1),
        "Kira": ("Rented apartment", 0),
        "Aile evi": ("With parents", 0),
        "Lojman / Kamu": ("Municipal apartment", 0),
    }
    housing_type, flag_realty = housing_map.get(
        str(user_input.get("housing_type", "Kendi evim")),
        ("House / apartment", 1),
    )

    education_map = {
        "Lisans": "Higher education",
        "Yüksek Lisans / Doktora": "Academic degree",
        "Ön Lisans / Üniversite Terk": "Incomplete higher",
        "Lise": "Secondary / secondary special",
        "Ortaokul ve Altı": "Lower secondary",
    }
    education_type = education_map.get(
        str(user_input.get("education_type", "Lisans")),
        "Higher education",
    )

    occupation_map = {
        "Belirtilmemiş / Öğrenci": "Belirtilmemiş",
        "Mühendis / Bilişim Uzmanı": "High skill tech staff",
        "Yönetici": "Managers",
        "Memur / Uzman Personel": "Core staff",
        "Muhasebe / Finans": "Accountants",
        "Sağlık Çalışanı": "Medicine staff",
        "Satış / Pazarlama": "Sales staff",
        "Şoför / Lojistik": "Drivers",
        "İşçi / Tekniker": "Laborers",
        "Güvenlik / Hizmet": "Security staff",
    }
    occupation_type = occupation_map.get(
        str(user_input.get("occupation_type", "Memur / Uzman Personel")),
        "Core staff",
    )

    flag_car = 1 if user_input.get("own_car") in (True, "Aracım var", "Y", 1) else 0
    contract_type = (
        "Revolving loans"
        if user_input.get("contract_type") == "Döner Limitli Kredi"
        else "Cash loans"
    )

    active_debt = max(float(user_input.get("existing_debt_total", 0.0)), 0.0)
    active_loans = max(float(user_input.get("active_loan_count", 0)), 0.0)
    closed_loans = max(float(user_input.get("closed_loan_count", 1)), 0.0)
    overdue_sum = max(float(user_input.get("overdue_debt_amount", 0.0)), 0.0)

    cc_limit = max(float(user_input.get("credit_card_limit", 0.0)), 0.0)
    cc_balance = max(float(user_input.get("credit_card_balance", 0.0)), 0.0)
    cc_util = float(np.clip(cc_balance / cc_limit, 0.0, 2.0)) if cc_limit > 0 else 0.0

    late_ratio = float(np.clip(float(user_input.get("late_payment_pct", 0.0)) / 100.0, 0.0, 1.0))
    avg_dpd = max(float(user_input.get("avg_delay_days", 0.0)), 0.0)
    pay_completion = float(np.clip(float(user_input.get("payment_completion_pct", 100.0)) / 100.0, 0.0, 2.0))
    dpd_months = max(float(user_input.get("dpd_months_count", 0.0)), 0.0)

    prev_apps = max(float(user_input.get("previous_app_count", 1.0)), 0.0)
    prev_refused = max(float(user_input.get("previous_refused_count", 0.0)), 0.0)
    prev_refused_ratio = float(np.clip(prev_refused / prev_apps, 0.0, 1.0)) if prev_apps > 0 else 0.0

    row = {
        "AMT_INCOME_TOTAL": annual_income,
        "AMT_CREDIT": credit_amount,
        "AMT_ANNUITY": monthly_annuity,
        "CREDIT_INCOME_PERCENT": float(np.clip(credit_amount / annual_income, 0.0, 40.0)),
        "ANNUITY_INCOME_PERCENT": float(np.clip((monthly_annuity * 12.0) / annual_income, 0.0, 10.0)),
        "CREDIT_TERM_MONTHS": float(np.clip(credit_amount / monthly_annuity, 1.0, 120.0)),
        "AGE_YEARS": age_years,
        "EMPLOYED_YEARS": years_employed,
        "IS_UNEMPLOYED": is_unemployed,
        "EMPLOYED_TO_AGE_RATIO": float(np.clip(years_employed / age_years, 0.0, 0.85)),
        "CNT_CHILDREN": cnt_children,
        "CNT_FAM_MEMBERS": cnt_fam,
        "FLAG_OWN_CAR": flag_car,
        "FLAG_OWN_REALTY": flag_realty,
        "REGION_RATING_CLIENT": int(np.clip(int(user_input.get("region_rating", 2)), 1, 3)),
        "BUREAU_ACTIVE_LOAN_COUNT": active_loans,
        "BUREAU_CLOSED_LOAN_COUNT": closed_loans,
        "BUREAU_ACTIVE_DEBT_SUM": active_debt,
        "BUREAU_OVERDUE_SUM": overdue_sum,
        "BUREAU_MAX_DPD_MONTHS": dpd_months,
        "DEBT_TO_INCOME_RATIO": float(np.clip(active_debt / annual_income, 0.0, 50.0)),
        "CC_LIMIT_MEAN": cc_limit,
        "CC_BALANCE_MEAN": cc_balance,
        "CC_UTILIZATION_RATIO": cc_util,
        "INST_LATE_PAYMENT_RATIO": late_ratio,
        "INST_AVG_DPD": avg_dpd,
        "INST_PAYMENT_RATIO": pay_completion,
        "POS_DPD_MONTHS_COUNT": dpd_months,
        "PREV_APP_COUNT": prev_apps,
        "PREV_REFUSED_RATIO": prev_refused_ratio,
        "NAME_CONTRACT_TYPE": contract_type,
        "NAME_EDUCATION_TYPE": education_type,
        "NAME_FAMILY_STATUS": family_status,
        "NAME_HOUSING_TYPE": housing_type,
        "OCCUPATION_TYPE": occupation_type,
    }
    return pd.DataFrame([row])[ALL_MODEL_FEATURES]


if __name__ == "__main__":
    build_feature_dataset()

