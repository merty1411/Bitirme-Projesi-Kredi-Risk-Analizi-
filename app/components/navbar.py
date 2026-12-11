"""Hesap Basit üst navigasyon çubuğu bileşeni."""

from __future__ import annotations

import streamlit as st

BRAND_SVG = """
<svg width="154" height="32" viewBox="0 0 154 32" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="2" y="2" width="26" height="26" rx="7" fill="#1B0E58"/>
  <path d="M15 7L17.9 13.4L24 14.5L17.9 15.6L15 22L12.1 15.6L6 14.5L12.1 13.4L15 7Z" fill="#A78BFA"/>
  <circle cx="15" cy="14.5" r="2" fill="#FFFFFF"/>
  <text x="34" y="21.5" font-family="Plus Jakarta Sans, sans-serif" font-size="16.5" font-weight="800" fill="#1B0E58">Kredi<tspan fill="#7C3AED">Pusula</tspan></text>
</svg>
"""


def render_navbar(active_page: str, user: dict | None) -> None:
    """Oturum durumuna göre Hesap Basit tarzı sade, dengeli ve kesilmeyen yatay üst menüyü çizer."""
    if user:
        nav_items = [
            ("dashboard", "Ana Sayfa", 0.92),
            ("financial_wizard", "Finansal Bilgiler", 1.38),
            ("risk_analysis", "Risk Analizi", 1.06),
            ("report", "Rapor", 0.72),
            ("shap_view", "SHAP", 0.66),
            ("dice_view", "Senaryolar", 0.98),
            ("bank_offers", "Banka Teklifleri", 1.36),
            ("history", "Geçmiş", 0.74),
        ]
        # Logo | Ana Menü | Ayırıcı | Hesabım (Ayarlar Hesabım sayfasının içinde)
        cols = st.columns([1.75] + [w for _, _, w in nav_items] + [0.18, 1.15], gap="small")
        with cols[0]:
            st.markdown(f"<div style='padding-top:5px'>{BRAND_SVG}</div>", unsafe_allow_html=True)
        for idx, (page_key, label, _) in enumerate(nav_items, start=1):
            with cols[idx]:
                btn_type = "primary" if active_page == page_key else "secondary"
                if st.button(label, key=f"nav_{page_key}", use_container_width=True, type=btn_type):
                    st.session_state["current_page"] = page_key
                    st.rerun()
        with cols[-2]:
            st.markdown(
                "<div style='height:24px; margin:7px auto 0 auto; width:1px; background:#E5E7EB;'></div>",
                unsafe_allow_html=True,
            )
        with cols[-1]:
            if st.button(
                "Hesabım",
                key="nav_profile",
                use_container_width=True,
                type=("primary" if active_page in ("profile", "settings") else "secondary"),
            ):
                st.session_state["current_page"] = "profile"
                st.rerun()
    else:
        nav_items = [
            ("landing", "Ana Sayfa", 1.05),
            ("bank_offers", "Banka Teklifleri", 1.42),
            ("login", "Kayıt Ol", 0.95),
        ]
        cols = st.columns([3.4] + [w for _, _, w in nav_items] + [1.18], gap="small")
        with cols[0]:
            st.markdown(f"<div style='padding-top:5px'>{BRAND_SVG}</div>", unsafe_allow_html=True)
        for idx, (page_key, label, _) in enumerate(nav_items, start=1):
            with cols[idx]:
                if st.button(label, key=f"pub_nav_{page_key}", use_container_width=True, type=("primary" if active_page == page_key else "secondary")):
                    if page_key == "login":
                        st.session_state["auth_mode"] = "register"
                    st.session_state["current_page"] = page_key
                    st.rerun()
        with cols[-1]:
            if st.button("Giriş yap", key="pub_nav_signin", use_container_width=True, type="primary"):
                st.session_state["auth_mode"] = "login"
                st.session_state["current_page"] = "login"
                st.rerun()

    st.markdown("<hr style='margin: 0.45rem 0 1.25rem 0; border: none; border-top: 1px solid #F1F0F7;'/>", unsafe_allow_html=True)
