"""8. Kredi Analiz Sonuçları ana rapor ekranı (Görsel 8-9 referanslı)."""

from __future__ import annotations

import importlib

import streamlit as st

import src.bank_offers as _bank_offers_mod
from app.components.bank_logos import get_bank_logo_svg
from app.components.factor_accordion import render_shap_factor_accordions
from app.components.gauge_card import render_score_hero_card
from app.components.pdf_exporter import generate_credit_report_pdf
from app.components.stacked_bar import render_financial_distribution_card
from app.components.theme import format_try
from database import repository as repo
from src.prediction import load_pipeline_and_metadata, probability_to_grade_and_score


def render_report_page(user: dict, db_path: str) -> None:
    """XGBoost, SHAP ve DiCE sonuçlarını tek rapor ekranında sunar."""
    analysis = st.session_state.get("active_analysis")
    if not analysis:
        history = repo.list_user_analyses(user["id"], limit=1, db_path=db_path)
        if history:
            analysis = history[0]
            st.session_state["active_analysis"] = analysis

    if not analysis:
        st.info("Görüntülenecek bir analiz raporu bulunamadı. Önce kredi risk analizini başlatın.")
        if st.button("Analiz Başlat", type="primary"):
            st.session_state["current_page"] = "risk_analysis"
            st.rerun()
        return

    inp = analysis["input_data"]
    shap_data = analysis["shap_data"]
    dice_data = analysis["dice_data"]
    prob = float(analysis["default_probability"])
    _, metadata = load_pipeline_and_metadata()
    _, _, _, summary_text = probability_to_grade_and_score(prob, metadata.get("risk_cutoffs"))
    date_str = analysis["created_at"][:10]

    prediction_view = {
        "default_probability": prob,
        "default_probability_pct": round(prob * 100.0, 1),
        "risk_score": analysis["risk_score"],
        "grade": analysis["grade"],
        "risk_label": analysis["risk_label"],
        "summary_text": summary_text,
    }

    h1, h2 = st.columns([3.0, 1.1])
    with h1:
        st.markdown("<h1 style='color:#1B0E58; font-weight:800; margin-bottom:0.2rem;'>KrediPusula Risk Raporu</h1>", unsafe_allow_html=True)
    with h2:
        pdf_bytes = generate_credit_report_pdf(
            user_name=user["full_name"],
            date_str=date_str,
            prediction=prediction_view,
            shap_result=shap_data,
            dice_result=dice_data,
            user_input=inp,
        )
        st.download_button(
            label="PDF Oluştur ve İndir",
            data=pdf_bytes,
            file_name=f"KrediPusula-Rapor_{date_str}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )

    render_score_hero_card(
        user_name=user["full_name"],
        date_str=date_str,
        grade=analysis["grade"],
        risk_score=analysis["risk_score"],
        risk_label=analysis["risk_label"],
        prob_pct=round(prob * 100.0, 1),
        summary_text=summary_text,
        is_demo=False,
    )

    render_financial_distribution_card(
        credit_amount=float(inp.get("credit_amount", 0.0)),
        existing_debt=float(inp.get("existing_debt_total", 0.0)),
        cc_balance=float(inp.get("credit_card_balance", 0.0)),
        annual_income=float(inp.get("monthly_income", 1.0)) * 12.0,
    )

    st.markdown("<h3 style='color:#1B0E58; font-weight:800; margin:1.2rem 0 0.6rem 0;'>Skorunu Etkileyen Ana Faktörler (SHAP)</h3>", unsafe_allow_html=True)
    render_shap_factor_accordions(shap_data.get("domain_cards", []))

    # Raporla doğrudan eşleştirilmiş banka kredi teklifleri bölümü
    st.markdown("<h3 style='color:#1B0E58; font-weight:800; margin:1.5rem 0 0.4rem 0;'>Raporuna Uygun Banka Kredi Teklifleri</h3>", unsafe_allow_html=True)
    importlib.reload(_bank_offers_mod)
    bank_res = _bank_offers_mod.match_bank_offers(
        user_input=inp,
        prediction=prediction_view,
        only_suitable=True,
    )
    st.caption(
        f"Risk notunuz ({analysis['grade']}) ve tahmini aylık ödeme kapasiteniz "
        f"({format_try(bank_res['estimated_monthly_capacity'])}/ay) esas alınarak süzülmüştür. "
        f"Ön değerlendirmedir; kesin kredi onayı yalnızca ilgili bankaya aittir (Katalog: {bank_res['catalog_last_updated']})."
    )
    def _render_report_offer_cards(offer_list: list[dict[str, Any]]) -> None:
        for off in offer_list:
            logo_svg = get_bank_logo_svg(off["offer_id"], off["bank_name"])
            badge_cls = "kp-pill-real" if off["suitability_rank"] == 0 else "kp-pill-demo"
            with st.container(border=True):
                oc1, oc2, oc3, oc4, oc5 = st.columns([1.9, 0.9, 1.0, 1.1, 1.2])
                with oc1:
                    st.markdown(
                        f"<div style='margin-bottom:0.35rem;'>{logo_svg}</div>"
                        f"<span class='kp-pill-badge {badge_cls}'>{off['suitability_tier']}</span>",
                        unsafe_allow_html=True,
                    )
                    st.caption(off["product_name"])
                with oc2:
                    st.metric("Faiz", f"%{off['monthly_interest_rate_pct']:.2f}")
                    st.caption(f"{off['applied_term_months']} Ay")
                with oc3:
                    st.metric("Aylık Taksit", format_try(off["monthly_installment"]))
                with oc4:
                    st.metric("Toplam Ödeme", format_try(off["total_repayment"]))
                with oc5:
                    st.link_button("Banka Sayfasına Git", url=off["official_url"], type="primary", use_container_width=True)

    suitable_offers = bank_res["offers"][:3]
    if suitable_offers:
        _render_report_offer_cards(suitable_offers)
    else:
        safe_amt = bank_res.get("recommended_safe_amount", 0)
        if safe_amt >= 5000:
            st.warning(
                f"Talep edilen **{format_try(inp.get('credit_amount', 0))}** tutarı mevcut risk profilinizi ve aylık ödeme kapasitenizi aşıyor. "
                f"Raporunuza göre daha sürdürülebilir örnek tutar (**{format_try(safe_amt)}**) için uygun teklifler aşağıdadır:"
            )
            safe_res = _bank_offers_mod.match_bank_offers(
                user_input={**inp, "credit_amount": safe_amt},
                prediction=prediction_view,
                only_suitable=True,
            )
            _render_report_offer_cards(safe_res["offers"][:3])
            if st.button(f"{format_try(safe_amt)} İçin Tüm Banka Tekliflerini Karşılaştır", key="rep_safe_amt_btn", type="primary"):
                st.session_state["override_bank_amount"] = safe_amt
                st.session_state["current_page"] = "bank_offers"
                st.rerun()
        else:
            st.warning(
                "Mevcut borç yükünüz ve risk profiliniz nedeniyle şu an yeni kredi taksiti bütçe sınırını aşıyor. "
                "Önce DiCE alternatif senaryolarını inceleyerek borç/kredi dengenizi iyileştirebilirsiniz."
            )

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
    a1, a2, a3 = st.columns(3, gap="medium")
    with a1:
        if st.button("Detaylı SHAP Grafikleri", key="rep_goto_shap", type="secondary", use_container_width=True):
            st.session_state["current_page"] = "shap_view"
            st.rerun()
    with a2:
        if st.button("Alternatif Senaryolar (DiCE)", key="rep_goto_dice", type="primary", use_container_width=True):
            st.session_state["current_page"] = "dice_view"
            st.rerun()
    with a3:
        if st.button("Tüm Banka Tekliflerini Karşılaştır", key="rep_goto_banks", type="secondary", use_container_width=True):
            st.session_state["current_page"] = "bank_offers"
            st.rerun()

