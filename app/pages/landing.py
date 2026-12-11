"""1. Karşılama ve giriş yönlendirme ekranı (Görsel 1-3 referanslı)."""

from __future__ import annotations

import streamlit as st

from app.components.gauge_card import build_gauge_svg


def render_landing_page(db_path: str) -> None:
    """Hesap Basit tasarım diliyle karşılama, Bento özellikler ve 3 adımlı akışı çizer."""
    st.html(
        """
        <style>
        .kp-landing-hero {
            min-height: 325px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            margin-bottom: 0 !important;
        }
        div.st-key-landing_cta_card {
            min-height: 325px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            border: 1.5px solid #D8CEFF !important;
            border-radius: 20px !important;
            box-shadow: 0 12px 30px rgba(124, 58, 237, 0.10), 0 3px 10px rgba(27, 14, 88, 0.05) !important;
            background: linear-gradient(180deg, #FFFFFF 0%, #FAF8FF 100%) !important;
            padding: 1.55rem 1.6rem !important;
        }
        div.st-key-landing_start_btn button {
            background: linear-gradient(90deg, #1B0E58 0%, #371B9C 100%) !important;
            box-shadow: 0 6px 16px rgba(27, 14, 88, 0.20) !important;
        }
        </style>
        """
    )
    hero_left, hero_right = st.columns([1.45, 1.0], gap="large", vertical_alignment="center")

    with hero_left:
        st.markdown(
            """
            <div class="kp-hero kp-landing-hero">
                <div>
                    <span class="kp-pill-badge kp-pill-violet" style="margin-bottom:0.9rem;">
                        XGBoost + SHAP + DiCE Destekli
                    </span>
                </div>
                <div class="kp-hero-title">
                    KrediPusula Raporu ile<br/><span>kredi performansını</span> keşfet!
                </div>
                <div class="kp-hero-sub">
                    Finansal göstergelerini analiz et; yapay zekâ tahmininin arkasındaki nedenleri (SHAP),
                    riskini düşürecek alternatif senaryoları (DiCE) ve gerçek banka ürünlerini tek ekranda incele.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with hero_right:
        with st.container(border=True, key="landing_cta_card"):
            st.markdown(
                "<span class='kp-pill-badge kp-pill-violet' style='margin-bottom:0.45rem;'>⚡ 1 Dakikada Ön Analiz</span>"
                "<div style='font-size:1.22rem; font-weight:800; color:#1B0E58; margin-bottom:0.25rem;'>"
                "Kredi riskini hemen analiz et</div>"
                "<div style='font-size:0.86rem; color:#5A5872; margin-bottom:0.65rem;'>"
                "E-posta adresinle hızlıca kayıt ol veya mevcut hesabına giriş yap.</div>",
                unsafe_allow_html=True,
            )
            quick_email = st.text_input(
                "E-posta adresi",
                placeholder="ornek@eposta.com",
                key="landing_quick_email",
            )
            if st.button("Ücretsiz analiz başlat →", key="landing_start_btn", type="primary", use_container_width=True):
                st.session_state["prefill_email"] = quick_email
                st.session_state["auth_mode"] = "register" if quick_email else "login"
                st.session_state["current_page"] = "login"
                st.rerun()

            st.markdown(
                "<div style='font-size:0.78rem; color:#5A5872; text-align:center; margin-top:0.55rem; display:flex; align-items:center; justify-content:center; gap:5px;'>"
                "<span style='color:#7C3AED;'>🛡️</span> Verilerin izole veritabanında şifreli korunur. Telefon gerekmez.</div>",
                unsafe_allow_html=True,
            )

    st.markdown(
        "<h2 style='text-align:center; color:#1B0E58; font-weight:800; margin:2.2rem 0 1.2rem 0;'>"
        "KrediPusula Raporu sana neler sunar?</h2>",
        unsafe_allow_html=True,
    )

    # Üst Bento Satırı (2 Kart - Görsel 2 referanslı etkileşimli düzen)
    b1, b2 = st.columns([1.45, 1.0], gap="medium")
    with b1:
        gauge = build_gauge_svg("A+")
        b1_html = " ".join(
            line.strip()
            for line in f"""
            <div class="kp-bento kp-bento-top kp-bento-mint" style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:1rem;">
                <div class="kp-gauge-wrap">{gauge}</div>
                <div style="flex:1; min-width:210px;">
                    <div style="font-size:1.15rem; font-weight:800; color:#1B0E58; margin-bottom:0.4rem;">Kredi risk skorunu öğren</div>
                    <div style="font-size:0.9rem; color:#4B5563; line-height:1.5;">Home Credit veri setiyle eğitilmiş XGBoost modeli üzerinden geri ödeme güçlüğü riskini ve sağlık notunu gör.</div>
                </div>
            </div>
            """.splitlines()
            if line.strip()
        )
        st.markdown(b1_html, unsafe_allow_html=True)
    with b2:
        b2_html = " ".join(
            line.strip()
            for line in """
            <div class="kp-bento kp-bento-top kp-bento-lilac" style="display:flex; flex-direction:column; justify-content:space-between;">
                <div>
                    <div class="kp-ai-spark" style="margin-bottom:0.55rem;">✦ AI <span style="font-size:0.75rem; font-weight:700; color:#6D28D9; background:#FFFFFF; padding:2px 8px; border-radius:999px; border:1px solid #DDD6FE;">SHAP Açıklaması</span></div>
                    <div style="font-size:1.15rem; font-weight:800; color:#1B0E58; margin-bottom:0.35rem;">SHAP ile şeffaf rapor yorumu</div>
                    <div style="font-size:0.89rem; color:#4B5563; line-height:1.45;">Kara kutu tahminler yerine kararını hangi değişkenlerin olumlu veya olumsuz etkilediğini keşfet.</div>
                </div>
                <div style="margin-top:0.5rem;">
                    <span class="kp-mini-chip">✓ Ödeme Disiplini</span>
                    <span class="kp-mini-chip">✓ Kart Oranı</span>
                    <span class="kp-mini-chip">✓ Gelir Dengesi</span>
                </div>
            </div>
            """.splitlines()
            if line.strip()
        )
        st.markdown(b2_html, unsafe_allow_html=True)

    st.markdown("<div style='height:0.9rem'></div>", unsafe_allow_html=True)

    # Alt Bento Satırı (3 Eşit Yükseklikli Etkileşimli Kart)
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        c1_html = " ".join(
            line.strip()
            for line in """
            <div class="kp-bento kp-bento-bot kp-bento-peach">
                <div class="kp-mini-limit-box">
                    <div style="display:flex; justify-content:space-between; font-size:0.76rem; font-weight:700; color:#1B0E58; margin-bottom:0.4rem;">
                        <span>Toplam finansal yük</span><span>₺330.000</span>
                    </div>
                    <div style="display:flex; height:7px; border-radius:999px; overflow:hidden; gap:2px; margin-bottom:0.45rem;">
                        <div class="kp-mini-bar-seg" style="width:50%; background:#4F6BFF;"></div>
                        <div class="kp-mini-bar-seg" style="width:35%; background:#E14242;"></div>
                        <div class="kp-mini-bar-seg" style="width:15%; background:#F59E0B;"></div>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-size:0.70rem; color:#5A5872;">
                        <span><b style="color:#4F6BFF;">●</b> Kredi %50</span>
                        <span><b style="color:#E14242;">●</b> Borç %35</span>
                        <span><b style="color:#F59E0B;">●</b> Kart %15</span>
                    </div>
                </div>
                <div style="margin-top:0.85rem;">
                    <div style="font-size:1.08rem; font-weight:800; color:#1B0E58; margin-bottom:0.3rem;">Borç ve limit dengesini gör</div>
                    <div style="font-size:0.86rem; color:#4B5563; line-height:1.45;">Talep ettiğin kredi, mevcut borcun ve kredi kartı borcunun gelirine oranını tek bakışta incele.</div>
                </div>
            </div>
            """.splitlines()
            if line.strip()
        )
        st.markdown(c1_html, unsafe_allow_html=True)
    with c2:
        c2_html = " ".join(
            line.strip()
            for line in """
            <div class="kp-bento kp-bento-bot kp-bento-gray">
                <div style="text-align:center;">
                    <div class="kp-pdf-sheet">
                        <div style="font-size:0.68rem; font-weight:800; color:#7C3AED; letter-spacing:0.05em;">PDF</div>
                        <div style="width:28px; height:3px; background:#DDD6FE; border-radius:2px; margin:4px 0;"></div>
                        <div style="width:20px; height:3px; background:#E5E7EB; border-radius:2px;"></div>
                    </div>
                    <span class="kp-pill-badge kp-pill-violet">Tek Tık Rapor</span>
                </div>
                <div style="margin-top:0.7rem;">
                    <div style="font-size:1.08rem; font-weight:800; color:#1B0E58; margin-bottom:0.3rem;">Raporunu PDF olarak indir</div>
                    <div style="font-size:0.86rem; color:#4B5563; line-height:1.45;">Kadran, SHAP etkenleri ve DiCE alternatif senaryolarını içeren özet raporu indirip sakla.</div>
                </div>
            </div>
            """.splitlines()
            if line.strip()
        )
        st.markdown(c2_html, unsafe_allow_html=True)
    with c3:
        c3_html = " ".join(
            line.strip()
            for line in """
            <div class="kp-bento kp-bento-bot kp-bento-lavender">
                <div class="kp-stack-wrap">
                    <div class="kp-stack-layer kp-stack-back1"></div>
                    <div class="kp-stack-layer kp-stack-back2"></div>
                    <div class="kp-stack-layer kp-stack-front">
                        <span style="font-size:0.78rem; font-weight:800; color:#1B0E58;">DiCE + Banka Eşleşme</span>
                        <span class="kp-pill-badge kp-pill-real" style="font-size:0.70rem; padding:2px 8px;">B+ → A+</span>
                    </div>
                </div>
                <div>
                    <div style="font-size:1.08rem; font-weight:800; color:#1B0E58; margin-bottom:0.3rem;">Alternatif senaryolar ve banka teklifleri</div>
                    <div style="font-size:0.86rem; color:#4B5563; line-height:1.45;">Riskini düşürecek gerçekçi hedefleri ve resmî banka ihtiyaç kredisi maliyetlerini karşılaştır.</div>
                </div>
            </div>
            """.splitlines()
            if line.strip()
        )
        st.markdown(c3_html, unsafe_allow_html=True)

    # 3 Adımlı Süreç (Görsel 3 referanslı)
    st.markdown(
        "<h2 style='text-align:center; color:#1B0E58; font-weight:800; margin:2.4rem 0 1.2rem 0;'>"
        "Dakikalar içinde kredi performansını keşfet</h2>",
        unsafe_allow_html=True,
    )
    s1, s2, s3 = st.columns(3, gap="large")
    steps = [
        ("1. Bilgilerini gir", "4 adımlı sade form ile gelir, kredi talebi ve ödeme geçmişi bilgilerini doldur."),
        ("2. Raporunu incele", "XGBoost risk tahminini, SHAP açıklamalarını ve finansal yük analizini gör."),
        ("3. Senaryo ve teklifleri gör", "DiCE ile riski düşüren adımları keşfet, banka ürünlerini maliyetine göre karşılaştır."),
    ]
    for col, (title, desc) in zip((s1, s2, s3), steps):
        with col:
            st.markdown(
                f"""
                <div style="text-align:center; padding:1rem;">
                    <div style="width:46px; height:46px; border-radius:50%; background:#F3F0FF; color:#7C3AED;
                                display:inline-flex; align-items:center; justify-content:center; font-weight:800; margin-bottom:0.75rem;">
                        {title[0]}
                    </div>
                    <div style="font-size:1.05rem; font-weight:800; color:#1B0E58; margin-bottom:0.35rem;">{title}</div>
                    <div style="font-size:0.88rem; color:#6B7280; line-height:1.5;">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

