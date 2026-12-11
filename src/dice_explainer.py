"""DiCE (dice-ml) ile gerçekçi ve kısıtlı karşı olgusal (counterfactual) senaryolar."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import dice_ml
import numpy as np
import pandas as pd

from src.feature_engineering import (
    ALL_MODEL_FEATURES,
    FEATURE_LABELS_TR,
    NUMERIC_FEATURES,
    estimate_turkish_loan_installment,
    user_input_to_model_df,
)
from src.prediction import get_model_mtime, load_pipeline_and_metadata, probability_to_grade_and_score

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
DEFAULT_PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"

# Kullanıcının başvuru öncesi/sırasında değiştirebileceği gerçekçi eylem alanları (yaş ve geçmiş sabit kalır)
ACTIONABLE_FEATURES = [
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "BUREAU_ACTIVE_DEBT_SUM",
    "BUREAU_OVERDUE_SUM",
    "CC_BALANCE_MEAN",
    "AMT_INCOME_TOTAL",
]


@lru_cache(maxsize=2)
def _get_dice_explainer_cached(
    models_dir_str: str,
    processed_dir_str: str,
    _mtime: float,
) -> tuple[dice_ml.Dice, Any, dict[str, Any]]:
    pipeline, metadata = load_pipeline_and_metadata(models_dir_str)
    ref_path = Path(processed_dir_str) / "dice_reference.parquet"
    ref_df = pd.read_parquet(ref_path)
    ref_df = ref_df[ALL_MODEL_FEATURES + ["TARGET"]].copy()

    # XGBoost pipeline için NaN içermeyen temiz referans alt kümesi
    for col in NUMERIC_FEATURES:
        ref_df[col] = ref_df[col].fillna(ref_df[col].median())

    d = dice_ml.Data(
        dataframe=ref_df,
        continuous_features=NUMERIC_FEATURES,
        outcome_name="TARGET",
    )
    m = dice_ml.Model(model=pipeline, backend="sklearn")
    exp = dice_ml.Dice(d, m, method="random")
    return exp, pipeline, metadata


def _get_dice_explainer(
    models_dir: str | Path = DEFAULT_MODELS_DIR,
    processed_dir: str | Path = DEFAULT_PROCESSED_DIR,
) -> tuple[dice_ml.Dice, Any, dict[str, Any]]:
    return _get_dice_explainer_cached(
        str(models_dir), str(processed_dir), get_model_mtime(models_dir)
    )


def generate_counterfactual_scenarios(
    model_df: pd.DataFrame,
    total_cfs: int = 8,
    models_dir: str | Path = DEFAULT_MODELS_DIR,
    processed_dir: str | Path = DEFAULT_PROCESSED_DIR,
) -> dict[str, Any]:
    """
    Sabit değişkenleri koruyarak uygulanabilir alternatif senaryolar üretir.
    Her senaryoda türetilmiş finansal oranlar tutarlı biçimde yeniden hesaplanır ve modelde doğrulanır.
    """
    target_cfs = max(int(total_cfs), 6)
    exp, pipeline, metadata = _get_dice_explainer(str(models_dir), str(processed_dir))
    query_df = model_df[ALL_MODEL_FEATURES].copy()
    current_prob = float(pipeline.predict_proba(query_df)[0, 1])
    current_score, current_grade, current_label, _ = probability_to_grade_and_score(
        current_prob, metadata.get("risk_cutoffs")
    )

    row = query_df.iloc[0].to_dict()
    permitted_range = _build_realistic_bounds(row)
    low_max = float(metadata.get("risk_cutoffs", {}).get("low_max_prob", 0.185))
    already_optimal = current_prob <= low_max * 0.60

    scenarios: list[dict[str, Any]] = []
    if current_prob >= 0.50:
        try:
            cf_result = exp.generate_counterfactuals(
                query_df,
                total_CFs=max(target_cfs * 3, 10),
                desired_class=0,
                features_to_vary=ACTIONABLE_FEATURES,
                permitted_range=permitted_range,
                random_seed=42,
            )
            cf_df = cf_result.cf_examples_list[0].final_cfs_df
            if cf_df is not None and not cf_df.empty:
                for _, cf_row in cf_df.iterrows():
                    recalculated = _reconcile_derived_ratios(row, cf_row.to_dict())
                    cand_df = pd.DataFrame([recalculated])[ALL_MODEL_FEATURES]
                    new_prob = float(pipeline.predict_proba(cand_df)[0, 1])
                    if new_prob < current_prob - 0.015:
                        card = _format_scenario_card(
                            len(scenarios) + 1,
                            row,
                            recalculated,
                            current_prob,
                            new_prob,
                            metadata,
                        )
                        if card["changes"]:
                            scenarios.append(card)
        except Exception:
            pass

    # Gerçekçi finansal iyileştirme senaryoları ile tamamla ve doğrula
    guided = _build_guided_feasible_scenarios(row, pipeline, metadata, current_prob, min_count=target_cfs)
    existing_keys = {tuple((c["feature"], c["new_raw"]) for c in s["changes"]) for s in scenarios}
    for item in guided:
        key = tuple((c["feature"], c["new_raw"]) for c in item["changes"])
        if key not in existing_keys and len(scenarios) < target_cfs:
            item["id"] = len(scenarios) + 1
            scenarios.append(item)
            existing_keys.add(key)

    # En yüksek ulaşılabilir skoru veren en iyi senaryoyu tüm profiller için hesapla
    best_scenario = _build_best_achievable_scenario(
        row, pipeline, metadata, current_prob, fallback_candidates=scenarios
    )
    if best_scenario is not None:
        scenarios = [s for s in scenarios if s.get("category") != "En İyi Hedef"]
        scenarios.insert(0, best_scenario)

    scenarios.sort(key=lambda x: (0 if x.get("category") == "En İyi Hedef" else 1, x["new_probability"]))
    final_scenarios = scenarios[:target_cfs]
    for idx, sc in enumerate(final_scenarios, start=1):
        sc["id"] = idx

    result: dict[str, Any] = {
        "already_optimal": already_optimal,
        "interest_included": True,
        "current_probability": round(current_prob, 4),
        "current_score": current_score,
        "current_grade": current_grade,
        "current_label": current_label,
        "best_scenario": best_scenario,
        "immutable_note_tr": (
            "Yaş, eğitim durumu, geçmiş gecikme kayıtları ve önceki red oranları sabit tutulmuştur."
        ),
        "scenarios": final_scenarios,
    }
    if already_optimal:
        result["message_tr"] = (
            "Mevcut profiliniz halihazırda en düşük risk sınıfında (A+); "
            "aşağıdaki senaryolar güvenlik marjınızı ve taksit rahatlığınızı daha da güçlendirmek için sunulmaktadır."
        )
    return result


def _build_realistic_bounds(row: dict[str, Any]) -> dict[str, list[float]]:
    income = max(float(row["AMT_INCOME_TOTAL"]), 12000.0)
    credit = max(float(row["AMT_CREDIT"]), 10000.0)
    annuity = max(float(row["AMT_ANNUITY"]), 1000.0)
    debt = max(float(row["BUREAU_ACTIVE_DEBT_SUM"]), 0.0)
    overdue = max(float(row["BUREAU_OVERDUE_SUM"]), 0.0)
    cc_bal = max(float(row["CC_BALANCE_MEAN"]), 0.0)

    return {
        "AMT_CREDIT": [round(max(credit * 0.35, 10000.0), 0), round(credit, 0)],
        "AMT_ANNUITY": [round(max(annuity * 0.40, 500.0), 0), round(annuity * 1.15, 0)],
        "BUREAU_ACTIVE_DEBT_SUM": [0.0, round(max(debt, 1000.0), 0)],
        "BUREAU_OVERDUE_SUM": [0.0, round(max(overdue, 100.0), 0)],
        "CC_BALANCE_MEAN": [0.0, round(max(cc_bal, 1000.0), 0)],
        "AMT_INCOME_TOTAL": [round(income, 0), round(income * 1.45, 0)],
    }


def _reconcile_derived_ratios(orig: dict[str, Any], cand: dict[str, Any]) -> dict[str, Any]:
    """Değişen finansal tutarlar sonrası oran değişkenlerini tutarlı biçimde yeniden hesaplar."""
    merged = dict(orig)
    for feat in ACTIONABLE_FEATURES:
        if feat in cand and pd.notna(cand[feat]):
            merged[feat] = float(cand[feat])

    income = max(float(merged["AMT_INCOME_TOTAL"]), 1.0)
    credit = max(float(merged["AMT_CREDIT"]), 1.0)
    annuity = max(float(merged["AMT_ANNUITY"]), 1.0)
    debt = max(float(merged["BUREAU_ACTIVE_DEBT_SUM"]), 0.0)
    cc_limit = max(float(merged["CC_LIMIT_MEAN"]), 0.0)
    cc_bal = max(float(merged["CC_BALANCE_MEAN"]), 0.0)

    merged["CREDIT_INCOME_PERCENT"] = float(np.clip(credit / income, 0.0, 40.0))
    merged["ANNUITY_INCOME_PERCENT"] = float(np.clip((annuity * 12.0) / income, 0.0, 10.0))
    merged["CREDIT_TERM_MONTHS"] = float(np.clip(credit / annuity, 1.0, 120.0))
    merged["DEBT_TO_INCOME_RATIO"] = float(np.clip(debt / income, 0.0, 50.0))
    merged["CC_UTILIZATION_RATIO"] = (
        float(np.clip(cc_bal / cc_limit, 0.0, 2.0)) if cc_limit > 0 else 0.0
    )
    return merged


def _build_guided_feasible_scenarios(
    orig: dict[str, Any],
    pipeline: Any,
    metadata: dict[str, Any],
    current_prob: float,
    min_count: int = 8,
) -> list[dict[str, Any]]:
    """Kullanıcı profiline göre gerçekçi tekli ve birleşik iyileştirme senaryolarını modelde test eder."""
    credit = max(float(orig["AMT_CREDIT"]), 5000.0)
    annuity = max(float(orig["AMT_ANNUITY"]), 350.0)
    debt = max(float(orig["BUREAU_ACTIVE_DEBT_SUM"]), 0.0)
    overdue = max(float(orig["BUREAU_OVERDUE_SUM"]), 0.0)
    cc_bal = max(float(orig["CC_BALANCE_MEAN"]), 0.0)
    income = max(float(orig["AMT_INCOME_TOTAL"]), 5000.0)

    def _r_step(val: float, floor: float) -> float:
        bounded = max(val, floor)
        return round(bounded, -2 if bounded >= 5000.0 else -1)

    def _inst(amount: float, months: int) -> float:
        ann, _ = estimate_turkish_loan_installment(amount, months)
        return round(ann, 0)

    c_80 = _r_step(credit * 0.80, 5000.0)
    c_75 = _r_step(credit * 0.75, 5000.0)
    c_70 = _r_step(credit * 0.70, 5000.0)
    c_65 = _r_step(credit * 0.65, 5000.0)
    c_60 = _r_step(credit * 0.60, 5000.0)
    c_50 = _r_step(credit * 0.50, 5000.0)

    proposals: list[tuple[str, dict[str, float]]] = [
        (
            "Aynı Kredi Tutarı İçin Vadeyi 36 Aya Yayarak Aylık Taksiti Düşürme",
            {"AMT_ANNUITY": _inst(credit, 36)},
        ),
        (
            "Aynı Kredi Tutarı İçin Vadeyi 24 Aya Çıkarıp Taksit Yükünü Azaltma",
            {"AMT_ANNUITY": _inst(credit, 24)},
        ),
        (
            "Aynı Kredi Tutarı İçin Vadeyi 18 Aya Uzatma",
            {"AMT_ANNUITY": _inst(credit, 18)},
        ),
        (
            "Kredi Tutarını %20 Azaltıp 24 Ay Vadeyle Ödeme",
            {"AMT_CREDIT": c_80, "AMT_ANNUITY": _inst(c_80, 24)},
        ),
        (
            "Kredi Tutarını %30 Azaltıp 24 Ay Vadeyle Ödeme",
            {"AMT_CREDIT": c_70, "AMT_ANNUITY": _inst(c_70, 24)},
        ),
        (
            "Kredi Tutarını %40 Azaltıp 36 Ay Vadeyle En Düşük Taksite İnme",
            {"AMT_CREDIT": c_60, "AMT_ANNUITY": _inst(c_60, 36)},
        ),
        (
            "Kredi Tutarını %50 Azaltıp 24 Ay Vadeyle Ödeme",
            {"AMT_CREDIT": c_50, "AMT_ANNUITY": _inst(c_50, 24)},
        ),
        (
            "Aylık Belgelenebilir Geliri %20 Artırma",
            {"AMT_INCOME_TOTAL": _r_step(income * 1.20, 6000.0)},
        ),
        (
            "Aylık Geliri %35 Artırma (Ek Gelir / Ortak Başvuru)",
            {"AMT_INCOME_TOTAL": _r_step(income * 1.35, 6000.0)},
        ),
        (
            "Aylık Geliri %25 Artırma ve 24 Ay Vade ile Taksiti Hafifletme",
            {
                "AMT_INCOME_TOTAL": _r_step(income * 1.25, 6000.0),
                "AMT_ANNUITY": min(_inst(credit, 24), round(annuity * 0.85, 0)),
            },
        ),
        (
            "Kredi Tutarını %25 Düşürme + Aylık Geliri %25 Artırma",
            {
                "AMT_CREDIT": c_75,
                "AMT_ANNUITY": _inst(c_75, 24),
                "AMT_INCOME_TOTAL": _r_step(income * 1.25, 6000.0),
            },
        ),
        (
            "Kredi Tutarını %35 Düşürme + 36 Ay Vade + Kredi Kartı Borcunu Sıfırlama",
            {
                "AMT_CREDIT": c_65,
                "AMT_ANNUITY": _inst(c_65, 36),
                "CC_BALANCE_MEAN": 0.0,
            },
        ),
        (
            "Gecikmiş Borcu Kapatma ve Kredi Kartı Borcunu %75 Azaltma",
            {
                "BUREAU_OVERDUE_SUM": 0.0,
                "CC_BALANCE_MEAN": _r_step(cc_bal * 0.25, 0.0),
            },
        ),
        (
            "Kredi Kartı Borcunu Tamamen Sıfırlama (%0 Limit Kullanımı)",
            {"CC_BALANCE_MEAN": 0.0},
        ),
        (
            "Mevcut Kredi ve Kredi Kartı Borcunu %50 Azaltma",
            {
                "BUREAU_ACTIVE_DEBT_SUM": _r_step(debt * 0.50, 0.0),
                "CC_BALANCE_MEAN": _r_step(cc_bal * 0.50, 0.0),
            },
        ),
        (
            "Tüm Mevcut Borçları Kapatma ve Aylık Geliri %20 Artırma",
            {
                "BUREAU_ACTIVE_DEBT_SUM": 0.0,
                "BUREAU_OVERDUE_SUM": 0.0,
                "CC_BALANCE_MEAN": 0.0,
                "AMT_INCOME_TOTAL": _r_step(income * 1.20, 6000.0),
            },
        ),
        (
            "Kapsamlı İyileştirme: Borçları Yarıya İndirme + Kredi %35 Düşüş + %25 Gelir Artışı",
            {
                "AMT_CREDIT": c_65,
                "AMT_ANNUITY": _inst(c_65, 36),
                "BUREAU_OVERDUE_SUM": 0.0,
                "CC_BALANCE_MEAN": 0.0,
                "BUREAU_ACTIVE_DEBT_SUM": _r_step(debt * 0.50, 0.0),
                "AMT_INCOME_TOTAL": _r_step(income * 1.25, 6000.0),
            },
        ),
    ]
    if overdue > 0:
        proposals.insert(
            0,
            ("Vadesi Geçmiş Borcu Tamamen Kapatma", {"BUREAU_OVERDUE_SUM": 0.0}),
        )

    cand_rows = [_reconcile_derived_ratios(orig, delta_map) for _, delta_map in proposals]
    cand_matrix = pd.DataFrame(cand_rows)[ALL_MODEL_FEATURES]
    probs = pipeline.predict_proba(cand_matrix)[:, 1]

    strict_results: list[dict[str, Any]] = []
    prudent_results: list[dict[str, Any]] = []
    seen_changes: set[tuple[tuple[str, float], ...]] = set()

    for (title, _), recalculated, new_prob_raw in zip(proposals, cand_rows, probs):
        new_prob = float(new_prob_raw)
        card = _format_scenario_card(
            len(strict_results) + 1, orig, recalculated, current_prob, new_prob, metadata
        )
        if not card["changes"]:
            continue
        change_sig = tuple((c["feature"], c["new_raw"]) for c in card["changes"])
        if change_sig in seen_changes:
            continue
        seen_changes.add(change_sig)
        card["title"] = title
        if new_prob < current_prob - 0.0005:
            strict_results.append(card)
        elif new_prob <= current_prob + 0.002:
            prudent_results.append(card)

    strict_results.sort(key=lambda x: x["new_probability"])
    if len(strict_results) < min_count:
        prudent_results.sort(key=lambda x: x["new_probability"])
        strict_results.extend(prudent_results[: (min_count - len(strict_results))])
    return strict_results


def _build_best_achievable_scenario(
    orig: dict[str, Any],
    pipeline: Any,
    metadata: dict[str, Any],
    current_prob: float,
    fallback_candidates: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """
    Sabit değişkenleri koruyarak gerçekçi eylem sınırları içinde XGBoost modelinde
    en düşük risk / en yüksek kredi notunu veren optimum senaryoyu arar.
    """
    orig_credit = max(float(orig["AMT_CREDIT"]), 5000.0)
    orig_income = max(float(orig["AMT_INCOME_TOTAL"]), 5000.0)
    orig_debt = max(float(orig["BUREAU_ACTIVE_DEBT_SUM"]), 0.0)
    orig_cc = max(float(orig["CC_BALANCE_MEAN"]), 0.0)

    debt_mults = (0.0, 0.25, 0.50) if orig_debt > 0 else (0.0,)
    cc_mults = (0.0, 0.25) if orig_cc > 0 else (0.0,)

    candidates_df_rows: list[dict[str, Any]] = []
    for c_mult in (0.25, 0.40, 0.55, 0.70, 0.85, 1.00):
        new_credit = round(max(orig_credit * c_mult, 5000.0), -2)
        for term in (12, 18, 24, 36):
            est_ann, _ = estimate_turkish_loan_installment(new_credit, term)
            new_annuity = round(est_ann, 0)
            for inc_mult in (1.0, 1.15, 1.30, 1.50, 1.75):
                new_inc = round(orig_income * inc_mult, -2)
                for debt_mult in debt_mults:
                    for cc_mult in cc_mults:
                        cand = _reconcile_derived_ratios(
                            orig,
                            {
                                "AMT_CREDIT": new_credit,
                                "AMT_ANNUITY": new_annuity,
                                "BUREAU_ACTIVE_DEBT_SUM": round(orig_debt * debt_mult, -2),
                                "BUREAU_OVERDUE_SUM": 0.0,
                                "CC_BALANCE_MEAN": round(orig_cc * cc_mult, -2),
                                "AMT_INCOME_TOTAL": new_inc,
                            },
                        )
                        if any(abs(float(cand[f]) - float(orig[f])) >= 100.0 for f in ACTIONABLE_FEATURES):
                            candidates_df_rows.append(cand)

    best_card: dict[str, Any] | None = None
    best_prob = current_prob

    if candidates_df_rows:
        cand_matrix = pd.DataFrame(candidates_df_rows)[ALL_MODEL_FEATURES]
        probs = pipeline.predict_proba(cand_matrix)[:, 1]
        best_idx = int(np.argmin(probs))
        grid_prob = float(probs[best_idx])
        if grid_prob < current_prob - 0.0005 or fallback_candidates is None:
            best_row = candidates_df_rows[best_idx]
            best_prob = grid_prob
            best_card = _format_scenario_card(
                idx=1,
                orig=orig,
                cand=best_row,
                old_prob=current_prob,
                new_prob=grid_prob,
                metadata=metadata,
            )

    if fallback_candidates:
        best_fallback = min(fallback_candidates, key=lambda x: x["new_probability"])
        if best_card is None or float(best_fallback["new_probability"]) < best_prob:
            best_card = dict(best_fallback)
            best_prob = float(best_fallback["new_probability"])

    if best_card is None:
        return None

    best_card["id"] = 1
    best_card["category"] = "En İyi Hedef"
    best_card["title"] = f"En Yüksek Ulaşılabilir Skor Hedefi ({best_card['old_grade']} → {best_card['new_grade']})"
    best_card["summary_tr"] = (
        f"Sabit geçmiş kayıtların korunarak uygulanabilir iyileştirmelerle ulaşılan en iyi sonuç: "
        f"risk %{current_prob*100:.1f} seviyesinden %{best_prob*100:.1f} seviyesine "
        f"(Puan: {best_card['old_score']} → {best_card['new_score']}, Not: {best_card['old_grade']} → {best_card['new_grade']}) ulaşıyor."
    )
    return best_card


def evaluate_custom_scenario(
    base_user_input: dict[str, Any],
    custom_overrides: dict[str, Any],
    scenario_title: str = "Kendi Özel Senaryon",
    models_dir: str | Path = DEFAULT_MODELS_DIR,
) -> dict[str, Any]:
    """
    Sabit demografik ve geçmiş ödeme kayıtlarını koruyarak kullanıcının kendi belirlediği
    eylem değişkenleri üzerinde XGBoost modeliyle canlı karşı olgusal simülasyon çalıştırır.
    """
    pipeline, metadata = load_pipeline_and_metadata(str(models_dir))

    orig_df = user_input_to_model_df(base_user_input)
    orig_row = orig_df.iloc[0].to_dict()
    old_prob = float(pipeline.predict_proba(orig_df)[0, 1])

    merged_input = dict(base_user_input)
    allowed_keys = {
        "credit_amount",
        "credit_term_months",
        "existing_debt_total",
        "credit_card_balance",
        "overdue_debt_amount",
        "monthly_income",
    }
    for k in allowed_keys:
        if k in custom_overrides:
            merged_input[k] = custom_overrides[k]

    cand_df = user_input_to_model_df(merged_input)
    cand_row = cand_df.iloc[0].to_dict()
    new_prob = float(pipeline.predict_proba(cand_df)[0, 1])

    card = _format_scenario_card(
        idx=99,
        orig=orig_row,
        cand=cand_row,
        old_prob=old_prob,
        new_prob=new_prob,
        metadata=metadata,
    )
    card["title"] = scenario_title.strip() or "Kendi Özel Senaryon"
    card["category"] = "Özel Simülasyon"
    card["custom_input"] = merged_input
    if new_prob > old_prob + 0.002:
        card["summary_tr"] = (
            f"Dikkat: Bu değişikliklerle tahmini risk %{old_prob*100:.1f} seviyesinden %{new_prob*100:.1f} seviyesine "
            f"({card['old_grade']} → {card['new_grade']}) yükseliyor."
        )
    elif abs(new_prob - old_prob) <= 0.002:
        card["summary_tr"] = (
            f"Bu senaryoda tahmini riskiniz yaklaşık %{new_prob*100:.1f} ({card['new_grade']}) düzeyinde sabit kalıyor."
        )
    return card


def _infer_contract_term_months(amount: float, annuity: float) -> tuple[int, float]:
    """Faiz, KKDF (%15) ve BSMV (%15) dahil taksit formülünden en yakın sözleşme vadesini (ay) ve faiz oranını bulur."""
    best_term = 12
    best_rate = 3.49
    best_diff = float("inf")
    for t in range(3, 37):
        est_ann, r_nom = estimate_turkish_loan_installment(amount, t)
        diff = abs(est_ann - annuity)
        if diff < best_diff:
            best_diff = diff
            best_term = t
            best_rate = r_nom
    return best_term, best_rate


def _build_action_steps_tr(orig: dict[str, Any], cand: dict[str, Any]) -> list[str]:
    """Mevcut profil ile alternatif senaryo arasındaki farklardan adım adım Türkçe eylem planı üretir."""
    fmt_try = lambda v: f"₺{v:,.0f}".replace(",", ".")
    old_credit = float(orig["AMT_CREDIT"])
    new_credit = float(cand["AMT_CREDIT"])
    old_ann = float(orig["AMT_ANNUITY"])
    new_ann = float(cand["AMT_ANNUITY"])
    old_term, _ = _infer_contract_term_months(old_credit, old_ann)
    new_term, new_rate = _infer_contract_term_months(new_credit, new_ann)
    old_debt = float(orig["BUREAU_ACTIVE_DEBT_SUM"])
    new_debt = float(cand["BUREAU_ACTIVE_DEBT_SUM"])
    old_over = float(orig["BUREAU_OVERDUE_SUM"])
    new_over = float(cand["BUREAU_OVERDUE_SUM"])
    old_cc = float(orig["CC_BALANCE_MEAN"])
    new_cc = float(cand["CC_BALANCE_MEAN"])
    old_inc = float(orig["AMT_INCOME_TOTAL"])
    new_inc = float(cand["AMT_INCOME_TOTAL"])

    steps: list[str] = []
    if new_credit < old_credit - 100.0:
        steps.append(
            f"Talep ettiğiniz kredi tutarını {fmt_try(old_credit)} yerine {fmt_try(new_credit)} olarak güncelleyin."
        )
    if new_ann < old_ann - 50.0:
        if new_term > old_term + 1:
            steps.append(
                f"Kredi vadesini yaklaşık {old_term} aydan {new_term} aya uzatarak aylık taksiti "
                f"(%{new_rate:.2f} faiz + KKDF + BSMV dahil) {fmt_try(old_ann)} yerine {fmt_try(new_ann)} seviyesine düşürün."
            )
        else:
            steps.append(
                f"{new_term} ay vade ile (%{new_rate:.2f} faiz + KKDF + BSMV dahil) aylık taksit yükünüzü "
                f"{fmt_try(old_ann)} seviyesinden {fmt_try(new_ann)} seviyesine indirin."
            )
    if old_over > 100.0 and new_over < old_over - 100.0:
        if new_over < 100.0:
            steps.append(
                f"Başvuru öncesinde {fmt_try(old_over)} tutarındaki vadesi geçmiş borcunuzu tamamen kapatın."
            )
        else:
            steps.append(
                f"Vadesi geçmiş borcunuzu {fmt_try(old_over)} seviyesinden {fmt_try(new_over)} seviyesine düşürün."
            )
    if old_cc > 100.0 and new_cc < old_cc - 100.0:
        if new_cc < 100.0:
            steps.append(
                f"Güncel {fmt_try(old_cc)} tutarındaki kredi kartı borcunuzu tamamen sıfırlayın."
            )
        else:
            steps.append(
                f"Kredi kartı borcunuzu {fmt_try(old_cc)} seviyesinden {fmt_try(new_cc)} seviyesine indirin."
            )
    if old_debt > 100.0 and new_debt < old_debt - 100.0:
        if new_debt < 100.0:
            steps.append(
                f"Mevcut {fmt_try(old_debt)} tutarındaki aktif kredi borcunuzu kapatın."
            )
        else:
            steps.append(
                f"Mevcut aktif kredi borcunuzu {fmt_try(old_debt)} seviyesinden {fmt_try(new_debt)} seviyesine azaltın."
            )
    if new_inc > old_inc + 100.0:
        steps.append(
            f"Belgelenebilir aylık net gelirinizi {fmt_try(old_inc / 12.0)} seviyesinden "
            f"{fmt_try(new_inc / 12.0)} seviyesine çıkarın (ek gelir belgesi veya ortak başvuru ile)."
        )
    return steps


def _format_scenario_card(
    idx: int,
    orig: dict[str, Any],
    cand: dict[str, Any],
    old_prob: float,
    new_prob: float,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    new_score, new_grade, new_label, _ = probability_to_grade_and_score(
        new_prob, metadata.get("risk_cutoffs")
    )
    old_score, old_grade, _, _ = probability_to_grade_and_score(
        old_prob, metadata.get("risk_cutoffs")
    )
    changes: list[dict[str, Any]] = []
    for feat in ACTIONABLE_FEATURES:
        old_v = float(orig[feat])
        new_v = float(cand[feat])
        if abs(new_v - old_v) >= 100.0:
            changes.append(
                {
                    "feature": feat,
                    "label_tr": FEATURE_LABELS_TR.get(feat, feat),
                    "old_raw": round(old_v, 0),
                    "new_raw": round(new_v, 0),
                    "old_fmt": f"₺{old_v:,.0f}".replace(",", "."),
                    "new_fmt": f"₺{new_v:,.0f}".replace(",", "."),
                    "delta_pct": round(((new_v - old_v) / max(old_v, 1.0)) * 100.0, 1),
                }
            )
    delta_pp = round((old_prob - new_prob) * 100.0, 1)
    category = (
        "Kredi Tutarı"
        if any(c["feature"] == "AMT_CREDIT" for c in changes)
        else ("Kart & Borç" if any(c["feature"] in ("CC_BALANCE_MEAN", "BUREAU_ACTIVE_DEBT_SUM") for c in changes) else "Gelir & Vade")
    )
    action_steps = _build_action_steps_tr(orig, cand)
    return {
        "id": idx,
        "title": f"Alternatif Senaryo {idx}",
        "category": category,
        "old_probability_pct": round(old_prob * 100.0, 1),
        "new_probability": round(new_prob, 4),
        "new_probability_pct": round(new_prob * 100.0, 1),
        "risk_reduction_pp": delta_pp,
        "old_score": old_score,
        "new_score": new_score,
        "old_grade": old_grade,
        "new_grade": new_grade,
        "new_label": new_label,
        "changes": changes,
        "action_steps_tr": action_steps,
        "summary_tr": (
            f"Bu değişikliklerle tahmini risk %{old_prob*100:.1f} seviyesinden %{new_prob*100:.1f} seviyesine "
            f"(not: {old_grade} → {new_grade}) geriliyor."
        ),
    }
