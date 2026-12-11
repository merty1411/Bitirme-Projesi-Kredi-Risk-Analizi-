"""13. Gerçek Banka Kredi Teklifleri karşılaştırma ekranı."""

from __future__ import annotations

import importlib
from typing import Any

import streamlit as st

import src.bank_offers as _bank_offers_mod
from app.components.bank_logos import get_bank_logo_svg
from app.components.theme import format_try, render_clean_table
from database import repository as repo


def render_bank_offers_page(user: dict | None, db_path: str) -> None:
    """Türkiye bankalarının ihtiyaç kredisi ürünlerini kişiselleştirip karşılaştırır."""
    st.markdown("<h2 style='color:#1B0E58; font-weight:800;'>Gerçek Banka İhtiyaç Kredisi Teklifleri</h2>", unsafe_allow_html=True)

    active_analysis = st.session_state.get("active_analysis")
    saved_profile = repo.get_financial_profile(user["id"], db_path=db_path) if user else None

    base_input: dict[str, Any] = {}
    if active_analysis:
        base_input = dict(active_analysis.get("input_data", {}))
    elif saved_profile:
        base_input = {k: v for k, v in saved_profile.items() if not k.startswith("_")}

    override_amt = st.session_state.pop("override_bank_amount", None)
    if override_amt is not None:
        st.session_state["bank_req_amount"] = int(min(max(float(override_amt), 5000), 500000))

    default_amount = int(
        st.session_state.get(
            "bank_req_amount",
            min(max(float(base_input.get("credit_amount", 100000)), 5000), 500000),
        )
    )
    default_term = int(base_input.get("credit_term_months", 12))
    if default_term not in [3, 6, 9, 12, 18, 24, 36]:
        default_term = 12
    default_income = int(max(float(base_input.get("monthly_income", 45000)), 5000))
    default_debt = int(max(float(base_input.get("existing_debt_total", 0)), 0))
    default_cc = int(max(float(base_input.get("credit_card_balance", 0)), 0))

    if active_analysis:
        st.info(
            f"**Aktif Raporunuzla Eşleştirme:** Risk Notu **{active_analysis['grade']}** ({active_analysis['risk_label']} — "
            f"%{active_analysis['default_probability']*100:.1f} risk). Teklifler ödeme kapasitenize ve rapor profilinize göre sıralanır."
        )
    else:
        st.info(
            "Henüz oluşturulmuş bir kredi risk raporunuz yok; aşağıdaki teklifler yalnızca girdiğiniz "
            "**kredi tutarı, vade, gelir ve mevcut borç** bilgisine göre hesaplanmaktadır. "
            "Risk skorunuza özel eşleştirme için giriş yapıp analiz başlatabilirsiniz."
        )

    with st.container(border=True):
        f1, f2, f3, f4, f5 = st.columns([1.2, 0.9, 1.1, 1.1, 1.1])
        with f1:
            req_amount = float(
                st.number_input(
                    "Kredi Tutarı (₺)",
                    min_value=5000,
                    max_value=500000,
                    step=5000,
                    value=default_amount,
                    key="bank_req_amount",
                )
            )
        with f2:
            req_term = int(st.selectbox("Vade (Ay)", [3, 6, 9, 12, 18, 24, 36], index=[3, 6, 9, 12, 18, 24, 36].index(default_term)))
        with f3:
            monthly_inc = float(st.number_input("Aylık Net Gelir (₺)", min_value=5000, max_value=2000000, step=1000, value=default_income))
        with f4:
            segment = st.selectbox("Müşteri Koşulu", ["Tümü", "Tüm Bireysel Müşteriler", "Yeni Müşteri"])
        with f5:
            sort_map = {
                "Aylık Taksit (En Düşük)": "monthly_installment",
                "Toplam Geri Ödeme (En Düşük)": "total_repayment",
                "Faiz Oranı (En Düşük)": "interest_rate",
            }
            sort_lbl = st.selectbox("Sıralama", list(sort_map.keys()))

        d1, d2, d3 = st.columns([1.1, 1.1, 2.2])
        with d1:
            existing_debt = float(
                st.number_input(
                    "Mevcut Aktif Kredi Borcu (₺)",
                    min_value=0,
                    max_value=10000000,
                    step=5000,
                    value=default_debt,
                )
            )
        with d2:
            cc_balance = float(
                st.number_input(
                    "Güncel Kredi Kartı Borcu (₺)",
                    min_value=0,
                    max_value=5000000,
                    step=1000,
                    value=default_cc,
                )
            )
        with d3:
            st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
            filter_label = (
                "Yalnızca raporuma ve ödeme kapasiteme tam uygun teklifleri göster"
                if active_analysis
                else "Yalnızca girdiğim gelire / ödeme kapasiteme uygun teklifleri göster"
            )
            only_suitable = st.checkbox(filter_label, value=False)

        query_input = {
            "credit_amount": req_amount,
            "credit_term_months": req_term,
            "monthly_income": monthly_inc,
            "existing_debt_total": existing_debt,
            "credit_card_balance": cc_balance,
        }
        pred_summary = None
        if active_analysis:
            pred_summary = {
                "risk_label": active_analysis["risk_label"],
                "grade": active_analysis["grade"],
                "default_probability_pct": round(active_analysis["default_probability"] * 100.0, 1),
            }

        importlib.reload(_bank_offers_mod)
        result = _bank_offers_mod.match_bank_offers(
            user_input=query_input,
            prediction=pred_summary,
            segment_filter=segment,
            sort_by=sort_map[sort_lbl],
            only_suitable=only_suitable,
        )

    # Veri Kaynağı, Güncellenme Tarihi ve BDDK Şeffaflık Bandı
    m1, m2, m3 = st.columns(3)
    m1.info(f"**Veri Kaynağı:** {result['api_status']['mode_label']}")
    m2.info(f"**Katalog Güncellenme Tarihi:** {result['catalog_last_updated']}")
    m3.info(
        f"**Tahmini Aylık Ödeme Kapasiteniz:** {format_try(result['estimated_monthly_capacity'])} / ay  \n"
        f"Gelir %50 Tavanı: {format_try(result['gross_income_ceiling'])} − "
        f"Mevcut Borç Servisi: {format_try(result['estimated_existing_monthly_service'])}"
    )

    if result["term_adjusted_by_bddk"]:
        st.warning(
            f"BDDK düzenlemesi gereği {format_try(req_amount)} tutarındaki ihtiyaç kredisi için azami yasal vade "
            f"**{result['bddk_max_term']} ay** olduğundan hesaplamalar **{result['effective_term']} ay** üzerinden yapılmıştır."
        )

    st.caption(
        f"⚖️ **Yasal Bilgilendirme:** {result['disclaimer_tr']} "
        "Hesaplamalara %15 KKDF, %15 BSMV ve bankanın belirttiği tahsis ücreti (+%15 BSMV) dahildir. "
        "Kişisel verileriniz izniniz olmadan hiçbir banka ile paylaşılmaz."
    )

    offers = result["offers"]
    if not offers:
        safe_amt = result.get("recommended_safe_amount", 0)
        st.warning(
            f"Seçtiğiniz {format_try(req_amount)} tutarı mevcut gelir ve borç kapasitenize göre taksit sınırını aşıyor. "
            + (
                f"Raporunuza ve ödeme kapasitenize uygun örnek tutar: **{format_try(safe_amt)}**."
                if safe_amt >= 5000
                else "Yukarıdaki sıkı filtre kutusunu kaldırarak tüm banka tekliflerini karşılaştırabilir veya tutarı/borç bilgisini güncelleyebilirsiniz."
            )
        )
        if safe_amt >= 5000:
            if st.button(f"Tutarı {format_try(safe_amt)} Olarak Uygula ve Teklifleri Göster", key="apply_safe_bank_amt_btn", type="primary"):
                st.session_state["override_bank_amount"] = safe_amt
                st.rerun()
        return

    for offer in offers:
        cap_badge_cls = (
            "kp-pill-real"
            if offer.get("suitability_rank", 0) == 0
            else ("kp-pill-demo" if offer.get("suitability_rank", 0) == 1 else "kp-pill-demo")
        )
        logo_svg = get_bank_logo_svg(offer["offer_id"], offer["bank_name"])
        with st.container(border=True):
            c1, c2, c3, c4, c5 = st.columns([1.95, 0.95, 1.05, 1.15, 1.2])
            with c1:
                st.markdown(
                    f"<div style='margin-bottom:0.45rem;'>{logo_svg}</div>"
                    f"<div style='margin-bottom:0.35rem;'>"
                    f"<span class='kp-pill-badge kp-pill-violet'>{offer['campaign_badge']}</span> "
                    f"<span class='kp-pill-badge {cap_badge_cls}'>{offer['capacity_status_tr']}</span>"
                    f"</div>"
                    f"<div style='font-size:1.02rem; font-weight:700; color:#1B0E58; margin-bottom:0.2rem;'>{offer['product_name']}</div>",
                    unsafe_allow_html=True,
                )
                st.caption(f"{offer.get('rate_tier_label', 'Referans Oran')} · Güncelleme: {offer['last_verified_date']}")
            with c2:
                st.metric("Aylık Faiz", f"%{offer['monthly_interest_rate_pct']:.2f}")
                st.caption(f"Vade: {offer['applied_term_months']} Ay")
            with c3:
                st.metric("Aylık Taksit", format_try(offer["monthly_installment"]))
                st.caption("KKDF + BSMV dahil")
            with c4:
                st.metric("Toplam Geri Ödeme", format_try(offer["total_repayment"]))
                st.caption(f"Tahsis Ücreti: {format_try(offer['allocation_fee_total'])}")
            with c5:
                st.link_button(
                    "Resmî Banka Sayfasına Git",
                    url=offer["official_url"],
                    type="primary",
                    use_container_width=True,
                )
                st.caption("Bankaya kendi isteğinizle yönlendirilirsiniz")

            with st.expander("Maliyet Detayları, Koşullar ve Yapay Zekâ Yardımcı Notu"):
                st.write(f"- **Faiz & Vergi Notu:** {offer['rate_note']} (Vergiler dahil fiili aylık maliyet oranı: `%{offer['effective_monthly_rate_pct']:.2f}`)")
                st.write(f"- **Tahsis Ücreti:** {offer['allocation_fee_note']} (Ana ücret: `{format_try(offer['allocation_fee_base'])}`, BSMV: `{format_try(offer['allocation_fee_bsmv'])}`)")
                st.write(f"- **Diğer Maliyetler:** {offer['other_costs_note']}")
                st.write(f"- **Kampanya / Müşteri Koşulu ({offer['customer_segment']}):** {offer['eligibility_conditions_tr']}")
                st.write(f"- **Yardımcı Değerlendirme (Onay Değildir):** {offer['model_advisory_note']}")

    st.markdown("#### Yan Yana Banka Karşılaştırma Tablosu")
    render_clean_table(
        headers=["Banka", "Ürün", "Faiz (%)", "Vade", "Aylık Taksit", "Tahsis Ücreti", "Toplam Geri Ödeme", "Kapasite Durumu"],
        rows=[
            [
                f"<b>{o['bank_name']}</b>",
                o["product_name"],
                f"%{o['monthly_interest_rate_pct']:.2f}",
                f"{o['applied_term_months']} Ay",
                f"<b>{format_try(o['monthly_installment'])}</b>",
                format_try(o["allocation_fee_total"]),
                f"<b>{format_try(o['total_repayment'])}</b>",
                o["capacity_status_tr"],
            ]
            for o in offers
        ],
    )

