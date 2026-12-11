"""12. Ayarlar ve model şeffaflığı ekranı."""

from __future__ import annotations

import streamlit as st

from app import auth
from database import repository as repo
from src.prediction import load_model_metrics


def render_settings_sections(user: dict, db_path: str) -> None:
    """Parola değiştirme, veri temizleme ve model performans metrikleri bölümlerini çizer."""
    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.container(border=True):
            st.markdown("#### Şifre Güncelleme")
            with st.form("change_password_form"):
                old_pw = st.text_input("Mevcut Şifre", type="password", placeholder="örn123456")
                new_pw = st.text_input("Yeni Şifre (en az 6 karakter)", type="password", placeholder="örn123456")
                new_pw2 = st.text_input("Yeni Şifre Tekrar", type="password", placeholder="örn123456")
                if st.form_submit_button("Şifreyi Değiştir", type="primary"):
                    db_user = repo.get_user_by_id(user["id"], db_path=db_path)
                    if not db_user or not auth.verify_password(old_pw, db_user.get("password_hash")):
                        st.error("Mevcut şifreniz doğrulanamadı.")
                    elif new_pw != new_pw2:
                        st.error("Yeni şifreler eşleşmiyor.")
                    else:
                        try:
                            repo.update_user_password(user["id"], auth.hash_password(new_pw), db_path=db_path)
                            st.success("Şifreniz başarıyla güncellendi.")
                        except ValueError as err:
                            st.error(str(err))

        with st.container(border=True):
            st.markdown("#### Kayıtlı Finansal Veri Yönetimi")
            st.caption("Kayıtlı finansal form bilgilerinizi temizleyebilirsiniz (geçmiş analiz raporları silinmez).")
            if st.button("Kayıtlı Finansal Profili Sil", key="clear_fin_prof_btn", type="secondary"):
                repo.delete_financial_profile(user["id"], db_path=db_path)
                st.session_state.pop("wizard_draft", None)
                st.success("Kayıtlı finansal profiliniz silindi.")

    with c2:
        with st.container(border=True):
            st.markdown("#### Eğitilmiş Model Performans Özeti (Home Credit)")
            metrics = load_model_metrics()
            if metrics:
                splits = metrics.get("dataset_splits", {})
                sel = metrics.get("selected_model", {})
                tm = metrics.get("test_metrics_optimal_f1", {})
                tm05 = metrics.get("test_metrics_default_050", {})
                st.write(f"- Seçilen Model: `{sel.get('name')}` (Ağaç: `{sel.get('best_iteration')}`, `scale_pos_weight`: `{sel.get('scale_pos_weight')}`)")
                st.write(f"- Eğitim / Doğrulama / Test: `{splits.get('train_rows'):,}` / `{splits.get('val_rows'):,}` / `{splits.get('test_rows'):,}`")
                st.write(f"- Bağımsız Test **ROC-AUC**: `{tm.get('roc_auc')}` | **PR-AUC**: `{tm.get('pr_auc')}`")
                st.write(f"- Test (Eşik `{tm.get('threshold')}`): Doğruluk `{tm.get('accuracy')}` | Precision `{tm.get('precision')}` | Recall `{tm.get('recall')}` | F1 `{tm.get('f1_score')}`")
                st.write(f"- Test (Eşik `0.50`): Doğruluk `{tm05.get('accuracy')}` | Precision `{tm05.get('precision')}` | Recall `{tm05.get('recall')}` | F1 `{tm05.get('f1_score')}`")
                cm = tm.get("confusion_matrix", {})
                if cm:
                    st.write(f"- Karışıklık Matrisi (TN / FP / FN / TP): `{cm.get('tn')}` / `{cm.get('fp')}` / `{cm.get('fn')}` / `{cm.get('tp')}`")
            else:
                st.warning("Model metrik dosyası bulunamadı.")


def render_settings_page(user: dict, db_path: str) -> None:
    """Parola değiştirme, veri temizleme ve model performans metrikleri ekranı."""
    st.markdown("<h2 style='color:#1B0E58; font-weight:800;'>Ayarlar ve Güvenlik</h2>", unsafe_allow_html=True)
    render_settings_sections(user=user, db_path=db_path)

