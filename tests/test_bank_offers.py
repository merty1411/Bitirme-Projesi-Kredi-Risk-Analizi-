"""Gerçek banka kredi teklifleri modülü ve Streamlit uçtan uca AppTest testleri."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from app import auth
from database import db as db_mod
from database import repository as repo
from src.bank_offers import (
    calculate_consumer_loan,
    get_bddk_max_term_months,
    load_bank_catalog,
    match_bank_offers,
)

APP_MAIN = Path(__file__).resolve().parents[1] / "app" / "main.py"


def test_bddk_term_limits() -> None:
    assert get_bddk_max_term_months(100000) == 36
    assert get_bddk_max_term_months(125000) == 36
    assert get_bddk_max_term_months(200000) == 24
    assert get_bddk_max_term_months(300000) == 12


def test_turkish_consumer_loan_math_with_kkdf_bsmv_and_fees() -> None:
    enpara = calculate_consumer_loan(100000, 12, 3.59, allocation_fee_rate=0.0)
    std_bank = calculate_consumer_loan(100000, 12, 3.59, allocation_fee_rate=0.005)
    assert enpara.allocation_fee_total == 0.0
    assert std_bank.allocation_fee_base == 500.0
    assert std_bank.allocation_fee_bsmv == 75.0
    assert std_bank.allocation_fee_total == 575.0
    assert round(std_bank.total_repayment - enpara.total_repayment, 2) == 575.0


def test_bank_catalog_transparency_and_matching() -> None:
    catalog = load_bank_catalog()
    assert catalog["last_updated"]
    for offer in catalog["offers"]:
        assert offer["official_url"].startswith("https://")
        assert offer["api_pre_approval_supported"] is False
        assert offer["is_demo"] is False

    res = match_bank_offers(
        user_input={
            "credit_amount": 300000,
            "credit_term_months": 24,
            "monthly_income": 70000,
            "existing_debt_total": 30000,
            "credit_card_balance": 5000,
        },
        prediction={"risk_label": "Düşük Risk", "grade": "A", "default_probability_pct": 9.5},
    )
    assert res["term_adjusted_by_bddk"] is True
    assert res["effective_term"] == 12
    assert len(res["offers"]) >= 4

    # Tutar ve vade değiştiğinde faiz kademesinin canlı güncellenmesi
    low_tier = match_bank_offers(
        user_input={"credit_amount": 80000, "credit_term_months": 12, "monthly_income": 45000},
        prediction=None,
    )
    mid_tier = match_bank_offers(
        user_input={"credit_amount": 190000, "credit_term_months": 24, "monthly_income": 45000},
        prediction=None,
    )
    qnb_low = next(o for o in low_tier["offers"] if o["offer_id"] == "qnb_yeni_musteri")
    qnb_mid = next(o for o in mid_tier["offers"] if o["offer_id"] == "qnb_yeni_musteri")
    assert qnb_low["monthly_interest_rate_pct"] < qnb_mid["monthly_interest_rate_pct"]

    # Rapor yokken (prediction=None) kesinlikle "Raporunuza Uygun" etiketi üretilmemeli
    no_report_res = match_bank_offers(
        user_input={"credit_amount": 100000, "credit_term_months": 12, "monthly_income": 45000},
        prediction=None,
    )
    assert all(o["suitability_tier"] != "Raporunuza Uygun" for o in no_report_res["offers"])

    # Yüksek risk + düşük gelirde uygunsuz tekliflerin elenmesi ve sürdürülebilir tutar önerisi
    high_risk_res = match_bank_offers(
        user_input={
            "credit_amount": 320000,
            "credit_term_months": 12,
            "monthly_income": 22000,
            "existing_debt_total": 240000,
            "credit_card_balance": 46000,
        },
        prediction={"risk_label": "Yüksek Risk", "grade": "D", "default_probability_pct": 81.3},
        only_suitable=True,
    )
    assert len(high_risk_res["offers"]) == 0
    assert len(high_risk_res["filtered_out"]) >= 4


def test_streamlit_end_to_end_user_flow(tmp_path: Path, monkeypatch) -> None:
    test_db = tmp_path / "e2e_kredi.db"
    db_mod.init_db(test_db)
    monkeypatch.setattr(db_mod, "DEFAULT_DB_PATH", test_db)

    user = auth.register_user(
        email="test_e2e@example.com",
        password="GucluParola1!",
        full_name="Test Kullanıcı",
        db_path=test_db,
    )
    user_clean = auth.authenticate_user("test_e2e@example.com", "GucluParola1!", db_path=test_db)
    assert user_clean is not None

    repo.save_financial_profile(
        user["id"],
        {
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
            "credit_amount": 200000.0,
            "credit_term_months": 12,
            "existing_debt_total": 80000.0,
            "active_loan_count": 1,
            "closed_loan_count": 1,
            "credit_card_limit": 60000.0,
            "credit_card_balance": 20000.0,
            "late_payment_pct": 0.0,
            "avg_delay_days": 0.0,
            "overdue_debt_amount": 0.0,
            "payment_completion_pct": 100.0,
            "dpd_months_count": 0,
            "previous_app_count": 2,
            "previous_refused_count": 0,
        },
        db_path=test_db,
    )

    at = AppTest.from_file(str(APP_MAIN), default_timeout=40)
    at.session_state["user"] = user_clean
    at.session_state["current_page"] = "risk_analysis"
    at.run()
    assert not at.exception

    # Kişisel profille gerçek XGBoost + SHAP + DiCE analizi başlat
    run_btn = next(b for b in at.button if b.key == "run_personal_btn")
    run_btn.click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "report"
    assert at.session_state["active_analysis"]["is_demo"] is False
    for md in at.markdown:
        assert "\n        </div>" not in md.value
        assert "    </div>" not in md.value

    # SHAP, DiCE, Banka Teklifleri, Geçmiş, Sihirbaz, Profil (içinde Ayarlar) ve Ana Sayfa ekranlarını gez
    for nav_key, expected_page in [
        ("nav_shap_view", "shap_view"),
        ("nav_dice_view", "dice_view"),
        ("nav_bank_offers", "bank_offers"),
        ("nav_history", "history"),
        ("nav_financial_wizard", "financial_wizard"),
        ("nav_profile", "profile"),
        ("nav_dashboard", "dashboard"),
    ]:
        btn = next(b for b in at.button if b.key == nav_key)
        btn.click().run()
        assert not at.exception
        assert at.session_state["current_page"] == expected_page
        if expected_page == "profile":
            assert any(b.key == "clear_fin_prof_btn" for b in at.button)
        if expected_page == "dice_view":
            toggle_btn = next(b for b in at.button if b.key == "toggle_custom_scenario_btn")
            toggle_btn.click().run()
            assert not at.exception
            assert at.session_state["show_custom_scenario_builder"] is True
