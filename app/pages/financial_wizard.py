"""6. 4 adımlı Finansal Bilgiler sihirbazı (Görsel 4-7 referanslı)."""

from __future__ import annotations

import re
from typing import Any

import streamlit as st

from database import repository as repo

DEFAULT_WIZARD_DATA: dict[str, Any] = {
    "education_type": "Lisans",
    "occupation_type": "Memur / Uzman Personel",
    "employment_status": "Çalışıyorum",
    "years_employed": 3.0,
    "family_status": "Bekar",
    "cnt_children": 0,
    "age_years": 30,
    "monthly_income": 40000.0,
    "housing_type": "Kira",
    "own_car": "Aracım yok",
    "contract_type": "Nakit Kredi",
    "credit_amount": 150000.0,
    "credit_term_months": 12,
    "existing_debt_total": 0.0,
    "active_loan_count": 0,
    "closed_loan_count": 1,
    "credit_card_limit": 50000.0,
    "credit_card_balance": 10000.0,
    "late_payment_pct": 0.0,
    "avg_delay_days": 0.0,
    "overdue_debt_amount": 0.0,
    "payment_completion_pct": 100.0,
    "dpd_months_count": 0,
    "previous_app_count": 2,
    "previous_refused_count": 0,
}


def _sanitize_key(raw: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", raw)


def _pill_choice(label: str, options: list[str], current_value: str, key_prefix: str) -> str:
    """Hesap Basit seçim kartları (seçili olanı belirgin lavanta zemin, mor çerçeve ve ✓ ile vurgular)."""
    st.markdown(f"<div style='font-weight:700; color:#1B0E58; margin:0.75rem 0 0.4rem 0;'>{label}</div>", unsafe_allow_html=True)
    cols = st.columns(len(options), gap="small")
    selected = current_value if current_value in options else options[0]
    selected_idx = options.index(selected)
    selected_key = f"{key_prefix}_opt_{selected_idx}"
    st.html(
        f"""
        <style>
        div.st-key-{selected_key} button,
        div.st-key-{selected_key} button[data-testid="stBaseButton-secondary"] {{
            background-color: #EDE9FE !important;
            border: 2px solid #7C3AED !important;
            border-radius: 10px !important;
            box-shadow: 0 2px 10px rgba(124, 58, 237, 0.16) !important;
        }}
        div.st-key-{selected_key} button *,
        div.st-key-{selected_key} button[data-testid="stBaseButton-secondary"] * {{
            color: #1B0E58 !important;
            -webkit-text-fill-color: #1B0E58 !important;
            font-weight: 800 !important;
        }}
        </style>
        """
    )
    for idx, (col, opt) in enumerate(zip(cols, options)):
        btn_key = f"{key_prefix}_opt_{idx}"
        display_label = f"✓  {opt}" if idx == selected_idx else opt
        with col:
            if st.button(
                display_label,
                key=btn_key,
                type="secondary",
                use_container_width=True,
            ):
                selected = opt
    return selected


def render_financial_wizard_page(user: dict, db_path: str) -> None:
    """4 adımlı finansal veri toplama sihirbazını çizer ve veritabanına kaydeder."""
    if "wizard_draft" not in st.session_state:
        saved = repo.get_financial_profile(user["id"], db_path=db_path)
        draft = dict(DEFAULT_WIZARD_DATA)
        if saved:
            draft.update({k: v for k, v in saved.items() if not k.startswith("_")})
        st.session_state["wizard_draft"] = draft

    step = int(st.session_state.get("wizard_step", 1))
    draft: dict[str, Any] = st.session_state["wizard_draft"]

    _, center, _ = st.columns([0.45, 2.3, 0.45])
    with center:
        st.markdown(
            f"""
            <div style="text-align:left; margin-bottom:0.45rem;">
                <div style="color:#1B0E58; font-weight:800; font-size:2.1rem; line-height:1.18; margin-bottom:0.35rem;">
                    Kredi performansını<br/><span style="color:#8B5CF6;">1 dakikada</span> öğren
                </div>
            </div>
            <div style="display:flex; align-items:center; gap:0.85rem; margin-bottom:1.15rem;">
                <div class="kp-progress-track" style="flex:1; margin:0;">
                    <div class="kp-progress-fill" style="width:{step * 25}%;"></div>
                </div>
                <span style="font-size:0.84rem; font-weight:700; color:#7C3AED; white-space:nowrap;">{step}/4 adım</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            if step == 1:
                st.markdown("#### Eğitim ve Çalışma Bilgileri")
                edu_opts = [
                    "Lisans",
                    "Yüksek Lisans / Doktora",
                    "Ön Lisans / Üniversite Terk",
                    "Lise",
                    "Ortaokul ve Altı",
                ]
                draft["education_type"] = st.selectbox(
                    "Eğitim durumu",
                    edu_opts,
                    index=edu_opts.index(draft.get("education_type", "Lisans")) if draft.get("education_type") in edu_opts else 0,
                )
                occ_opts = [
                    "Mühendis / Bilişim Uzmanı",
                    "Yönetici",
                    "Memur / Uzman Personel",
                    "Muhasebe / Finans",
                    "Sağlık Çalışanı",
                    "Satış / Pazarlama",
                    "Şoför / Lojistik",
                    "İşçi / Tekniker",
                    "Güvenlik / Hizmet",
                    "Belirtilmemiş / Öğrenci",
                ]
                c1, c2 = st.columns(2)
                with c1:
                    draft["occupation_type"] = st.selectbox(
                        "Meslek",
                        occ_opts,
                        index=occ_opts.index(draft.get("occupation_type", "Memur / Uzman Personel")) if draft.get("occupation_type") in occ_opts else 0,
                    )
                with c2:
                    draft["years_employed"] = float(
                        st.number_input(
                            "Çalışma süresi (Yıl)",
                            min_value=0.0,
                            max_value=45.0,
                            step=0.5,
                            value=float(draft.get("years_employed", 3.5)),
                        )
                    )

                emp_sel = _pill_choice(
                    "Çalışma durumu",
                    ["Çalışıyorum", "Çalışmıyorum"],
                    str(draft.get("employment_status", "Çalışıyorum")),
                    "wiz_emp",
                )
                if emp_sel != draft.get("employment_status"):
                    draft["employment_status"] = emp_sel
                    st.rerun()

            elif step == 2:
                st.markdown("#### Aile ve Demografik Bilgiler")
                fam_sel = _pill_choice(
                    "Medeni hal",
                    ["Evli", "Bekar", "Boşanmış", "Dul"],
                    str(draft.get("family_status", "Bekar")),
                    "wiz_fam",
                )
                if fam_sel != draft.get("family_status"):
                    draft["family_status"] = fam_sel
                    st.rerun()

                child_map = {"0": 0, "1": 1, "2": 2, "3+": 3}
                rev_child = {0: "0", 1: "1", 2: "2", 3: "3+"}
                cur_child_lbl = rev_child.get(min(int(draft.get("cnt_children", 0)), 3), "0")
                child_sel = _pill_choice("Çocuk sayısı", ["0", "1", "2", "3+"], cur_child_lbl, "wiz_child")
                if child_map[child_sel] != int(draft.get("cnt_children", 0)):
                    draft["cnt_children"] = child_map[child_sel]
                    st.rerun()

                draft["age_years"] = int(
                    st.slider(
                        "Yaşınız",
                        min_value=18,
                        max_value=75,
                        value=int(draft.get("age_years", 30)),
                    )
                )

            elif step == 3:
                st.markdown("#### Gelir ve Varlık Bilgileri")
                draft["monthly_income"] = float(
                    st.number_input(
                        "Aylık net gelir (₺)",
                        min_value=2500.0,
                        max_value=2000000.0,
                        step=1000.0,
                        value=float(draft.get("monthly_income", 40000.0)),
                    )
                )

                house_sel = _pill_choice(
                    "Yaşadığın evin mülkiyeti",
                    ["Kendi evim", "Kira", "Aile evi"],
                    str(draft.get("housing_type", "Kira")),
                    "wiz_house",
                )
                if house_sel != draft.get("housing_type"):
                    draft["housing_type"] = house_sel
                    st.rerun()

                car_sel = _pill_choice(
                    "Araç bilgisi",
                    ["Aracım var", "Aracım yok"],
                    str(draft.get("own_car", "Aracım yok")),
                    "wiz_car",
                )
                if car_sel != draft.get("own_car"):
                    draft["own_car"] = car_sel
                    st.rerun()

            else:
                st.markdown("#### Kredi Talebi, Kartlar ve Ödeme Alışkanlığı")
                k1, k2 = st.columns(2)
                with k1:
                    draft["credit_amount"] = float(
                        st.number_input(
                            "Talep edilen kredi tutarı (₺)",
                            min_value=5000.0,
                            max_value=5000000.0,
                            step=5000.0,
                            value=float(draft.get("credit_amount", 200000.0)),
                        )
                    )
                    draft["existing_debt_total"] = float(
                        st.number_input(
                            "Mevcut aktif kredi borcu toplamı (₺)",
                            min_value=0.0,
                            max_value=5000000.0,
                            step=5000.0,
                            value=float(draft.get("existing_debt_total", 80000.0)),
                        )
                    )
                    draft["credit_card_limit"] = float(
                        st.number_input(
                            "Toplam kredi kartı limiti (₺)",
                            min_value=0.0,
                            max_value=2000000.0,
                            step=5000.0,
                            value=float(draft.get("credit_card_limit", 60000.0)),
                        )
                    )

                with k2:
                    draft["credit_term_months"] = int(
                        st.selectbox(
                            "Talep edilen vade (Ay)",
                            [3, 6, 9, 12, 18, 24, 36],
                            index=[3, 6, 9, 12, 18, 24, 36].index(
                                int(draft.get("credit_term_months", 12))
                                if int(draft.get("credit_term_months", 12)) in [3, 6, 9, 12, 18, 24, 36]
                                else 12
                            ),
                        )
                    )
                    draft["active_loan_count"] = int(
                        st.number_input("Aktif kredi sayısı", min_value=0, max_value=20, value=int(draft.get("active_loan_count", 1)))
                    )
                    draft["credit_card_balance"] = float(
                        st.number_input(
                            "Güncel kredi kartı borcu (₺)",
                            min_value=0.0,
                            max_value=2000000.0,
                            step=1000.0,
                            value=float(draft.get("credit_card_balance", 20000.0)),
                        )
                    )

                habit_presets = {
                    "Hep Düzenli": {
                        "late_payment_pct": 0.0,
                        "avg_delay_days": 0.0,
                        "overdue_debt_amount": 0.0,
                        "payment_completion_pct": 100.0,
                        "dpd_months_count": 0,
                        "previous_app_count": 2,
                        "previous_refused_count": 0,
                    },
                    "Ara Sıra Kısa Gecikme": {
                        "late_payment_pct": 8.0,
                        "avg_delay_days": 4.0,
                        "overdue_debt_amount": 0.0,
                        "payment_completion_pct": 96.0,
                        "dpd_months_count": 1,
                        "previous_app_count": 3,
                        "previous_refused_count": 1,
                    },
                    "Gecikme / Red Geçmişi Var": {
                        "late_payment_pct": 25.0,
                        "avg_delay_days": 14.0,
                        "overdue_debt_amount": 15000.0,
                        "payment_completion_pct": 85.0,
                        "dpd_months_count": 4,
                        "previous_app_count": 5,
                        "previous_refused_count": 2,
                    },
                }

                if "payment_habit" not in draft:
                    if float(draft.get("overdue_debt_amount", 0.0)) > 0 or float(draft.get("late_payment_pct", 0.0)) >= 15:
                        draft["payment_habit"] = "Gecikme / Red Geçmişi Var"
                    elif float(draft.get("late_payment_pct", 0.0)) > 0 or int(draft.get("previous_refused_count", 0)) > 0:
                        draft["payment_habit"] = "Ara Sıra Kısa Gecikme"
                    else:
                        draft["payment_habit"] = "Hep Düzenli"

                habit_sel = _pill_choice(
                    "Geçmiş kredi ve kart ödeme alışkanlığınız nasıl?",
                    list(habit_presets.keys()),
                    str(draft.get("payment_habit", "Hep Düzenli")),
                    "wiz_habit",
                )
                if habit_sel != draft.get("payment_habit"):
                    draft["payment_habit"] = habit_sel
                    draft.update(habit_presets[habit_sel])
                    st.rerun()

                st.caption(
                    f"Seçiminize göre uygulanan ödeme parametreleri: Gecikmeli taksit `%{draft.get('late_payment_pct', 0):.0f}`, "
                    f"Ort. gecikme `{draft.get('avg_delay_days', 0):.0f} gün`, Vadesi geçmiş borç `₺{draft.get('overdue_debt_amount', 0):,.0f}`, "
                    f"Reddedilen başvuru `{draft.get('previous_refused_count', 0)}`."
                )

            st.markdown("<div style='height:0.8rem'></div>", unsafe_allow_html=True)
            if step == 1:
                if st.button("Devam et", key="wiz_next", use_container_width=True, type="primary"):
                    st.session_state["wizard_draft"] = draft
                    st.session_state["wizard_step"] = 2
                    st.rerun()
            else:
                nav_l, nav_r = st.columns([0.14, 0.86])
                with nav_l:
                    if st.button("←", key="wiz_back", use_container_width=True, type="secondary"):
                        st.session_state["wizard_step"] = step - 1
                        st.rerun()
                with nav_r:
                    if step < 4:
                        if st.button("Devam et", key="wiz_next", use_container_width=True, type="primary"):
                            st.session_state["wizard_draft"] = draft
                            st.session_state["wizard_step"] = step + 1
                            st.rerun()
                    else:
                        if st.button("Bilgileri Kaydet ve Risk Analizine Geç", key="wiz_save", use_container_width=True, type="primary"):
                            st.session_state["wizard_draft"] = draft
                            repo.save_financial_profile(user["id"], draft, db_path=db_path)
                            st.session_state["wizard_step"] = 1
                            st.session_state["current_page"] = "risk_analysis"
                            st.success("Finansal bilgileriniz güvenle kaydedildi.")
                            st.rerun()

