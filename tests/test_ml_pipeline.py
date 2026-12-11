"""XGBoost, SHAP, DiCE ve PDF raporlama uçtan uca entegrasyon testleri."""

from __future__ import annotations

from app.components.pdf_exporter import generate_credit_report_pdf
from src.dice_explainer import evaluate_custom_scenario, generate_counterfactual_scenarios
from src.feature_engineering import ALL_MODEL_FEATURES, user_input_to_model_df
from src.prediction import predict_from_model_df, predict_from_user_input
from src.shap_explainer import compute_global_shap_importance, explain_single_prediction

TEST_PROFILES = {
    "low_risk": {
        "education_type": "Lisans",
        "occupation_type": "Mühendis / Bilişim Uzmanı",
        "employment_status": "Çalışıyorum",
        "years_employed": 9.0,
        "family_status": "Evli",
        "cnt_children": 1,
        "age_years": 38,
        "monthly_income": 75000.0,
        "housing_type": "Kendi evim",
        "own_car": "Aracım var",
        "contract_type": "Nakit Kredi",
        "credit_amount": 180000.0,
        "credit_term_months": 24,
        "existing_debt_total": 40000.0,
        "active_loan_count": 1,
        "closed_loan_count": 3,
        "credit_card_limit": 120000.0,
        "credit_card_balance": 12000.0,
        "late_payment_pct": 0.0,
        "avg_delay_days": 0.0,
        "overdue_debt_amount": 0.0,
        "payment_completion_pct": 100.0,
        "dpd_months_count": 0,
        "previous_app_count": 3,
        "previous_refused_count": 0,
    },
    "medium_risk": {
        "education_type": "Lisans",
        "occupation_type": "Satış / Pazarlama",
        "employment_status": "Çalışıyorum",
        "years_employed": 3.5,
        "family_status": "Bekar",
        "cnt_children": 0,
        "age_years": 29,
        "monthly_income": 38000.0,
        "housing_type": "Kira",
        "own_car": "Aracım yok",
        "contract_type": "Nakit Kredi",
        "credit_amount": 260000.0,
        "credit_term_months": 12,
        "existing_debt_total": 140000.0,
        "active_loan_count": 2,
        "closed_loan_count": 1,
        "credit_card_limit": 65000.0,
        "credit_card_balance": 36000.0,
        "late_payment_pct": 8.0,
        "avg_delay_days": 4.0,
        "overdue_debt_amount": 0.0,
        "payment_completion_pct": 96.0,
        "dpd_months_count": 1,
        "previous_app_count": 4,
        "previous_refused_count": 1,
    },
    "high_risk": {
        "education_type": "Lise",
        "occupation_type": "İşçi / Tekniker",
        "employment_status": "Çalışıyorum",
        "years_employed": 1.0,
        "family_status": "Bekar",
        "cnt_children": 2,
        "age_years": 24,
        "monthly_income": 22000.0,
        "housing_type": "Kira",
        "own_car": "Aracım yok",
        "contract_type": "Nakit Kredi",
        "credit_amount": 320000.0,
        "credit_term_months": 12,
        "existing_debt_total": 240000.0,
        "active_loan_count": 4,
        "closed_loan_count": 0,
        "credit_card_limit": 50000.0,
        "credit_card_balance": 46000.0,
        "late_payment_pct": 28.0,
        "avg_delay_days": 16.0,
        "overdue_debt_amount": 18000.0,
        "payment_completion_pct": 82.0,
        "dpd_months_count": 5,
        "previous_app_count": 6,
        "previous_refused_count": 3,
    },
}


def test_user_input_mapping_columns_and_no_nan() -> None:
    df = user_input_to_model_df(TEST_PROFILES["medium_risk"])
    assert list(df.columns) == ALL_MODEL_FEATURES
    assert df.isna().sum().sum() == 0


def test_xgboost_risk_ordering_on_profiles() -> None:
    p_low = predict_from_user_input(TEST_PROFILES["low_risk"])
    p_med = predict_from_user_input(TEST_PROFILES["medium_risk"])
    p_high = predict_from_user_input(TEST_PROFILES["high_risk"])

    assert p_low["default_probability"] < p_med["default_probability"] < p_high["default_probability"]
    assert p_low["risk_label"] == "Düşük Risk"
    assert p_high["risk_label"] == "Yüksek Risk"


def test_shap_local_and_global_outputs() -> None:
    global_imp = compute_global_shap_importance(sample_size=200)
    assert len(global_imp) == len(ALL_MODEL_FEATURES)
    assert global_imp[0]["mean_abs_shap"] > 0

    df = user_input_to_model_df(TEST_PROFILES["high_risk"])
    shap_res = explain_single_prediction(df)
    assert len(shap_res["contributions"]) == len(ALL_MODEL_FEATURES)
    assert len(shap_res["domain_cards"]) == 4
    assert all(card["summary_tr"] for card in shap_res["domain_cards"])


def test_dice_scenarios_lower_risk_and_preserve_immutable() -> None:
    edge_profiles = {
        **TEST_PROFILES,
        "small_zero_debt": {
            **TEST_PROFILES["low_risk"],
            "education_type": "Lise",
            "occupation_type": "Diğer / Serbest",
            "years_employed": 2.0,
            "age_years": 25,
            "monthly_income": 28000.0,
            "housing_type": "Aile Yanı",
            "own_car": "Aracım yok",
            "credit_amount": 35000.0,
            "credit_term_months": 6,
            "existing_debt_total": 0.0,
            "active_loan_count": 0,
            "credit_card_limit": 0.0,
            "credit_card_balance": 0.0,
        },
        "retired_profile": {
            **TEST_PROFILES["medium_risk"],
            "employment_status": "Emekli",
            "years_employed": 0.0,
            "age_years": 63,
            "monthly_income": 26000.0,
            "credit_amount": 180000.0,
            "credit_term_months": 12,
        },
    }
    for name, prof in edge_profiles.items():
        df = user_input_to_model_df(prof)
        dice_res = generate_counterfactual_scenarios(df, total_cfs=8)
        scenarios = dice_res["scenarios"]
        assert len(scenarios) >= 6, f"{name}: only {len(scenarios)} scenarios"
        best = dice_res.get("best_scenario")
        assert best is not None, f"{name}: missing best_scenario"
        assert best.get("action_steps_tr"), f"{name}: missing action_steps_tr"
        assert best["new_score"] >= best["old_score"]
        assert best["new_probability_pct"] < best["old_probability_pct"]
        for sc in scenarios:
            assert sc["new_probability_pct"] <= sc["old_probability_pct"] + 0.2
            changed_feats = {ch["feature"] for ch in sc["changes"]}
            assert "AGE_YEARS" not in changed_feats
            assert "INST_LATE_PAYMENT_RATIO" not in changed_feats
            assert "PREV_REFUSED_RATIO" not in changed_feats


def test_custom_scenario_simulator_runs_real_model() -> None:
    base = TEST_PROFILES["high_risk"]
    res = evaluate_custom_scenario(
        base_user_input=base,
        custom_overrides={
            "credit_amount": 120000.0,
            "credit_card_balance": 0.0,
            "overdue_debt_amount": 0.0,
            "existing_debt_total": 50000.0,
        },
        scenario_title="Test Özel Senaryo",
    )
    assert res["category"] == "Özel Simülasyon"
    assert res["new_probability_pct"] < res["old_probability_pct"]
    assert len(res["changes"]) >= 3

    zero_cc = evaluate_custom_scenario(
        base_user_input=TEST_PROFILES["medium_risk"],
        custom_overrides={"credit_card_balance": 0.0},
        scenario_title="Kart Borcu Sıfırlama",
    )
    assert zero_cc["new_score"] >= zero_cc["old_score"]
    assert zero_cc["new_probability_pct"] <= zero_cc["old_probability_pct"]


def test_pdf_report_generation() -> None:
    inp = TEST_PROFILES["medium_risk"]
    df = user_input_to_model_df(inp)
    pred = predict_from_model_df(df)
    sh = explain_single_prediction(df)
    dc = generate_counterfactual_scenarios(df, total_cfs=2)

    pdf_bytes = generate_credit_report_pdf(
        user_name="Test Kullanıcı",
        date_str="2026-12-11",
        prediction=pred,
        shap_result=sh,
        dice_result=dc,
        user_input=inp,
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1500
