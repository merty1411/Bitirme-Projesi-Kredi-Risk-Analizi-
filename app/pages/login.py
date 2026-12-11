"""Giriş, 2. Kayıt ve 3. Şifremi Unuttum ekranları."""

from __future__ import annotations

import streamlit as st

from app import auth


def render_login_page(db_path: str) -> None:
    """E-posta/şifre giriş, kayıt ve şifre sıfırlama ekranlarını sunar."""
    mode = st.session_state.get("auth_mode", "login")
    _, center_col, _ = st.columns([0.75, 2.0, 0.75])

    with center_col:
        st.markdown(
            """
            <div style="text-align:center; margin-bottom:1.2rem;">
                <h1 style="color:#1B0E58; font-weight:800; margin-bottom:0.25rem;">
                    KrediPusula Hesabına <span style="color:#7C3AED;">Eriş</span>
                </h1>
                <p style="color:#5A5872; font-size:0.94rem;">
                    Telefon numarası gerekmeden yalnızca e-posta adresinle güvenli oturum aç.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        m1, m2, m3 = st.columns(3)
        with m1:
            if st.button("Giriş Yap", key="tab_login", use_container_width=True, type=("primary" if mode == "login" else "secondary")):
                st.session_state["auth_mode"] = "login"
                st.rerun()
        with m2:
            if st.button("Kayıt Ol", key="tab_register", use_container_width=True, type=("primary" if mode == "register" else "secondary")):
                st.session_state["auth_mode"] = "register"
                st.rerun()
        with m3:
            if st.button("Şifremi Unuttum", key="tab_forgot", use_container_width=True, type=("primary" if mode == "forgot" else "secondary")):
                st.session_state["auth_mode"] = "forgot"
                st.rerun()

        with st.container(border=True):
            if mode == "login":
                _render_login_form(db_path)
            elif mode == "register":
                _render_register_form(db_path)
            else:
                _render_forgot_form(db_path)


def _render_login_form(db_path: str) -> None:
    with st.form("login_form"):
        email = st.text_input(
            "E-posta Adresi",
            value=st.session_state.get("prefill_email", ""),
            placeholder="ornek@eposta.com",
        )
        password = st.text_input(
            "Şifre",
            type="password",
            placeholder="örn123456",
            autocomplete="current-password",
        )
        submitted = st.form_submit_button("Giriş Yap", type="primary", use_container_width=True)
        if submitted:
            user = auth.authenticate_user(email, password, db_path=db_path)
            if user:
                st.session_state["user"] = user
                st.session_state["current_page"] = "dashboard"
                raw_tok = auth.create_persistent_session(user["id"], last_page="dashboard", db_path=db_path)
                st.session_state["session_token"] = raw_tok
                st.session_state["_pending_cookie_set"] = raw_tok
                st.rerun()
            else:
                st.error("E-posta adresi veya şifre hatalı.")


def _render_register_form(db_path: str) -> None:
    with st.form("register_form"):
        full_name = st.text_input("Ad ve Soyad", placeholder="Örn. Ada Ulukaya")
        email = st.text_input(
            "E-posta Adresi",
            value=st.session_state.get("prefill_email", ""),
            placeholder="ornek@eposta.com",
        )
        password = st.text_input(
            "Şifre (En az 6 karakter)",
            type="password",
            placeholder="örn123456",
            autocomplete="new-password",
        )
        password_confirm = st.text_input(
            "Şifre Tekrar",
            type="password",
            placeholder="örn123456",
            autocomplete="new-password",
        )

        c1 = st.checkbox("Kullanıcı Sözleşmesi ve Gizlilik Politikasını okudum, onaylıyorum.")
        c2 = st.checkbox("Finansal verilerimin kredi risk analizi amacıyla işlenmesine açık rıza veriyorum.")
        submitted = st.form_submit_button("Kayıt Ol ve Devam Et", type="primary", use_container_width=True)

        if submitted:
            if not (c1 and c2):
                st.warning("Devam etmek için sözleşme ve açık rıza onay kutularını işaretlemelisiniz.")
                return
            if password != password_confirm:
                st.error("Şifreler birbiriyle eşleşmiyor.")
                return
            try:
                created = auth.register_user(email, password, full_name, db_path=db_path)
                logged_user = auth.authenticate_user(email, password, db_path=db_path) or created
                st.session_state["user"] = logged_user
                st.session_state["current_page"] = "financial_wizard"
                raw_tok = auth.create_persistent_session(logged_user["id"], last_page="financial_wizard", db_path=db_path)
                st.session_state["session_token"] = raw_tok
                st.session_state["_pending_cookie_set"] = raw_tok
                st.success("Hesabınız oluşturuldu! Şimdi finansal bilgilerinizi girebilirsiniz.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


def _render_forgot_form(db_path: str) -> None:
    st.markdown("##### Şifre Sıfırlama")
    with st.form("request_reset_form"):
        reset_email = st.text_input("Kayıtlı E-posta Adresiniz", placeholder="ornek@eposta.com")
        send_btn = st.form_submit_button("Sıfırlama Kodu Oluştur", type="primary", use_container_width=True)
        if send_btn:
            try:
                found, raw_token = auth.request_password_reset(reset_email, db_path=db_path)
                if found and raw_token:
                    st.session_state["dev_reset_token"] = raw_token
                    st.session_state["dev_reset_email"] = reset_email
                    st.info(
                        "Sıfırlama kodu üretildi. Yerel geliştirme ortamında SMTP tanımlı olmadığı için "
                        f"tek kullanımlık sıfırlama kodunuz: **{raw_token}**"
                    )
                else:
                    st.warning("Bu e-posta adresiyle eşleşen bir kayıt bulunamadı.")
            except ValueError as err:
                st.error(str(err))

    with st.form("confirm_reset_form"):
        c_email = st.text_input("E-posta", value=st.session_state.get("dev_reset_email", ""))
        c_token = st.text_input("Sıfırlama Kodu", value=st.session_state.get("dev_reset_token", ""))
        new_pw = st.text_input("Yeni Şifre", type="password")
        confirm_btn = st.form_submit_button("Şifremi Güncelle", type="secondary", use_container_width=True)
        if confirm_btn:
            try:
                ok = auth.reset_password_with_token(c_email, c_token, new_pw, db_path=db_path)
                if ok:
                    st.session_state.pop("dev_reset_token", None)
                    st.success("Şifreniz başarıyla güncellendi. Şimdi giriş yapabilirsiniz.")
                    st.session_state["auth_mode"] = "login"
                else:
                    st.error("Sıfırlama kodu geçersiz veya süresi dolmuş.")
            except ValueError as err:
                st.error(str(err))
