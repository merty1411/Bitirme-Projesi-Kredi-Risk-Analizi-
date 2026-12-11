"""10. DiCE alternatif senaryo (karşı olgusal açıklama) ve Kendi Senaryonu Oluştur ekranı."""

from __future__ import annotations

import importlib
from typing import Any

import streamlit as st

import src.dice_explainer as _dice_mod
import src.feature_engineering as _fe_mod
from app.components.pdf_exporter import generate_credit_report_pdf
from app.components.theme import format_try, render_clean_table
from src.prediction import load_pipeline_and_metadata, probability_to_grade_and_score


def render_dice_page(user: dict) -> None:
    """DiCE ile üretilen gerçekçi alternatif senaryoları ve özel What-If simülatörünü gösterir."""
    importlib.reload(_fe_mod)
    importlib.reload(_dice_mod)
    analysis = st.session_state.get("active_analysis")
    h1, h2 = st.columns([3.0, 1.1])
    with h1:
        st.markdown("<h2 style='color:#1B0E58; font-weight:800;'>DiCE Alternatif Finansal Senaryolar</h2>", unsafe_allow_html=True)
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
    st.caption("SHAP mevcut tahminin nedenlerini ortaya koyarken, DiCE (Karşı Olgusal Açıklamalar) risk sınıfını iyileştirmek için değiştirilebilir finansal göstergelerde uygulanabilir hedefler sunar.")

    if not analysis:
        st.info("Alternatif senaryoları görmek için önce bir risk analizi çalıştırın.")
        if st.button("Analize Git", type="primary"):
            st.session_state["current_page"] = "risk_analysis"
            st.rerun()
        return

    inp: dict[str, Any] = analysis["input_data"]
    dice_data = analysis["dice_data"]
    scenarios = list(dice_data.get("scenarios", []))

    # Eski kayıtlarda az senaryo, en iyi senaryo, eylem adımı veya faiz hesabı yoksa canlı olarak zenginleştir
    best_existing = dice_data.get("best_scenario") or {}
    if (
        len(scenarios) < 6
        or not best_existing
        or not best_existing.get("action_steps_tr")
        or not dice_data.get("interest_included")
    ):
        enriched = _dice_mod.generate_counterfactual_scenarios(
            _fe_mod.user_input_to_model_df(inp), total_cfs=8
        )
        scenarios = enriched.get("scenarios", scenarios)
        dice_data = enriched
        analysis["dice_data"] = enriched

    if dice_data.get("immutable_note_tr"):
        st.info(
            dice_data["immutable_note_tr"]
            + " Taksit tutarlarına referans aylık faiz (%3,49–%3,89), %15 KKDF ve %15 BSMV dahildir."
        )
    if dice_data.get("message_tr"):
        st.success(dice_data["message_tr"])

    best_sc = dice_data.get("best_scenario")
    if best_sc:
        st.markdown(
            "<h3 style='color:#1B0E58; font-weight:800; margin:0.6rem 0 0.4rem 0;'>En İyi Sonuç Senaryosu (Maksimum Seviye)</h3>",
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            b_l, b_m, b_r = st.columns([2.2, 1.2, 1.1])
            with b_l:
                st.markdown(
                    "<span class='kp-pill-badge kp-pill-real'>En Yüksek Ulaşılabilir Seviye</span>",
                    unsafe_allow_html=True,
                )
                st.markdown(f"#### {best_sc['title']}")
                st.write(best_sc["summary_tr"])
            with b_m:
                st.metric(
                    "En Düşük Risk",
                    f"%{best_sc['new_probability_pct']:.1f}",
                    delta=f"-{best_sc['risk_reduction_pp']:.1f} puan",
                    delta_color="inverse",
                )
            with b_r:
                st.metric(
                    "Ulaşılan En Yüksek Not",
                    f"{best_sc['old_grade']} → {best_sc['new_grade']}",
                    delta=f"{best_sc['new_score'] - best_sc['old_score']:+d} puan",
                )
            if best_sc.get("action_steps_tr"):
                items_html = "".join(
                    f"<li style='margin:0.25rem 0; color:#1B0E58;'>{step}</li>"
                    for step in best_sc["action_steps_tr"]
                )
                st.markdown(
                    f"""
                    <div style="background:#F8F7FC; border:1px solid #E2DFF0; border-radius:12px; padding:0.85rem 1.05rem; margin:0.55rem 0 0.75rem 0;">
                        <div style="font-weight:700; color:#1B0E58; font-size:0.95rem; margin-bottom:0.3rem;">Bu Sonuca Ulaşmak İçin Yapmanız Gerekenler</div>
                        <ol style="margin:0; padding-left:1.2rem; font-size:0.9rem;">{items_html}</ol>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            if best_sc.get("changes"):
                render_clean_table(
                    headers=["Değişken", "Mevcut Durum", "En İyi Senaryo Hedefi", "Değişim (%)"],
                    rows=[
                        [
                            f"<b>{ch['label_tr']}</b>",
                            ch["old_fmt"],
                            f"<b>{ch['new_fmt']}</b>",
                            f"{ch['delta_pct']:+.1f}%",
                        ]
                        for ch in best_sc["changes"]
                    ],
                )

    # Etkileşimli "Kendi Senaryonu Oluştur" butonu ve açılır simülatör
    show_builder = bool(st.session_state.get("show_custom_scenario_builder", False))
    btn_col, _ = st.columns([1.4, 2.6])
    with btn_col:
        toggle_lbl = "Kendi Senaryonu Oluşturma Panelini Kapat" if show_builder else "+ Kendi Senaryonu Oluştur"
        if st.button(
            toggle_lbl,
            key="toggle_custom_scenario_btn",
            type=("secondary" if show_builder else "primary"),
            use_container_width=True,
        ):
            st.session_state["show_custom_scenario_builder"] = not show_builder
            st.rerun()

    if show_builder:
        with st.container(border=True):
            st.markdown("#### Kendi Senaryonu Oluştur (Canlı Simülatör)")
            st.caption(
                "Yaş, eğitim ve geçmiş ödeme kayıtların sabit kalır; aşağıdaki değiştirilebilir değerleri düzenleyip "
                "XGBoost risk skorunun nasıl değiştiğini anında test edebilirsin."
            )
            with st.form("custom_dice_scenario_form"):
                sc_name = st.text_input(
                    "Senaryo Adı",
                    value="Kendi Planladığım Senaryo",
                    placeholder="Örn. Kartı Kapatıp 150 Bin TL Kredi Çekersem",
                )
                c1, c2, c3 = st.columns(3)
                with c1:
                    cust_credit = float(
                        st.number_input(
                            "Talep Edilen Kredi Tutarı (₺)",
                            min_value=5000.0,
                            max_value=5000000.0,
                            step=5000.0,
                            value=float(inp.get("credit_amount", 200000.0)),
                        )
                    )
                    cust_debt = float(
                        st.number_input(
                            "Mevcut Aktif Kredi Borcu (₺)",
                            min_value=0.0,
                            max_value=5000000.0,
                            step=5000.0,
                            value=float(inp.get("existing_debt_total", 0.0)),
                        )
                    )
                with c2:
                    term_opts = [3, 6, 9, 12, 18, 24, 36]
                    cur_term = int(inp.get("credit_term_months", 12))
                    cust_term = int(
                        st.selectbox(
                            "Vade (Ay)",
                            term_opts,
                            index=term_opts.index(cur_term) if cur_term in term_opts else 3,
                        )
                    )
                    cust_cc = float(
                        st.number_input(
                            "Güncel Kredi Kartı Borcu (₺)",
                            min_value=0.0,
                            max_value=2000000.0,
                            step=1000.0,
                            value=float(inp.get("credit_card_balance", 0.0)),
                        )
                    )
                with c3:
                    cust_income = float(
                        st.number_input(
                            "Aylık Net Gelir (₺)",
                            min_value=2500.0,
                            max_value=2000000.0,
                            step=1000.0,
                            value=float(inp.get("monthly_income", 40000.0)),
                        )
                    )
                    cust_overdue = float(
                        st.number_input(
                            "Vadesi Geçmiş Borç (₺)",
                            min_value=0.0,
                            max_value=2000000.0,
                            step=1000.0,
                            value=float(inp.get("overdue_debt_amount", 0.0)),
                        )
                    )

                calc_btn = st.form_submit_button("Senaryomu Hesapla", type="primary", use_container_width=True)
                if calc_btn:
                    custom_res = _dice_mod.evaluate_custom_scenario(
                        base_user_input=inp,
                        custom_overrides={
                            "credit_amount": cust_credit,
                            "credit_term_months": cust_term,
                            "existing_debt_total": cust_debt,
                            "credit_card_balance": cust_cc,
                            "overdue_debt_amount": cust_overdue,
                            "monthly_income": cust_income,
                        },
                        scenario_title=sc_name,
                    )
                    st.session_state["last_custom_scenario"] = custom_res

            last_custom = st.session_state.get("last_custom_scenario")
            if last_custom:
                st.markdown("<hr style='margin:0.8rem 0; border:none; border-top:1px solid #E5E7EB;'/>", unsafe_allow_html=True)
                r1, r2, r3 = st.columns([2.0, 1.1, 1.1])
                with r1:
                    st.markdown(f"**{last_custom['title']}**")
                    st.write(last_custom["summary_tr"])
                with r2:
                    delta_val = round(last_custom["new_probability_pct"] - last_custom["old_probability_pct"], 1)
                    st.metric(
                        "Simüle Edilen Risk",
                        f"%{last_custom['new_probability_pct']:.1f}",
                        delta=f"{delta_val:+.1f} puan",
                        delta_color="inverse",
                    )
                with r3:
                    st.metric(
                        "Sağlık Notu",
                        f"{last_custom['old_grade']} → {last_custom['new_grade']}",
                        delta=f"{last_custom['new_score'] - last_custom['old_score']:+d} puan",
                    )

                b1, b2 = st.columns(2)
                with b1:
                    if st.button("Bu Senaryoyu Karşılaştırma Listesine Ekle", key="add_custom_sc_btn", type="secondary", use_container_width=True):
                        saved_customs = st.session_state.setdefault("custom_scenarios", [])
                        new_entry = dict(last_custom)
                        new_entry["id"] = 100 + len(saved_customs) + 1
                        saved_customs.insert(0, new_entry)
                        st.success("Senaryonuz aşağıdaki listeye eklendi.")
                with b2:
                    if st.button("Bu Senaryo Tutarıyla Banka Tekliflerini Gör", key="custom_bank_btn", type="primary", use_container_width=True):
                        st.session_state["override_bank_amount"] = int(last_custom["custom_input"]["credit_amount"])
                        st.session_state["current_page"] = "bank_offers"
                        st.rerun()

    custom_list = st.session_state.get("custom_scenarios", [])
    all_scenarios = custom_list + scenarios

    st.markdown(
        f"<h3 style='color:#1B0E58; font-weight:800; margin:1.2rem 0 0.6rem 0;'>Hazır & Özel Senaryolar ({len(all_scenarios)} Adet)</h3>",
        unsafe_allow_html=True,
    )

    categories = ["Tümü"] + sorted({s.get("category", "Diğer") for s in all_scenarios})
    selected_cat = st.session_state.get("dice_cat_filter", "Tümü")
    if selected_cat not in categories:
        selected_cat = "Tümü"
    cols = st.columns(len(categories))
    for col, cat in zip(cols, categories):
        with col:
            if st.button(cat, key=f"dice_cat_{cat}", type=("primary" if selected_cat == cat else "secondary"), use_container_width=True):
                st.session_state["dice_cat_filter"] = cat
                st.rerun()

    filtered = [s for s in all_scenarios if selected_cat == "Tümü" or s.get("category") == selected_cat]

    if not filtered:
        st.warning("Bu kategoride alternatif senaryo bulunamadı.")
        return

    for sc in filtered:
        with st.container(border=True):
            top_l, top_m, top_r = st.columns([2.2, 1.3, 1.1])
            with top_l:
                st.markdown(f"<span class='kp-pill-badge kp-pill-violet'>{sc.get('category', 'Senaryo')}</span>", unsafe_allow_html=True)
                st.markdown(f"#### {sc['title']}")
                st.write(sc["summary_tr"])
            with top_m:
                diff_pp = round(sc["new_probability_pct"] - sc["old_probability_pct"], 1)
                st.metric(
                    "Tahmini Risk Değişimi",
                    f"%{sc['new_probability_pct']:.1f}",
                    delta=f"{diff_pp:+.1f} puan",
                    delta_color="inverse",
                )
            with top_r:
                st.metric(
                    "Sağlık Notu",
                    f"{sc['old_grade']} → {sc['new_grade']}",
                    delta=f"{sc['new_score'] - sc['old_score']:+d} puan",
                )

            if sc.get("action_steps_tr"):
                steps_txt = " · ".join(sc["action_steps_tr"])
                st.markdown(
                    f"<div style='background:#FAFAFE; border-left:3px solid #7C3AED; padding:0.45rem 0.75rem; margin:0.3rem 0 0.65rem 0; font-size:0.88rem; color:#2D2A4A;'><b>Ne Yapmalısınız?</b> {steps_txt}</div>",
                    unsafe_allow_html=True,
                )
            if sc.get("changes"):
                render_clean_table(
                    headers=["Değişken", "Mevcut Durum", "Alternatif Senaryo", "Değişim (%)"],
                    rows=[
                        [
                            f"<b>{ch['label_tr']}</b>",
                            ch["old_fmt"],
                            f"<b>{ch['new_fmt']}</b>",
                            f"{ch['delta_pct']:+.1f}%",
                        ]
                        for ch in sc["changes"]
                    ],
                )
