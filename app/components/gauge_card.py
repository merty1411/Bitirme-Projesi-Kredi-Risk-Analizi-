"""Hesap Basit A+/B+/D yarım daire kadran ve özet rapor başlık bileşeni."""

from __future__ import annotations

import math

import streamlit as st

GRADE_STYLE = {
    "A+": {"bg": "linear-gradient(90deg, #ECFDF5 0%, #D1FAE5 100%)", "color": "#15803D", "angle_deg": 16},
    "A": {"bg": "linear-gradient(90deg, #F0FDF4 0%, #DCFCE7 100%)", "color": "#16A34A", "angle_deg": 44},
    "B+": {"bg": "linear-gradient(90deg, #FFFBEB 0%, #FEF3C7 100%)", "color": "#D97706", "angle_deg": 68},
    "B": {"bg": "linear-gradient(90deg, #FFF7ED 0%, #FFEDD5 100%)", "color": "#EA580C", "angle_deg": 98},
    "C": {"bg": "linear-gradient(90deg, #FEF2F2 0%, #FEE2E2 100%)", "color": "#DC2626", "angle_deg": 132},
    "D": {"bg": "linear-gradient(90deg, #FEF2F2 0%, #FECACA 100%)", "color": "#B91C1C", "angle_deg": 164},
}


def _clean_html(html: str) -> str:
    """CommonMark 4 boşluklu kod bloğu hatasını önlemek için satır girintilerini temizler."""
    return " ".join(line.strip() for line in html.splitlines() if line.strip())


def build_gauge_svg(grade: str) -> str:
    """5 segmentli Hesap Basit tarzı yarım daire skor kadranı SVG'sini döndürür."""
    style = GRADE_STYLE.get(grade, GRADE_STYLE["B+"])
    angle = math.radians(style["angle_deg"])
    cx, cy, r_ptr = 110, 102, 86
    px = cx + r_ptr * math.cos(angle)
    py = cy - r_ptr * math.sin(angle)

    return _clean_html(
        f"""
        <svg width="220" height="122" viewBox="0 0 220 122" xmlns="http://www.w3.org/2000/svg">
          <path d="M 24 102 A 86 86 0 0 1 40.4 51.4" stroke="#B91C1C" stroke-width="11" fill="none" stroke-linecap="round"/>
          <path d="M 46.5 44.3 A 86 86 0 0 1 83.4 20.2" stroke="#EA580C" stroke-width="11" fill="none" stroke-linecap="round"/>
          <path d="M 92.2 17.8 A 86 86 0 0 1 136.5 20.1" stroke="#EAB308" stroke-width="11" fill="none" stroke-linecap="round"/>
          <path d="M 145.3 23.4 A 86 86 0 0 1 180.2 52.3" stroke="#22C55E" stroke-width="11" fill="none" stroke-linecap="round"/>
          <path d="M 185.1 60.4 A 86 86 0 0 1 196 102" stroke="#15803D" stroke-width="11" fill="none" stroke-linecap="round"/>
          <g class="kp-gauge-dot"><circle cx="{px:.1f}" cy="{py:.1f}" r="6.5" fill="#1B0E58" stroke="#FFFFFF" stroke-width="2.5"/></g>
          <text x="110" y="92" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="38" font-weight="800" fill="{style['color']}">{grade}</text>
        </svg>
        """
    )


def render_score_hero_card(
    user_name: str,
    date_str: str,
    grade: str,
    risk_score: int,
    risk_label: str,
    prob_pct: float,
    summary_text: str,
    is_demo: bool = False,
) -> None:
    """Görsel 8 ile uyumlu kredi risk skor kartını çizer."""
    style = GRADE_STYLE.get(grade, GRADE_STYLE["B+"])
    gauge_svg = build_gauge_svg(grade)
    demo_badge = "<span class='kp-pill-badge kp-pill-real'>Kişisel Risk Analizi</span>"

    html = _clean_html(
        f"""
        <div class="kp-card" style="padding:0; overflow:hidden;">
          <div style="background:{style['bg']}; padding:1.4rem 1.8rem; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:1rem;">
            <div>
              <div style="margin-bottom:0.4rem;">{demo_badge}</div>
              <div style="font-size:1.35rem; font-weight:800; color:#1B0E58;">{user_name}</div>
              <div style="font-size:0.88rem; color:#5A5872; margin-top:2px;">{date_str}</div>
            </div>
            <div style="text-align:center;">{gauge_svg}</div>
          </div>
          <div style="padding:1.4rem 1.8rem; display:grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap:1.4rem; align-items:center; background:#FFFFFF;">
            <div>
              <div style="font-size:1.12rem; font-weight:800; color:#1B0E58; margin-bottom:0.45rem;">{risk_label} — Yapay Zekâ Değerlendirmesi</div>
              <div style="font-size:0.95rem; color:#4B5563; line-height:1.55;">{summary_text}</div>
            </div>
            <div style="border:1px solid #E5E7EB; border-radius:14px; padding:1rem 1.2rem; background:#FAFAFE;">
              <div style="font-size:0.78rem; font-weight:700; color:#7C3AED; text-transform:uppercase; letter-spacing:0.04em;">XGBoost Model Özeti</div>
              <div style="display:flex; justify-content:space-between; margin-top:0.6rem;">
                <div>
                  <div style="font-size:0.78rem; color:#5A5872;">Geri Ödeme Güçlüğü Riski</div>
                  <div style="font-size:1.35rem; font-weight:800; color:{style['color']};">%{prob_pct:.1f}</div>
                </div>
                <div style="text-align:right;">
                  <div style="font-size:0.78rem; color:#5A5872;">Kredi Sağlık Puanı</div>
                  <div style="font-size:1.35rem; font-weight:800; color:#1B0E58;">{risk_score} / 1000</div>
                </div>
              </div>
              <div style="font-size:0.76rem; color:#5A5872; margin-top:0.55rem;">* Ön analiz skorudur; kesin banka kredi onayı yerine geçmez.</div>
            </div>
          </div>
        </div>
        """
    )
    st.markdown(html, unsafe_allow_html=True)
