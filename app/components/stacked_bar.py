"""Görsel 9 ile uyumlu yatay yığılmış kredi yükü ve finansal dağılım çubuğu."""

from __future__ import annotations

import streamlit as st

from app.components.theme import format_try


def render_financial_distribution_card(
    credit_amount: float,
    existing_debt: float,
    cc_balance: float,
    annual_income: float,
) -> None:
    """Talep edilen kredi, mevcut borç ve kredi kartı bakiyesinin dağılımını çizer."""
    total = max(credit_amount + existing_debt + cc_balance, 1.0)
    p_credit = (credit_amount / total) * 100.0
    p_debt = (existing_debt / total) * 100.0
    p_cc = (cc_balance / total) * 100.0
    total_to_income = total / max(annual_income, 1.0)

    comment = (
        "Toplam finansal yükünüz yıllık gelirinizin makul bir katında seyrediyor."
        if total_to_income <= 1.2
        else (
            "Toplam borç ve yeni kredi talebiniz yıllık gelirinizin üzerinde; vade ve tutar optimizasyonu önerilir."
        )
    )

    html = " ".join(
        line.strip()
        for line in f"""
        <div class="kp-card">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                <div style="font-size:1.12rem; font-weight:800; color:#1B0E58;">Toplam Kredi ve Borç Yükü Dağılımı</div>
                <div style="font-size:1.3rem; font-weight:800; color:#1B0E58;">{format_try(total)}</div>
            </div>
            <div style="display:flex; height:14px; border-radius:999px; overflow:hidden; gap:3px; margin:1rem 0;">
                <div style="width:{max(p_credit, 2):.1f}%; background:#4F6BFF; border-radius:999px;"></div>
                <div style="width:{max(p_debt, 1):.1f}%; background:#E14242; border-radius:999px;"></div>
                <div style="width:{max(p_cc, 1):.1f}%; background:#F59E0B; border-radius:999px;"></div>
            </div>
            <div style="display:flex; flex-wrap:wrap; gap:0.75rem; margin-bottom:1rem;">
                <div style="border:1px solid #F1F0F7; border-radius:8px; padding:0.4rem 0.75rem; font-size:0.86rem;">
                    <span style="color:#4F6BFF; font-weight:800;">●</span> Talep Edilen Kredi <b>{format_try(credit_amount)}</b> <span style="color:#5A5872;">%{p_credit:.1f}</span>
                </div>
                <div style="border:1px solid #F1F0F7; border-radius:8px; padding:0.4rem 0.75rem; font-size:0.86rem;">
                    <span style="color:#E14242; font-weight:800;">●</span> Mevcut Kredi Borcu <b>{format_try(existing_debt)}</b> <span style="color:#5A5872;">%{p_debt:.1f}</span>
                </div>
                <div style="border:1px solid #F1F0F7; border-radius:8px; padding:0.4rem 0.75rem; font-size:0.86rem;">
                    <span style="color:#F59E0B; font-weight:800;">●</span> Kredi Kartı Borcu <b>{format_try(cc_balance)}</b> <span style="color:#5A5872;">%{p_cc:.1f}</span>
                </div>
            </div>
            <div style="font-size:0.92rem; font-weight:700; color:#1B0E58; margin-bottom:0.25rem;">Finansal Yük Yorumu</div>
            <div style="font-size:0.9rem; color:#4B5563;">{comment} (Toplam Yük / Yıllık Gelir: <b>{total_to_income:.2f}x</b>)</div>
        </div>
        """.splitlines()
        if line.strip()
    )
    st.markdown(html, unsafe_allow_html=True)

