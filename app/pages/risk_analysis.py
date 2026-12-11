"""7. Kredi Risk Analizi çalıştırma ekranı."""

from __future__ import annotations

import importlib
from typing import Any

import streamlit as st

import src.dice_explainer as _dice_mod
import src.feature_engineering as _fe_mod
from app.components.theme import format_try
from database import repository as repo
from src.prediction import predict_from_model_df
from src.shap_explainer import explain_single_prediction


def _execute_full_pipeline(
    user: dict,
    input_data: dict[str, Any],
    source_label: str,
    db_path: str,
) -> dict[str, Any]:
    """XGBoost + SHAP + DiCE hattını çalıştırır ve kullanıcı analiz geçmişine kaydeder."""
    importlib.reload(_fe_mod)
    importlib.reload(_dice_mod)
    model_df = _fe_mod.user_input_to_model_df(input_data)
    prediction = predict_from_model_df(model_df)
    shap_res = explain_single_prediction(model_df)
    dice_res = _dice_mod.generate_counterfactual_scenarios(model_df, total_cfs=8)

    analysis_id = repo.save_risk_analysis(
        user_id=user["id"],
        input_data=input_data,
        default_probability=prediction["default_probability"],
        risk_score=prediction["risk_score"],
        grade=prediction["grade"],
        risk_label=prediction["risk_label"],
        shap_data=shap_res,
        dice_data=dice_res,
        is_demo=False,
        source_label=source_label,
        db_path=db_path,
    )
    saved = repo.get_user_analysis_by_id(user["id"], analysis_id, db_path=db_path)
    return saved  # type: ignore[return-value]


def render_risk_analysis_page(user: dict, db_path: str) -> None:
    """Kayıtlı finansal profil üzerinden kredi risk analizini başlatma ekranı."""
    st.markdown("<h2 style='color:#1B0E58; font-weight:800;'>Kredi Risk Analizi Başlat</h2>", unsafe_allow_html=True)
    st.caption("Kayıtlı finansal profiliniz üzerinden XGBoost tahminini, SHAP açıklamalarını ve DiCE alternatif senaryolarını çalıştırın.")

    saved_profile = repo.get_financial_profile(user["id"], db_path=db_path)

    with st.container(border=True):
        st.markdown("#### Kişisel Finansal Profilim ile Analiz")
        if saved_profile:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Aylık Gelir", format_try(saved_profile.get("monthly_income", 0)))
            c2.metric("Talep Edilen Kredi", format_try(saved_profile.get("credit_amount", 0)))
            c3.metric("Mevcut Kredi Borcu", format_try(saved_profile.get("existing_debt_total", 0)))
            c4.metric("Kredi Kartı Borcu", format_try(saved_profile.get("credit_card_balance", 0)))

            b1, b2 = st.columns([2, 1])
            with b1:
                if st.button("Kişisel Profilimle Risk Analizini Başlat", key="run_personal_btn", type="primary", use_container_width=True):
                    with st.spinner("XGBoost tahmini, SHAP açıklamaları ve DiCE senaryoları hesaplanıyor..."):
                        clean_input = {k: v for k, v in saved_profile.items() if not k.startswith("_")}
                        record = _execute_full_pipeline(
                            user=user,
                            input_data=clean_input,
                            source_label="Kişisel Finansal Analiz",
                            db_path=db_path,
                        )
                        st.session_state["active_analysis"] = record
                        st.session_state["current_page"] = "report"
                        st.rerun()
            with b2:
                if st.button("Bilgileri Güncelle", key="goto_wiz_edit", type="secondary", use_container_width=True):
                    st.session_state["current_page"] = "financial_wizard"
                    st.rerun()
        else:
            st.info("Henüz finansal bilgilerinizi doldurmadınız. 4 adımlı formu doldurup analizinizi başlatabilirsiniz.")
            if st.button("Finansal Bilgilerimi Gir (4 Adım)", type="primary"):
                st.session_state["current_page"] = "financial_wizard"
                st.rerun()
