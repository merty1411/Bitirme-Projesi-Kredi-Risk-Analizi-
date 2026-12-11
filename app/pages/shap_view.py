"""9. SHAP açıklanabilir yapay zekâ ekranı (global ve lokal açıklamalar)."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from app.components.pdf_exporter import generate_credit_report_pdf
from app.components.theme import render_clean_table
from src.prediction import load_pipeline_and_metadata, probability_to_grade_and_score
from src.shap_explainer import compute_global_shap_importance


def render_shap_page(user: dict) -> None:
    """SHAP değerlerini global önem, lokal katkı grafiği ve sade Türkçe açıklamalarla sunar."""
    analysis = st.session_state.get("active_analysis")
    h1, h2 = st.columns([3.0, 1.1])
    with h1:
        st.markdown("<h2 style='color:#1B0E58; font-weight:800;'>SHAP Açıklanabilirlik Analizi</h2>", unsafe_allow_html=True)
    with h2:
        if analysis:
            _, meta = load_pipeline_and_metadata()
            prob = float(analysis["default_probability"])
            _, _, _, sum_txt = probability_to_grade_and_score(prob, meta.get("risk_cutoffs"))
            pdf_bytes = generate_credit_report_pdf(
                user_name=user["full_name"],
                date_str=analysis["created_at"][:10],
                prediction={
                    "default_probability": prob,
                    "default_probability_pct": round(prob * 100.0, 1),
                    "risk_score": analysis["risk_score"],
                    "grade": analysis["grade"],
                    "risk_label": analysis["risk_label"],
                    "summary_text": sum_txt,
                },
                shap_result=analysis["shap_data"],
                dice_result=analysis["dice_data"],
                user_input=analysis["input_data"],
            )
            st.download_button(
                "PDF Oluştur ve İndir",
                data=pdf_bytes,
                file_name=f"KrediPusula-Rapor_{analysis['created_at'][:10]}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
    st.caption("SHAP (Shapley Additive exPlanations), her bir finansal göstergenin yapay zekâ tahminini ne yönde ve ne kadar etkilediğini matematiksel olarak ölçer.")

    if not analysis:
        st.info("Kişiye özel SHAP açıklamalarını görmek için önce bir risk analizi çalıştırın.")
        if st.button("Analize Git", type="primary"):
            st.session_state["current_page"] = "risk_analysis"
            st.rerun()
        return

    shap_data = analysis["shap_data"]
    contribs = shap_data.get("contributions", [])

    c_left, c_right = st.columns(2, gap="large")
    with c_left:
        with st.container(border=True):
            st.markdown("#### Bireysel Tahmine Etki Eden Başlıca Değişkenler (Lokal SHAP)")
            top_local = sorted(contribs[:10], key=lambda x: x["shap_value"])
            fig_local = go.Figure(
                go.Bar(
                    x=[item["shap_value"] for item in top_local],
                    y=[item["label_tr"] for item in top_local],
                    orientation="h",
                    marker_color=[
                        "#EF4444" if item["shap_value"] > 0 else "#16A34A"
                        for item in top_local
                    ],
                    text=[f"{item['shap_value']:+.3f}" for item in top_local],
                    textposition="outside",
                )
            )
            fig_local.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font=dict(color="#1B0E58"),
                height=410,
                margin=dict(l=10, r=30, t=20, b=20),
                xaxis_title="SHAP Katkısı (+ Riski Artırır, - Riski Azaltır)",
                yaxis_title="",
            )
            st.plotly_chart(fig_local, use_container_width=True)

    with c_right:
        with st.container(border=True):
            st.markdown("#### Model Genelinde Değişken Önemi (Global SHAP)")
            global_items = compute_global_shap_importance()[:10]
            global_sorted = list(reversed(global_items))
            fig_global = go.Figure(
                go.Bar(
                    x=[item["mean_abs_shap"] for item in global_sorted],
                    y=[item["label_tr"] for item in global_sorted],
                    orientation="h",
                    marker_color="#7C3AED",
                    text=[f"{item['mean_abs_shap']:.3f}" for item in global_sorted],
                    textposition="outside",
                )
            )
            fig_global.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font=dict(color="#1B0E58"),
                height=410,
                margin=dict(l=10, r=30, t=20, b=20),
                xaxis_title="Ortalama Mutlak SHAP Etkisi",
                yaxis_title="",
            )
            st.plotly_chart(fig_global, use_container_width=True)

    with st.container(border=True):
        st.markdown("#### Değişken Bazlı Katkı ve Karar Açıklamaları (Lokal SHAP)")
        render_clean_table(
            headers=["Finansal Gösterge", "Kullanıcı Değeri", "Etki Yönü", "SHAP Puanı", "Açıklama"],
            rows=[
                [
                    f"<b>{item['label_tr']}</b>",
                    str(item["value"]),
                    item["direction"],
                    f"<code>{item['shap_value']:+.4f}</code>",
                    item["explanation_tr"],
                ]
                for item in contribs[:12]
            ],
        )

