"""5. Hesabım (Kullanıcı Profili ve Ayarlar) ekranı."""

from __future__ import annotations

import importlib

import streamlit as st

from app import auth
from app.pages import settings as _settings_mod
from database import repository as repo


def render_profile_page(user: dict, db_path: str) -> None:
    """Kullanıcının profil bilgilerini, ayarlarını ve güvenlik seçeneklerini sunar."""
    st.markdown("<h2 style='color:#1B0E58; font-weight:800;'>Hesabım</h2>", unsafe_allow_html=True)

    tab_profile, tab_settings = st.tabs(["Profil Bilgilerim", "Ayarlar ve Güvenlik"])

    with tab_profile:
        c1, c2 = st.columns([1.4, 1.0], gap="large")
        with c1:
            with st.container(border=True):
                with st.form("profile_update_form"):
                    new_name = st.text_input("Ad ve Soyad", value=user["full_name"])
                    st.text_input("E-posta Adresi", value=user["email"], disabled=True)
                    provider_map = {"local": "E-posta ve Şifre"}
                    st.text_input("Giriş Yöntemi", value=provider_map.get(user.get("auth_provider", "local"), "Standart"), disabled=True)
                    if st.form_submit_button("Profili Güncelle", type="primary"):
                        if len(new_name.strip()) < 2:
                            st.error("Ad ve soyad en az 2 karakter olmalıdır.")
                        else:
                            updated = repo.update_user_profile(user["id"], new_name, db_path=db_path)
                            if updated:
                                updated.pop("password_hash", None)
                                st.session_state["user"] = updated
                                st.success("Profil bilgileriniz güncellendi.")
                                st.rerun()

        with c2:
            with st.container(border=True):
                st.markdown("**Hesap Özeti ve Güvenlik**")
                st.write(f"- Kayıt Tarihi: `{user.get('created_at', '')[:10]}`")
                st.write(f"- Veri İzolasyonu: Aktif (Kullanıcı ID: `#{user['id']}`)")
                st.write("- Telefon / TCKN: Saklanmaz")
                if st.button("Oturumu Kapat", key="profile_logout_btn", type="secondary", use_container_width=True):
                    auth.revoke_persistent_session(st.session_state.get("session_token"), db_path=db_path)
                    st.session_state["_pending_cookie_clear"] = True
                    for key in ("user", "active_analysis", "wizard_draft", "session_token", "custom_scenarios", "last_custom_scenario"):
                        st.session_state.pop(key, None)
                    st.session_state["current_page"] = "landing"
                    st.rerun()

    with tab_settings:
        importlib.reload(_settings_mod)
        _settings_mod.render_settings_sections(user=user, db_path=db_path)

