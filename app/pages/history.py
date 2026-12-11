"""11. Geçmiş analizler ve karşılaştırma ekranı."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components.pdf_exporter import generate_credit_report_pdf
from app.components.theme import format_try
from database import repository as repo
from src.prediction import load_pipeline_and_metadata, probability_to_grade_and_score


def render_history_page(user: dict, db_path: str) -> None:
    """Yalnızca oturum açmış kullanıcıya ait geçmiş risk analizlerini listeler."""
    st.markdown("<h2 style='color:#1B0E58; font-weight:800;'>Geçmiş Kredi Analizlerim</h2>", unsafe_allow_html=True)
    analyses = repo.list_user_analyses(user["id"], limit=50, db_path=db_path)

    if not analyses:
        st.info("Henüz kaydedilmiş bir analiziniz bulunmuyor.")
        if st.button("İlk Analizi Başlat", type="primary"):
            st.session_state["current_page"] = "risk_analysis"
            st.rerun()
        return

    if len(analyses) >= 2:
        trend_df = pd.DataFrame(
            [
                {
                    "Analiz": f"#{a['id']} ({a['created_at'][:10]})",
                    "Risk (%)": round(a["default_probability"] * 100.0, 1),
                    "Puan": a["risk_score"],
                }
                for a in reversed(analyses)
            ]
        )
        fig = px.line(
            trend_df,
            x="Analiz",
            y="Risk (%)",
            markers=True,
            title="Zaman İçindeki Tahmini Risk Değişimi",
        )
        fig.update_traces(line_color="#7C3AED", marker_color="#1B0E58")
        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            font=dict(color="#1B0E58"),
            height=280,
            margin=dict(l=20, r=20, t=45, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    _, metadata = load_pipeline_and_metadata()
    risk_cutoffs = metadata.get("risk_cutoffs")

    for item in analyses:
        inp = item["input_data"]
        prob = float(item["default_probability"])
        _, _, _, summary_text = probability_to_grade_and_score(prob, risk_cutoffs)
        pred_view = {
            "default_probability": prob,
            "default_probability_pct": round(prob * 100.0, 1),
            "risk_score": item["risk_score"],
            "grade": item["grade"],
            "risk_label": item["risk_label"],
            "summary_text": summary_text,
        }
        pdf_bytes = generate_credit_report_pdf(
            user_name=user["full_name"],
            date_str=item["created_at"][:10],
            prediction=pred_view,
            shap_result=item["shap_data"],
            dice_result=item["dice_data"],
            user_input=inp,
        )
        with st.container(border=True):
            c1, c2, c3, c4, c5 = st.columns([2.0, 1.2, 1.2, 0.9, 0.9])
            with c1:
                st.markdown(f"**#{item['id']} — {item.get('source_label', 'Kişisel Analiz')}**")
                st.caption(f"Tarih: {item['created_at'][:19].replace('T', ' ')}")
            with c2:
                st.metric("Risk Notu", f"{item['grade']} ({item['risk_score']}/1000)")
            with c3:
                st.metric("Talep / Gelir", f"{format_try(inp.get('credit_amount', 0))} / {format_try(inp.get('monthly_income', 0))}")
            with c4:
                if st.button("Raporu Aç", key=f"open_hist_{item['id']}", type="primary", use_container_width=True):
                    st.session_state["active_analysis"] = item
                    st.session_state["current_page"] = "report"
                    st.rerun()
            with c5:
                st.download_button(
                    "PDF İndir",
                    data=pdf_bytes,
                    file_name=f"KrediPusula-Rapor_{item['id']}_{item['created_at'][:10]}.pdf",
                    mime="application/pdf",
                    key=f"pdf_hist_{item['id']}",
                    use_container_width=True,
                )

