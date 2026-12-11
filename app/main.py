"""KrediPusula Streamlit uygulama giriş noktası ve sayfa yönlendiricisi."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# Proje kök dizinini modül çözümleme yoluna ekle
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import auth
from app.components import navbar as _navbar_mod
from app.components import theme as _theme_mod
from database import db as _db_mod
from database import repository as repo


def _sync_src_modules() -> None:
    """Sunucu yeniden başlatılmasa bile güncellenen src modüllerini bağımlılık sırasıyla tazeler."""
    mtimes: dict[str, float] = getattr(sys, "_kp_src_mtimes", None)
    if mtimes is None:
        mtimes = {}
        setattr(sys, "_kp_src_mtimes", mtimes)

    ordered_modules = (
        "src.feature_engineering",
        "src.prediction",
        "src.shap_explainer",
        "src.dice_explainer",
        "src.bank_offers",
    )
    for mod_name in ordered_modules:
        already_loaded = mod_name in sys.modules
        mod = importlib.import_module(mod_name)
        mod_file = getattr(mod, "__file__", None)
        cur_mtime = Path(mod_file).stat().st_mtime if mod_file else 0.0
        prev_mtime = mtimes.get(mod_name)
        if prev_mtime is None:
            if already_loaded:
                importlib.reload(mod)
            mtimes[mod_name] = cur_mtime
        elif cur_mtime > prev_mtime:
            importlib.reload(mod)
            mtimes[mod_name] = cur_mtime


def _render_page(module_name: str, func_name: str, **kwargs) -> None:
    """Aktif sayfa modülünü güncel hâliyle yükleyip render eder."""
    mod = importlib.import_module(f"app.pages.{module_name}")
    mod = importlib.reload(mod)
    getattr(mod, func_name)(**kwargs)


def _sync_browser_session_cookie() -> None:
    """Tarayıcı çerezini oturum açma/kapama işlemlerinde senkronize eder."""
    pending_set = st.session_state.pop("_pending_cookie_set", None)
    pending_clear = st.session_state.pop("_pending_cookie_clear", False)
    if pending_set:
        components.html(
            f"""
            <script>
            try {{
                window.parent.document.cookie = "kp_session={pending_set}; path=/; max-age=604800; SameSite=Lax";
            }} catch (e) {{
                try {{
                    document.cookie = "kp_session={pending_set}; path=/; max-age=604800; SameSite=None; Secure";
                }} catch (e2) {{}}
            }}
            </script>
            """,
            height=0,
        )
    elif pending_clear:
        components.html(
            """
            <script>
            try {
                window.parent.document.cookie = "kp_session=; path=/; max-age=0; SameSite=Lax";
            } catch (e) {
                try {
                    document.cookie = "kp_session=; path=/; max-age=0; SameSite=None; Secure";
                } catch (e2) {}
            }
            </script>
            """,
            height=0,
        )


def main() -> None:
    st.set_page_config(
        page_title="KrediPusula | Açıklanabilir Yapay Zekâ Destekli Kredi Risk Analizi",
        page_icon="🧭",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    saved_db_path = _db_mod.DEFAULT_DB_PATH
    importlib.reload(_db_mod)
    _db_mod.DEFAULT_DB_PATH = saved_db_path
    importlib.reload(repo)
    importlib.reload(auth)
    importlib.reload(_theme_mod)
    importlib.reload(_navbar_mod)
    _sync_src_modules()

    _db_mod.init_db(_db_mod.DEFAULT_DB_PATH)
    _theme_mod.inject_global_styles()
    _sync_browser_session_cookie()

    db_path = str(_db_mod.DEFAULT_DB_PATH)
    user = st.session_state.get("user")

    # Sayfa yenilendiğinde (F5 / Cmd+R) tarayıcı çerezinden oturumu ve son sayfayı geri yükle
    if not user:
        try:
            cookie_token = st.context.cookies.get("kp_session")
        except Exception:
            cookie_token = None
        if isinstance(cookie_token, str) and cookie_token:
            restored_user, last_page = auth.restore_user_from_session_token(
                cookie_token, db_path=db_path
            )
            if restored_user:
                user = restored_user
                st.session_state["user"] = restored_user
                st.session_state["session_token"] = cookie_token
                if last_page:
                    st.session_state["current_page"] = last_page

    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "dashboard" if user else "landing"

    active_page = st.session_state["current_page"]

    # Korumalı sayfalara oturumsuz erişim koruması
    public_pages = {"landing", "login", "bank_offers"}
    if not user and active_page not in public_pages:
        active_page = "login"
        st.session_state["current_page"] = "login"

    # Yenileme sonrası rapor/SHAP/DiCE sayfası açıksa kullanıcının son analizini otomatik yükle
    if user and "active_analysis" not in st.session_state:
        latest_list = repo.list_user_analyses(user["id"], limit=1, db_path=db_path)
        if latest_list:
            st.session_state["active_analysis"] = latest_list[0]

    # Kullanıcının bulunduğu son sayfayı kalıcı oturuma kaydet
    if user and st.session_state.get("session_token"):
        auth.update_persistent_session_page(
            st.session_state.get("session_token"), active_page, db_path=db_path
        )

    _navbar_mod.render_navbar(active_page=active_page, user=user)

    # Sayfa değiştiğinde tarayıcıyı her zaman en üste kaydır (alt butonlardan geçişte alttan başlamayı önler)
    if st.session_state.get("_last_rendered_page") != active_page:
        st.session_state["_last_rendered_page"] = active_page
        components.html(
            """
            <script>
            (function() {
                const goTop = () => {
                    try {
                        window.parent.scrollTo({top: 0, behavior: 'instant'});
                        const targets = window.parent.document.querySelectorAll(
                            'section.main, [data-testid="stAppViewContainer"], [data-testid="stMain"]'
                        );
                        targets.forEach((el) => { el.scrollTop = 0; });
                    } catch (e) {}
                };
                goTop();
                setTimeout(goTop, 60);
                setTimeout(goTop, 180);
            })();
            </script>
            """,
            height=0,
        )

    page_routes = {
        "landing": ("landing", "render_landing_page", {"db_path": db_path}),
        "login": ("login", "render_login_page", {"db_path": db_path}),
        "bank_offers": ("bank_offers", "render_bank_offers_page", {"user": user, "db_path": db_path}),
    }
    protected_routes = {
        "dashboard": ("dashboard", "render_dashboard_page", {"user": user, "db_path": db_path}),
        "profile": ("profile", "render_profile_page", {"user": user, "db_path": db_path}),
        "financial_wizard": ("financial_wizard", "render_financial_wizard_page", {"user": user, "db_path": db_path}),
        "risk_analysis": ("risk_analysis", "render_risk_analysis_page", {"user": user, "db_path": db_path}),
        "report": ("report", "render_report_page", {"user": user, "db_path": db_path}),
        "shap_view": ("shap_view", "render_shap_page", {"user": user}),
        "dice_view": ("dice_view", "render_dice_page", {"user": user}),
        "history": ("history", "render_history_page", {"user": user, "db_path": db_path}),
        "settings": ("settings", "render_settings_page", {"user": user, "db_path": db_path}),
    }
    if active_page in page_routes:
        mod_name, fn_name, kwargs = page_routes[active_page]
        _render_page(mod_name, fn_name, **kwargs)
    elif user and active_page in protected_routes:
        mod_name, fn_name, kwargs = protected_routes[active_page]
        _render_page(mod_name, fn_name, **kwargs)
    else:
        _render_page("landing", "render_landing_page", db_path=db_path)


if __name__ == "__main__":
    main()

