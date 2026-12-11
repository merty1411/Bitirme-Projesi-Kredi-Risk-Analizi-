"""Türkiye bankaları ihtiyaç kredisi karşılaştırma ve kişiselleştirme modülü."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[1] / "data" / "bank_offers_catalog.json"


@dataclass
class LoanCalculation:
    """Vergiler (KKDF + BSMV) ve tahsis ücreti dahil ihtiyaç kredisi maliyet özeti."""

    principal: float
    term_months: int
    nominal_monthly_rate_pct: float
    effective_monthly_rate_pct: float
    monthly_installment: float
    total_installments_payment: float
    allocation_fee_base: float
    allocation_fee_bsmv: float
    allocation_fee_total: float
    total_repayment: float
    total_interest_and_tax: float


def load_bank_catalog(catalog_path: Path = DEFAULT_CATALOG_PATH) -> dict[str, Any]:
    """Kontrollü banka ürün kataloğunu yükler."""
    if not catalog_path.exists():
        raise FileNotFoundError(f"Banka ürün kataloğu bulunamadı: {catalog_path}")
    with catalog_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_bddk_max_term_months(amount: float, catalog: dict[str, Any] | None = None) -> int:
    """BDDK kredi tutarı kademelerine göre yasal azami vade sınırını döndürür."""
    rules = (catalog or {}).get("bddk_term_rules") or [
        {"max_amount": 125000, "max_term_months": 36},
        {"max_amount": 250000, "max_term_months": 24},
        {"max_amount": 100000000, "max_term_months": 12},
    ]
    for rule in sorted(rules, key=lambda r: r["max_amount"]):
        if amount <= float(rule["max_amount"]):
            return int(rule["max_term_months"])
    return 12


def calculate_consumer_loan(
    amount: float,
    term_months: int,
    monthly_interest_rate_pct: float,
    allocation_fee_rate: float = 0.005,
    tax_multiplier: float = 1.30,
    fee_bsmv_rate: float = 0.15,
) -> LoanCalculation:
    """
    Türkiye tüketici kredisi mevzuatına göre (%15 KKDF + %15 BSMV dahil)
    aylık taksit, kredi tahsis ücreti ve toplam geri ödeme tutarını hesaplar.
    """
    p = max(float(amount), 0.0)
    n = max(int(term_months), 1)
    r_nom = max(float(monthly_interest_rate_pct), 0.0)
    r_eff_pct = r_nom * tax_multiplier
    r_eff = r_eff_pct / 100.0

    if r_eff <= 0.0:
        monthly_inst = p / n
    else:
        factor = (1.0 + r_eff) ** n
        monthly_inst = p * (r_eff * factor) / (factor - 1.0)

    total_inst_payment = monthly_inst * n
    fee_base = p * max(float(allocation_fee_rate), 0.0)
    fee_bsmv = fee_base * fee_bsmv_rate
    fee_total = fee_base + fee_bsmv
    total_repayment = total_inst_payment + fee_total
    total_cost = total_repayment - p

    return LoanCalculation(
        principal=round(p, 2),
        term_months=n,
        nominal_monthly_rate_pct=round(r_nom, 2),
        effective_monthly_rate_pct=round(r_eff_pct, 4),
        monthly_installment=round(monthly_inst, 2),
        total_installments_payment=round(total_inst_payment, 2),
        allocation_fee_base=round(fee_base, 2),
        allocation_fee_bsmv=round(fee_bsmv, 2),
        allocation_fee_total=round(fee_total, 2),
        total_repayment=round(total_repayment, 2),
        total_interest_and_tax=round(total_cost, 2),
    )


def resolve_tiered_interest_rate(
    offer: dict[str, Any],
    amount: float,
    term_months: int,
) -> tuple[float, str]:
    """Kredi tutarı ve vadesine göre bankanın ilgili kademe faiz oranını seçer."""
    tiers = offer.get("rate_tiers") or []
    for tier in tiers:
        if amount <= float(tier["max_amount"]) and term_months <= int(tier["max_term"]):
            return float(tier["rate_pct"]), str(tier.get("tier_label", "Referans Kademe"))
    if tiers:
        last = tiers[-1]
        return float(last["rate_pct"]), str(last.get("tier_label", "Üst Kademe"))
    return float(offer["monthly_interest_rate_pct"]), "Referans Başlangıç Oranı"


def get_api_integration_status() -> dict[str, Any]:
    """
    Resmî banka / açık bankacılık API entegrasyon durumunu raporlar.
    Yetkili API anahtarı tanımlı değilse ön onay veya canlı oran çekme iddiasında bulunmaz.
    """
    configured_env = bool(os.getenv("OPEN_BANKING_CLIENT_ID") and os.getenv("OPEN_BANKING_CLIENT_SECRET"))
    return {
        "live_api_connected": configured_env,
        "pre_approval_available": False,
        "mode_label": (
            "Yetkili API + Kontrollü Katalog"
            if configured_env
            else "Kontrollü Resmî Banka Ürün Kataloğu"
        ),
    }


def match_bank_offers(
    user_input: dict[str, Any],
    prediction: dict[str, Any] | None = None,
    segment_filter: str = "Tümü",
    sort_by: str = "monthly_installment",
    only_suitable: bool = False,
    is_demo_context: bool = False,
    catalog_path: Path = DEFAULT_CATALOG_PATH,
) -> dict[str, Any]:
    """
    Kullanıcının talep ettiği tutar, vade, aylık ödeme kapasitesi, mevcut borç durumu
    ve yardımcı XGBoost risk değerlendirmesine göre banka ürünlerini filtreler ve karşılaştırır.
    """
    catalog = load_bank_catalog(catalog_path)
    requested_amount = max(float(user_input.get("credit_amount", 100000.0)), 1000.0)
    requested_term = max(int(user_input.get("credit_term_months", 12)), 1)
    monthly_income = max(float(user_input.get("monthly_income", 30000.0)), 1.0)
    existing_debt = max(float(user_input.get("existing_debt_total", 0.0)), 0.0)
    cc_balance = max(float(user_input.get("credit_card_balance", 0.0)), 0.0)

    # Mevcut borçlardan kaynaklı tahmini aylık servis yükü (36 ay ort. vade + %20 kart asgarisi) + %50 gelir tavanı
    gross_income_ceiling = monthly_income * 0.50
    estimated_existing_monthly_service = (existing_debt / 36.0) + (cc_balance * 0.20)
    estimated_monthly_capacity = max(gross_income_ceiling - estimated_existing_monthly_service, 0.0)

    bddk_max_term = get_bddk_max_term_months(requested_amount, catalog)
    effective_term = min(requested_term, bddk_max_term)
    term_adjusted_by_bddk = effective_term != requested_term

    taxes = catalog.get("legal_taxes", {})
    tax_mult = float(taxes.get("total_tax_multiplier_on_interest", 1.30))
    fee_bsmv = float(taxes.get("allocation_fee_bsmv_rate", 0.15))

    risk_label = (prediction or {}).get("risk_label")
    risk_grade = (prediction or {}).get("grade")
    risk_prob_pct = (prediction or {}).get("default_probability_pct")

    # Risk sınıfına göre temkinli sürdürülebilir aylık taksit bütçesi ve örnek tutar önerisi
    risk_factor = 0.55 if risk_label == "Yüksek Risk" else (0.85 if risk_label == "Orta Risk" else 1.0)
    safe_monthly_budget = estimated_monthly_capacity * risk_factor
    ref_eff_rate = (3.85 / 100.0) * tax_mult
    if safe_monthly_budget > 0 and effective_term > 0:
        annuity_factor = (ref_eff_rate * ((1.0 + ref_eff_rate) ** effective_term)) / (((1.0 + ref_eff_rate) ** effective_term) - 1.0)
        raw_safe_amt = safe_monthly_budget / annuity_factor
        recommended_safe_amount = max(int(round(raw_safe_amt / 5000.0) * 5000), 5000) if raw_safe_amt >= 5000 else 0
    else:
        recommended_safe_amount = 0

    matched: list[dict[str, Any]] = []
    filtered_out: list[dict[str, str]] = []

    for item in catalog.get("offers", []):
        if segment_filter != "Tümü" and item.get("customer_segment") != segment_filter:
            continue

        min_amt = float(item["min_amount"])
        max_amt = float(item["max_amount"])
        if requested_amount < min_amt or requested_amount > max_amt:
            filtered_out.append(
                {
                    "bank_name": item["bank_name"],
                    "product_name": item["product_name"],
                    "reason": f"Tutar aralığı dışı (₺{min_amt:,.0f} - ₺{max_amt:,.0f})".replace(",", "."),
                }
            )
            continue

        bank_term = min(effective_term, int(item["max_term_months"]))
        if bank_term < int(item["min_term_months"]):
            filtered_out.append(
                {
                    "bank_name": item["bank_name"],
                    "product_name": item["product_name"],
                    "reason": f"En az {item['min_term_months']} ay vade gerektirir",
                }
            )
            continue

        applied_rate_pct, rate_tier_label = resolve_tiered_interest_rate(
            item, requested_amount, bank_term
        )
        calc = calculate_consumer_loan(
            amount=requested_amount,
            term_months=bank_term,
            monthly_interest_rate_pct=applied_rate_pct,
            allocation_fee_rate=float(item["allocation_fee_rate"]),
            tax_multiplier=tax_mult,
            fee_bsmv_rate=fee_bsmv,
        )

        fits_capacity = calc.monthly_installment <= estimated_monthly_capacity
        fits_safe_budget = calc.monthly_installment <= safe_monthly_budget
        capacity_ratio = (
            round((calc.monthly_installment / max(estimated_monthly_capacity, 1.0)) * 100.0, 1)
            if estimated_monthly_capacity > 0
            else 999.0
        )

        # Rapor varsa rapor+kapasite bazlı, rapor yoksa yalnızca girilen gelir/taksit kapasitesi bazlı sınıflandır
        has_report = prediction is not None and bool(risk_label)
        if not has_report:
            if fits_capacity:
                suitability_tier = "Ödeme Kapasitesine Uygun"
                suitability_rank = 0
            else:
                suitability_tier = "Taksit Gelire Göre Yüksek"
                suitability_rank = 2
        elif fits_safe_budget and risk_label != "Yüksek Risk":
            suitability_tier = "Raporunuza Uygun"
            suitability_rank = 0
        elif fits_capacity and (risk_label == "Yüksek Risk" or not fits_safe_budget):
            suitability_tier = "Koşullu Uygun"
            suitability_rank = 1
        elif capacity_ratio <= 120.0 and risk_label == "Düşük Risk":
            suitability_tier = "Koşullu Uygun"
            suitability_rank = 1
        else:
            suitability_tier = "Kapasite / Risk Aşımı"
            suitability_rank = 2

        if only_suitable and suitability_rank == 2:
            filtered_out.append(
                {
                    "bank_name": item["bank_name"],
                    "product_name": item["product_name"],
                    "reason": f"Taksit (₺{calc.monthly_installment:,.0f}) rapor bütçenizi aşıyor".replace(",", "."),
                }
            )
            continue

        # Model tahminini YARDIMCI bir değerlendirme olarak ekle (asla banka onayı olarak sunma)
        if risk_label == "Düşük Risk":
            advisory = (
                f"Yapay zekâ ön analizi ({risk_grade}, %{risk_prob_pct} risk): Profiliniz dengeli; "
                "ancak kesin değerlendirme bankaya aittir."
            )
        elif risk_label == "Orta Risk":
            advisory = (
                f"Yapay zekâ ön analizi ({risk_grade}, %{risk_prob_pct} risk): Bankalar ek gelir/teminat veya "
                "daha düşük tutar talep edebilir."
            )
        elif risk_label == "Yüksek Risk":
            advisory = (
                f"Yapay zekâ ön analizi ({risk_grade}, %{risk_prob_pct} risk): Yüksek risk sinyali nedeniyle "
                "başvuru öncesi borç azaltımı veya daha düşük tutar önerilir."
            )
        else:
            advisory = "Kesin faiz oranı ve onay kararı ilgili bankanın resmî incelemesine bağlıdır."

        matched.append(
            {
                **item,
                "monthly_interest_rate_pct": applied_rate_pct,
                "rate_tier_label": rate_tier_label,
                "applied_term_months": bank_term,
                "monthly_installment": calc.monthly_installment,
                "total_repayment": calc.total_repayment,
                "allocation_fee_total": calc.allocation_fee_total,
                "allocation_fee_base": calc.allocation_fee_base,
                "allocation_fee_bsmv": calc.allocation_fee_bsmv,
                "total_interest_and_tax": calc.total_interest_and_tax,
                "effective_monthly_rate_pct": calc.effective_monthly_rate_pct,
                "fits_capacity": fits_capacity,
                "fits_safe_budget": fits_safe_budget,
                "suitability_tier": suitability_tier,
                "suitability_rank": suitability_rank,
                "is_report_recommended": suitability_rank in (0, 1),
                "capacity_usage_pct": capacity_ratio,
                "capacity_status_tr": suitability_tier,
                "model_advisory_note": advisory,
                "is_demo_context": is_demo_context,
            }
        )

    if sort_by == "total_repayment":
        matched.sort(key=lambda x: (x["suitability_rank"], x["total_repayment"]))
    elif sort_by == "interest_rate":
        matched.sort(key=lambda x: (x["suitability_rank"], x["monthly_interest_rate_pct"]))
    else:
        matched.sort(key=lambda x: (x["suitability_rank"], x["monthly_installment"]))

    return {
        "catalog_last_updated": catalog.get("last_updated"),
        "disclaimer_tr": catalog.get("disclaimer_tr"),
        "api_status": get_api_integration_status(),
        "requested_amount": requested_amount,
        "requested_term": requested_term,
        "effective_term": effective_term,
        "bddk_max_term": bddk_max_term,
        "term_adjusted_by_bddk": term_adjusted_by_bddk,
        "estimated_monthly_capacity": round(estimated_monthly_capacity, 2),
        "gross_income_ceiling": round(gross_income_ceiling, 2),
        "safe_monthly_budget": round(safe_monthly_budget, 2),
        "recommended_safe_amount": recommended_safe_amount,
        "estimated_existing_monthly_service": round(estimated_existing_monthly_service, 2),
        "offers": matched,
        "filtered_out": filtered_out,
        "is_demo_context": is_demo_context,
    }

