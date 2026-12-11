"""Hesap Basit tasarım sistemine sadık global CSS ve tema yardımcıları."""

from __future__ import annotations

import streamlit as st


def inject_global_styles() -> None:
    """Tüm ekranlarda Hesap Basit görsel hiyerarşisini ve yüksek kontrastlı açık temayı uygular."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            color-scheme: light !important;
            --kp-navy: #1B0E58;
            --kp-violet: #7C3AED;
            --kp-violet-soft: #8B5CF6;
            --kp-lavender-bg: #F8F7FC;
            --kp-lavender-pill: #F3F0FF;
            --kp-border: #E5E7EB;
            --kp-muted: #5A5872;
            --kp-text: #1B0E58;
        }

        html, body, [class*="css"], .stApp, .main {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
            background-color: #FFFFFF !important;
            color: #1B0E58 !important;
        }

        /* Metin ve başlık kontrastı (koyu mod ezmesi - inline span renklerini bozmadan) */
        h1, h2, h3, h4, h5, h6 {
            color: #1B0E58;
        }
        p, li, label, [data-testid="stMarkdownContainer"] p,
        [data-testid="stWidgetLabel"] label,
        [data-testid="stWidgetLabel"] p {
            color: #2D2A4A;
        }
        [data-testid="stCaptionContainer"] p,
        [data-testid="stCaptionContainer"] {
            color: #5A5872 !important;
            font-size: 0.86rem !important;
        }

        /* Metrik kartları (Aylık Faiz, Taksit, Toplam Geri Ödeme vb.) */
        [data-testid="stMetricLabel"] p,
        [data-testid="stMetricLabel"] label {
            color: #5A5872 !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
        }
        [data-testid="stMetricValue"] {
            color: #1B0E58 !important;
            font-weight: 800 !important;
        }
        [data-testid="stMetricValue"] div {
            color: #1B0E58 !important;
        }

        /* Streamlit varsayılan üst boşluk ve yan menüyü gizle */
        [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }
        #MainMenu, footer, header[data-testid="stHeader"] {
            visibility: hidden;
            height: 0px;
        }
        .block-container {
            padding-top: 0.9rem !important;
            padding-bottom: 3rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
            max-width: 1380px !important;
        }

        /* Kart konteyneri (st.container(border=True)) */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E5E7EB !important;
            border-radius: 16px !important;
            box-shadow: 0 4px 18px rgba(27, 14, 88, 0.04) !important;
            padding: 1.15rem 1.25rem !important;
            margin-bottom: 0.85rem !important;
        }

        /* Form input, select ve popover açılır menüler (koyu mod koruması) */
        [data-baseweb="input"],
        [data-baseweb="base-input"],
        [data-baseweb="select"] > div,
        [data-testid="stNumberInput"] > div,
        [data-testid="stTextInput"] > div > div {
            background-color: #FFFFFF !important;
            border-color: #D1D5DB !important;
            border-radius: 10px !important;
            color: #1B0E58 !important;
        }
        [data-baseweb="popover"],
        [data-baseweb="popover"] > div,
        [data-baseweb="menu"],
        ul[role="listbox"] {
            background-color: #FFFFFF !important;
            color: #1B0E58 !important;
            border-color: #E5E7EB !important;
        }
        input, textarea, [data-baseweb="select"] span, [data-baseweb="select"] div {
            color: #1B0E58 !important;
            -webkit-text-fill-color: #1B0E58 !important;
            background-color: transparent !important;
        }
        input::placeholder, textarea::placeholder {
            color: #9CA3AF !important;
            -webkit-text-fill-color: #9CA3AF !important;
            opacity: 1 !important;
        }
        [data-testid="stNumberInput"] button {
            background-color: #F8F7FC !important;
            color: #1B0E58 !important;
            border-color: #E5E7EB !important;
        }
        ul[role="listbox"] li, [data-baseweb="menu"] li {
            color: #1B0E58 !important;
            background-color: #FFFFFF !important;
        }
        ul[role="listbox"] li:hover, [data-baseweb="menu"] li:hover {
            background-color: #F3F0FF !important;
        }
        [data-testid="stCheckbox"] label span,
        [data-testid="stSlider"] label,
        [data-testid="stSlider"] div[data-testid="stTickBarMin"],
        [data-testid="stSlider"] div[data-testid="stTickBarMax"] {
            color: #1B0E58 !important;
        }
        [data-testid="stMetricDelta"] svg {
            display: inline-block !important;
        }
        [data-testid="stMetricDelta"] > div {
            font-weight: 700 !important;
        }

        /* Metin taşma koruması */
        div.stButton > button p {
            white-space: nowrap !important;
            font-size: 0.88rem !important;
        }

        /* Birincil butonlar, form gönderim butonları ve link butonları (#1B0E58) */
        div.stButton > button[kind="primary"],
        div.stFormSubmitButton > button[kind="primary"],
        [data-testid="stFormSubmitButton"] button[kind="primary"],
        button[data-testid="stBaseButton-primary"],
        button[data-testid="stBaseButton-primaryFormSubmit"],
        a[data-testid="stBaseLinkButton-primary"],
        a[kind="primary"] {
            background-color: #1B0E58 !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            padding: 0.58rem 1.1rem !important;
            text-decoration: none !important;
            transition: all 0.15s ease !important;
        }
        div.stButton > button[kind="primary"] *,
        div.stFormSubmitButton > button[kind="primary"] *,
        [data-testid="stFormSubmitButton"] button[kind="primary"] *,
        button[data-testid="stBaseButton-primary"] *,
        button[data-testid="stBaseButton-primaryFormSubmit"] *,
        a[data-testid="stBaseLinkButton-primary"] * {
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }
        div.stButton > button[kind="primary"]:hover,
        div.stFormSubmitButton > button[kind="primary"]:hover,
        [data-testid="stFormSubmitButton"] button[kind="primary"]:hover,
        button[data-testid="stBaseButton-primary"]:hover,
        button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
        a[data-testid="stBaseLinkButton-primary"]:hover {
            background-color: #2E1A86 !important;
            color: #FFFFFF !important;
        }

        /* İkincil butonlar, form ikincil butonları & İndirme butonu */
        div.stButton > button[kind="secondary"],
        div.stFormSubmitButton > button[kind="secondary"],
        [data-testid="stFormSubmitButton"] button[kind="secondary"],
        button[data-testid="stBaseButton-secondary"],
        button[data-testid="stBaseButton-secondaryFormSubmit"],
        [data-testid="stDownloadButton"] > button,
        a[data-testid="stBaseLinkButton-secondary"] {
            background-color: #FFFFFF !important;
            color: #1B0E58 !important;
            -webkit-text-fill-color: #1B0E58 !important;
            border: 1px solid #D8D4EC !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            padding: 0.55rem 0.95rem !important;
        }
        div.stButton > button[kind="secondary"] *,
        div.stFormSubmitButton > button[kind="secondary"] *,
        [data-testid="stFormSubmitButton"] button[kind="secondary"] *,
        button[data-testid="stBaseButton-secondary"] *,
        button[data-testid="stBaseButton-secondaryFormSubmit"] *,
        [data-testid="stDownloadButton"] > button * {
            color: #1B0E58 !important;
            -webkit-text-fill-color: #1B0E58 !important;
        }
        div.stButton > button[kind="secondary"]:hover,
        [data-testid="stFormSubmitButton"] button[kind="secondary"]:hover,
        button[data-testid="stBaseButton-secondary"]:hover,
        button[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
        [data-testid="stDownloadButton"] > button:hover {
            border-color: #7C3AED !important;
            background-color: #F3F0FF !important;
        }

        /* Üst navigasyon: genel buton kurallarından sonra yüksek özgüllükle uygulanır */
        div[class*="st-key-nav_"] div.stButton > button,
        div[class*="st-key-pub_nav_"] div.stButton > button,
        div[class*="st-key-nav_"] div.stButton > button[kind="secondary"],
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="secondary"],
        div[class*="st-key-nav_"] div.stButton > button[kind="primary"],
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="primary"] {
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            border-radius: 10px !important;
            padding: 0.42rem 0.48rem !important;
            min-height: 2.25rem !important;
            transition: all 0.15s ease !important;
        }
        div[class*="st-key-nav_"] div.stButton > button *,
        div[class*="st-key-pub_nav_"] div.stButton > button * {
            overflow: visible !important;
            text-overflow: unset !important;
            font-size: 0.87rem !important;
        }
        div[class*="st-key-nav_"] div.stButton > button[kind="secondary"] *,
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="secondary"] * {
            color: #3D3860 !important;
            -webkit-text-fill-color: #3D3860 !important;
            font-weight: 500 !important;
        }
        div[class*="st-key-nav_"] div.stButton > button[kind="secondary"]:hover,
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="secondary"]:hover {
            background-color: #F5F3FF !important;
            border: none !important;
        }
        div[class*="st-key-nav_"] div.stButton > button[kind="secondary"]:hover *,
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="secondary"]:hover * {
            color: #6D28D9 !important;
            -webkit-text-fill-color: #6D28D9 !important;
        }
        div[class*="st-key-nav_"] div.stButton > button[kind="primary"],
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="primary"] {
            background-color: #EDE9FE !important;
            border: none !important;
            padding: 0.42rem 0.65rem !important;
        }
        div[class*="st-key-nav_"] div.stButton > button[kind="primary"]:hover,
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="primary"]:hover {
            background-color: #E2DCFD !important;
            border: none !important;
        }
        div[class*="st-key-nav_"] div.stButton > button[kind="primary"] *,
        div[class*="st-key-nav_"] div.stButton > button[kind="primary"]:hover *,
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="primary"] *,
        div[class*="st-key-pub_nav_"] div.stButton > button[kind="primary"]:hover * {
            color: #1B0E58 !important;
            -webkit-text-fill-color: #1B0E58 !important;
            font-weight: 700 !important;
        }
        /* Sağdaki Hesabım butonu ve misafir Giriş Yap butonu */
        div.st-key-nav_profile div.stButton > button[kind="secondary"] {
            background-color: #F8F7FC !important;
            border: 1px solid #E2DFF0 !important;
            border-radius: 999px !important;
            padding: 0.42rem 0.85rem !important;
        }
        div.st-key-nav_profile div.stButton > button[kind="secondary"] * {
            color: #1B0E58 !important;
            -webkit-text-fill-color: #1B0E58 !important;
            font-weight: 600 !important;
        }
        div.st-key-nav_profile div.stButton > button[kind="secondary"]:hover {
            background-color: #EDE9FE !important;
            border-color: #C4B5FD !important;
        }
        div.st-key-nav_profile div.stButton > button[kind="secondary"]:hover * {
            color: #1B0E58 !important;
            -webkit-text-fill-color: #1B0E58 !important;
        }
        div.st-key-nav_profile div.stButton > button[kind="primary"],
        div.st-key-pub_nav_signin div.stButton > button[kind="primary"] {
            background-color: #1B0E58 !important;
            border: 1px solid #1B0E58 !important;
            border-radius: 999px !important;
            padding: 0.42rem 0.9rem !important;
        }
        div.st-key-nav_profile div.stButton > button[kind="primary"]:hover,
        div.st-key-pub_nav_signin div.stButton > button[kind="primary"]:hover {
            background-color: #2E1A86 !important;
            border: 1px solid #2E1A86 !important;
        }
        div.st-key-nav_profile div.stButton > button[kind="primary"] *,
        div.st-key-nav_profile div.stButton > button[kind="primary"]:hover *,
        div.st-key-pub_nav_signin div.stButton > button[kind="primary"] *,
        div.st-key-pub_nav_signin div.stButton > button[kind="primary"]:hover * {
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            font-weight: 700 !important;
        }

        /* Bilgi / Uyarı kutuları (açık pastel tonlar) */
        [data-testid="stAlert"] {
            background-color: #F5F3FF !important;
            border: 1px solid #DDD6FE !important;
            border-radius: 12px !important;
            color: #1B0E58 !important;
        }
        [data-testid="stAlert"] p, [data-testid="stAlert"] div {
            color: #1B0E58 !important;
        }

        /* Expander (akordeon) */
        [data-testid="stExpander"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E5E7EB !important;
            border-radius: 12px !important;
        }
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {
            color: #1B0E58 !important;
            font-weight: 700 !important;
            background-color: #FFFFFF !important;
        }

        /* Tablo / DataFrame */
        [data-testid="stDataFrame"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E5E7EB !important;
            border-radius: 12px !important;
        }

        /* Özel HTML Kart ve Hero Bileşenleri */
        .kp-hero {
            background: linear-gradient(120deg, #ECE7FF 0%, #F5F2FF 48%, #FFFFFF 100%);
            border-radius: 20px;
            padding: 2.4rem 2.2rem;
            margin-bottom: 1.6rem;
            border: 1px solid #E4DCFF;
        }
        .kp-hero-title {
            font-size: 2.35rem;
            line-height: 1.15;
            font-weight: 800;
            color: #1B0E58 !important;
            margin-bottom: 0.85rem;
            letter-spacing: -0.02em;
        }
        .kp-hero-title span {
            color: #7C3AED !important;
        }
        .kp-hero-sub {
            font-size: 1rem;
            color: #4B5563 !important;
            line-height: 1.55;
            max-width: 560px;
        }

        .kp-card {
            background: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 16px;
            padding: 1.35rem 1.45rem;
            box-shadow: 0 4px 18px rgba(27, 14, 88, 0.04);
            margin-bottom: 0.9rem;
        }
        .kp-bento {
            border-radius: 18px;
            padding: 1.5rem;
            border: 1px solid #E5E7EB;
            height: 100%;
            transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.24s ease, border-color 0.24s ease;
            position: relative;
            overflow: hidden;
        }
        .kp-bento:hover {
            transform: translateY(-5px);
            box-shadow: 0 16px 34px rgba(27, 14, 88, 0.09);
            border-color: #C4B5FD;
        }
        .kp-bento-top {
            min-height: 215px;
        }
        .kp-bento-bot {
            min-height: 245px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .kp-bento-mint {
            background: linear-gradient(135deg, #E8FBF0 0%, #FFFFFF 100%);
        }
        .kp-bento-lilac {
            background: linear-gradient(135deg, #FAF5FF 0%, #F3E8FF 100%);
        }
        .kp-bento-peach {
            background: linear-gradient(135deg, #FFF3F3 0%, #FFFFFF 100%);
        }
        .kp-bento-gray {
            background: linear-gradient(135deg, #F8FAFC 0%, #FFFFFF 100%);
        }
        .kp-bento-lavender {
            background: linear-gradient(135deg, #F3F0FF 0%, #FFFFFF 100%);
        }

        /* Bento kart içi etkileşimli mikro animasyonlar */
        .kp-gauge-wrap svg {
            transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1);
        }
        .kp-bento:hover .kp-gauge-wrap svg {
            transform: scale(1.05);
        }
        .kp-gauge-dot {
            transition: transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
            transform-origin: 110px 102px;
        }
        .kp-bento:hover .kp-gauge-dot {
            transform: rotate(12deg);
        }

        .kp-ai-spark {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 1.25rem;
            font-weight: 800;
            color: #7C3AED;
            transition: transform 0.28s ease;
        }
        .kp-bento:hover .kp-ai-spark {
            transform: scale(1.08);
        }
        .kp-mini-chip {
            display: inline-block;
            font-size: 0.74rem;
            font-weight: 700;
            padding: 0.2rem 0.55rem;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.85);
            border: 1px solid #E9D5FF;
            color: #5B21B6;
            margin-right: 4px;
            margin-top: 4px;
            transition: transform 0.2s ease, background 0.2s ease;
        }
        .kp-bento:hover .kp-mini-chip {
            background: #FFFFFF;
            transform: translateY(-2px);
        }

        .kp-mini-limit-box {
            background: #FFFFFF;
            border: 1px solid #F1E8E8;
            border-radius: 12px;
            padding: 0.7rem 0.85rem;
            box-shadow: 0 3px 10px rgba(27, 14, 88, 0.04);
            transition: transform 0.25s ease;
        }
        .kp-bento:hover .kp-mini-limit-box {
            transform: scale(1.02);
        }
        .kp-mini-bar-seg {
            transition: filter 0.25s ease;
        }
        .kp-bento:hover .kp-mini-bar-seg {
            filter: saturate(1.18);
        }

        .kp-pdf-sheet {
            width: 58px;
            height: 68px;
            margin: 0 auto 0.6rem auto;
            background: #FFFFFF;
            border: 1.5px solid #DDD6FE;
            border-radius: 10px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            box-shadow: 0 6px 14px rgba(124, 58, 237, 0.10);
            transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.25s ease;
        }
        .kp-bento:hover .kp-pdf-sheet {
            transform: translateY(-5px) rotate(-3deg);
            border-color: #7C3AED;
        }

        .kp-stack-wrap {
            position: relative;
            height: 76px;
            margin-bottom: 0.6rem;
        }
        .kp-stack-layer {
            position: absolute;
            left: 8%;
            right: 8%;
            height: 44px;
            border-radius: 10px;
            border: 1px solid #E4DCFF;
            background: #FFFFFF;
            transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.25s ease;
        }
        .kp-stack-back1 {
            top: 4px;
            transform: scale(0.92);
            opacity: 0.65;
            background: #EDE9FE;
        }
        .kp-stack-back2 {
            top: 12px;
            transform: scale(0.96);
            opacity: 0.85;
            background: #F5F3FF;
        }
        .kp-stack-front {
            top: 22px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 0.75rem;
            box-shadow: 0 6px 14px rgba(27, 14, 88, 0.06);
        }
        .kp-bento:hover .kp-stack-back1 {
            transform: translateY(-6px) scale(0.94);
        }
        .kp-bento:hover .kp-stack-back2 {
            transform: translateY(-3px) scale(0.97);
        }
        .kp-bento:hover .kp-stack-front {
            transform: translateY(2px);
        }

        .kp-pill-badge {
            display: inline-block;
            padding: 0.24rem 0.72rem;
            border-radius: 9999px;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .kp-pill-demo {
            background: #FEF3C7;
            color: #92400E !important;
            border: 1px solid #FDE68A;
        }
        .kp-pill-real {
            background: #ECFDF5;
            color: #065F46 !important;
            border: 1px solid #A7F3D0;
        }
        .kp-pill-violet {
            background: #F3F0FF;
            color: #6D28D9 !important;
            border: 1px solid #DDD6FE;
        }

        .kp-progress-track {
            width: 100%;
            height: 7px;
            background: #E9E5FA;
            border-radius: 9999px;
            overflow: hidden;
            margin: 0.5rem 0 1.4rem 0;
        }
        .kp-progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #7C3AED, #8B5CF6);
            border-radius: 9999px;
        }

        /* Mobil uyumluluk */
        @media (max-width: 768px) {
            .kp-hero {
                padding: 1.4rem 1.1rem;
            }
            .kp-hero-title {
                font-size: 1.7rem;
            }
            .block-container {
                padding-left: 0.85rem !important;
                padding-right: 0.85rem !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_try(amount: float) -> str:
    """Tutarı Türkçe para formatında (₺125.000) döndürür."""
    return f"₺{float(amount):,.0f}".replace(",", ".")


def render_clean_table(headers: list[str], rows: list[list[str]]) -> None:
    """Koyu/açık tema çakışmalarından bağımsız, Hesap Basit tarzı temiz HTML tablo çizer."""
    th_html = "".join(
        f"<th style='text-align:left; padding:0.75rem 0.9rem; font-size:0.83rem; font-weight:700; "
        f"color:#1B0E58; background:#F8F7FC; border-bottom:1px solid #E5E7EB;'>{h}</th>"
        for h in headers
    )
    tr_html = []
    for row in rows:
        tds = "".join(
            f"<td style='padding:0.72rem 0.9rem; font-size:0.88rem; color:#2D2A4A; "
            f"border-bottom:1px solid #F1F0F7;'>{cell}</td>"
            for cell in row
        )
        tr_html.append(f"<tr>{tds}</tr>")
    st.markdown(
        f"""
        <div style="overflow-x:auto; border:1px solid #E5E7EB; border-radius:12px; background:#FFFFFF;">
            <table style="width:100%; border-collapse:collapse; background:#FFFFFF;">
                <thead><tr>{th_html}</tr></thead>
                <tbody>{''.join(tr_html)}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )
