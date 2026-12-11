"""4. Ana sayfa (oturum açmış kullanıcı paneli)."""

from __future__ import annotations

import streamlit as st

from app.components.gauge_card import render_score_hero_card
from app.components.pdf_exporter import generate_credit_report_pdf
from app.components.theme import format_try
from database import repository as repo
from src.prediction import load_pipeline_and_metadata, probability_to_grade_and_score


def render_dashboard_page(user: dict, db_path: str) -> None:
    """Kullanıcının mevcut finansal durumunu ve son analiz özetini gösterir."""
    profile = repo.get_financial_profile(user["id"], db_path=db_path)
    analyses = repo.list_user_analyses(user["id"], limit=5, db_path=db_path)

    hero_html = " ".join(
        line.strip()
        for line in f"""
        <div class="kp-hero" style="padding:1.8rem 2rem; margin-bottom:1.4rem;">
            <div style="font-size:0.88rem; font-weight:700; color:#7C3AED; margin-bottom:0.3rem;">Hoş geldin, {user['full_name']}</div>
            <div class="kp-hero-title" style="font-size:1.95rem; margin-bottom:0.5rem;">Finansal Risk Özeti ve <span>Karar Merkezin</span></div>
            <div class="kp-hero-sub">Kayıtlı finansal bilgilerini güncelle, XGBoost + SHAP + DiCE analizini çalıştır veya sana uygun gerçek banka ürünlerini karşılaştır.</div>
        </div>
        """.splitlines()
        if line.strip()
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    if analyses:
        latest = analyses[0]
        st.session_state.setdefault("active_analysis", latest)
        render_score_hero_card(
            user_name=user["full_name"],
            date_str=latest["created_at"][:10],
            grade=latest["grade"],
            risk_score=latest["risk_score"],
            risk_label=latest["risk_label"],
            prob_pct=round(latest["default_probability"] * 100.0, 1),
            summary_text=latest.get("source_label", "Kayıtlı analiz özeti"),
            is_demo=False,
        )
    else:
        st.info("Henüz kayıtlı bir kredi risk analiziniz yok. Aşağıdaki adımlardan hemen ilk analizinizi başlatabilirsiniz.")

    def _card_header(title: str, subtitle: str) -> None:
        st.markdown(
            f"""
            <div style="min-height:84px; margin-bottom:0.4rem;">
                <div style="font-size:0.98rem; font-weight:700; color:#1B0E58; margin-bottom:0.35rem;">{title}</div>
                <div style="font-size:0.84rem; color:#5A5872; line-height:1.45;">{subtitle}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        with st.container(border=True):
            sub_1 = (
                f"Aylık Gelir: {format_try(profile.get('monthly_income', 0))} · Talep: {format_try(profile.get('credit_amount', 0))}"
                if profile
                else "Henüz profil bilgisi girilmedi. 4 adımda bilgilerinizi tamamlayın."
            )
            _card_header("1. Finansal Profil", sub_1)
            if st.button(
                "Bilgileri Düzenle",
                key="dash_wiz_btn",
                use_container_width=True,
                type=("secondary" if profile else "primary"),
            ):
                st.session_state["current_page"] = "financial_wizard"
                st.rerun()

    with c2:
        with st.container(border=True):
            _card_header(
                "2. Kredi Risk Analizi",
                "Kayıtlı finansal profiliniz üzerinden XGBoost risk tahminini üretin.",
            )
            if st.button("Analizi Başlat", key="dash_run_btn", use_container_width=True, type="primary"):
                st.session_state["current_page"] = "risk_analysis"
                st.rerun()

    with c3:
        with st.container(border=True):
            _card_header(
                "3. Rapor & PDF Oluştur",
                "SHAP ve DiCE raporunu inceleyin veya PDF çıktısını indirin.",
            )
            if analyses:
                latest = analyses[0]
                _, meta = load_pipeline_and_metadata()
                prob = float(latest["default_probability"])
                _, _, _, sum_txt = probability_to_grade_and_score(prob, meta.get("risk_cutoffs"))
                pdf_bytes = generate_credit_report_pdf(
                    user_name=user["full_name"],
                    date_str=latest["created_at"][:10],
                    prediction={
                        "default_probability": prob,
                        "default_probability_pct": round(prob * 100.0, 1),
                        "risk_score": latest["risk_score"],
                        "grade": latest["grade"],
                        "risk_label": latest["risk_label"],
                        "summary_text": sum_txt,
                    },
                    shap_result=latest["shap_data"],
                    dice_result=latest["dice_data"],
                    user_input=latest["input_data"],
                )
                b_open, b_pdf = st.columns(2, gap="small")
                with b_open:
                    if st.button("Raporu Aç", key="dash_rep_btn", use_container_width=True, type="secondary"):
                        st.session_state["current_page"] = "report"
                        st.rerun()
                with b_pdf:
                    st.download_button(
                        "PDF İndir",
                        data=pdf_bytes,
                        file_name=f"KrediPusula-Rapor_{latest['created_at'][:10]}.pdf",
                        mime="application/pdf",
                        key="dash_pdf_btn",
                        use_container_width=True,
                    )
            else:
                if st.button("Raporu Aç", key="dash_rep_btn", use_container_width=True, type="secondary"):
                    st.session_state["current_page"] = "risk_analysis"
                    st.rerun()

    with c4:
        with st.container(border=True):
            _card_header(
                "4. Banka Teklifleri",
                "Gerçek Türkiye bankalarının güncel ihtiyaç kredilerini karşılaştırın.",
            )
            if st.button("Teklifleri Gör", key="dash_bank_btn", use_container_width=True, type="secondary"):
                st.session_state["current_page"] = "bank_offers"
                st.rerun()

