"""Görsel 11 ile uyumlu vektörel PDF Kredi Risk Raporu üreticisi."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from fpdf import FPDF

GRADE_RGB = {
    "A+": ((236, 253, 245), (21, 128, 61), 16),
    "A": ((240, 253, 244), (22, 163, 74), 44),
    "B+": ((255, 251, 235), (217, 119, 6), 68),
    "B": ((255, 247, 237), (234, 88, 12), 98),
    "C": ((254, 242, 242), (220, 38, 38), 132),
    "D": ((254, 242, 242), (185, 28, 28), 164),
}

SEGMENT_RGB = [
    (239, 68, 68),
    (249, 115, 22),
    (250, 204, 21),
    (134, 239, 172),
    (22, 163, 74),
]


def _find_unicode_fonts() -> tuple[str | None, str | None]:
    candidates = [
        (
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ),
        (
            "/Library/Fonts/Arial Unicode.ttf",
            "/Library/Fonts/Arial Unicode.ttf",
        ),
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ),
    ]
    for reg, bold in candidates:
        if Path(reg).exists():
            return reg, bold if Path(bold).exists() else reg
    return None, None


def _safe_text(text: str, unicode_ready: bool) -> str:
    # macOS Supplemental Arial.ttf ₺ (\u20ba) glifini içermediği için TL olarak yazılır
    cleaned = text.replace("₺", "TL ")
    if unicode_ready:
        return cleaned
    tr_map = str.maketrans("ğüşöçıİĞÜŞÖÇ•", "gusociIGUSOC-")
    return cleaned.replace("→", "->").translate(tr_map)


def _draw_arc_segment(
    pdf: FPDF,
    cx: float,
    cy: float,
    r: float,
    start_deg: float,
    end_deg: float,
    rgb: tuple[int, int, int],
    width: float = 2.6,
) -> None:
    pdf.set_draw_color(*rgb)
    pdf.set_line_width(width)
    steps = 16
    prev_x: float | None = None
    prev_y: float | None = None
    for i in range(steps + 1):
        ang = math.radians(start_deg + (end_deg - start_deg) * (i / steps))
        x = cx + r * math.cos(ang)
        y = cy - r * math.sin(ang)
        if prev_x is not None and prev_y is not None:
            pdf.line(prev_x, prev_y, x, y)
        prev_x, prev_y = x, y


def generate_credit_report_pdf(
    user_name: str,
    date_str: str,
    prediction: dict[str, Any],
    shap_result: dict[str, Any],
    dice_result: dict[str, Any],
    user_input: dict[str, Any],
) -> bytes:
    """Analiz sonuçlarını Görsel 11 düzenine uygun vektörel PDF bayt dizisi olarak döndürür."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    reg_font, bold_font = _find_unicode_fonts()
    unicode_ready = reg_font is not None
    if unicode_ready:
        pdf.add_font("KPU", "", reg_font)
        pdf.add_font("KPU", "B", bold_font)
        font_family = "KPU"
    else:
        font_family = "Helvetica"

    t = lambda s: _safe_text(str(s), unicode_ready)

    # 1. Üst Başlık
    pdf.set_xy(12, 10)
    pdf.set_font(font_family, "B", 17)
    pdf.set_text_color(27, 14, 88)
    pdf.cell(125, 9, t("KrediPusula Risk Raporu"))
    pdf.set_font(font_family, "B", 12)
    pdf.set_text_color(124, 58, 237)
    pdf.cell(61, 9, t("KrediPusula AI"), align="R")

    # 2. Skor Hero Kartı (Görsel 11 üst kart)
    grade = str(prediction.get("grade", "B+"))
    banner_rgb, grade_rgb, ptr_deg = GRADE_RGB.get(grade, GRADE_RGB["B+"])

    pdf.set_draw_color(229, 231, 235)
    pdf.set_line_width(0.3)
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(12, 22, 186, 48, style="DF", round_corners=True, corner_radius=3.5)

    # Üst pastel banner
    pdf.set_fill_color(*banner_rgb)
    pdf.rect(12.3, 22.3, 185.4, 24, style="F", round_corners=True, corner_radius=3)

    pdf.set_xy(17, 26)
    pdf.set_font(font_family, "B", 13)
    pdf.set_text_color(27, 14, 88)
    pdf.cell(100, 6, t(user_name))
    pdf.set_xy(17, 33)
    pdf.set_font(font_family, "", 9)
    pdf.set_text_color(90, 88, 114)
    pdf.cell(100, 5, t(f"Tarih: {date_str}  |  {prediction['risk_label']}  (%{prediction['default_probability_pct']:.1f} risk)"))

    # Sağda vektörel 5 segmentli yarım daire kadran
    gcx, gcy, gr = 171.0, 42.5, 16.5
    arc_specs = [
        (180, 148, (185, 28, 28)),
        (144, 112, (234, 88, 12)),
        (108, 72, (234, 179, 8)),
        (68, 36, (34, 197, 94)),
        (32, 0, (21, 128, 61)),
    ]
    for s_deg, e_deg, col in arc_specs:
        _draw_arc_segment(pdf, gcx, gcy, gr, s_deg, e_deg, col, width=2.4)

    ptr_rad = math.radians(ptr_deg)
    px = gcx + gr * math.cos(ptr_rad)
    py = gcy - gr * math.sin(ptr_rad)
    pdf.set_fill_color(27, 14, 88)
    pdf.set_draw_color(255, 255, 255)
    pdf.set_line_width(0.6)
    pdf.circle(px, py, radius=1.8, style="FD")

    pdf.set_xy(gcx - 14, 34.5)
    pdf.set_font(font_family, "B", 16)
    pdf.set_text_color(*grade_rgb)
    pdf.cell(28, 8, t(grade), align="C")

    # Alt açıklama bölümü
    pdf.set_xy(17, 49)
    pdf.set_font(font_family, "B", 10)
    pdf.set_text_color(27, 14, 88)
    pdf.cell(125, 5.5, t(f"{prediction['risk_label']} — Puan: {prediction['risk_score']} / 1000"))
    pdf.set_xy(17, 55.5)
    pdf.set_font(font_family, "", 8.6)
    pdf.set_text_color(75, 85, 99)
    pdf.multi_cell(176, 4.2, t(prediction["summary_text"]))

    # 3. Toplam Kredi ve Borç Yükü Dağılımı Kartı (Görsel 11 orta kart)
    credit_amt = max(float(user_input.get("credit_amount", 0.0)), 0.0)
    debt_amt = max(float(user_input.get("existing_debt_total", 0.0)), 0.0)
    cc_amt = max(float(user_input.get("credit_card_balance", 0.0)), 0.0)
    total_load = max(credit_amt + debt_amt + cc_amt, 1.0)
    w_credit = max((credit_amt / total_load) * 176.0, 4.0)
    w_debt = max((debt_amt / total_load) * 176.0, 2.0)
    w_cc = max(176.0 - w_credit - w_debt, 2.0)

    y_bar_card = 74
    pdf.set_draw_color(229, 231, 235)
    pdf.set_line_width(0.3)
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(12, y_bar_card, 186, 30, style="DF", round_corners=True, corner_radius=3.5)

    pdf.set_xy(17, y_bar_card + 3.5)
    pdf.set_font(font_family, "B", 10.5)
    pdf.set_text_color(27, 14, 88)
    pdf.cell(120, 5.5, t("Toplam Kredi ve Borç Yükü Dağılımı"))
    pdf.cell(56, 5.5, t(f"₺{total_load:,.0f}".replace(",", ".")), align="R")

    # 3 renkli yatay çubuk
    bx, by = 17.0, y_bar_card + 11.5
    pdf.set_fill_color(79, 107, 255)
    pdf.rect(bx, by, w_credit - 0.8, 3.8, style="F", round_corners=True, corner_radius=1.5)
    pdf.set_fill_color(225, 66, 66)
    pdf.rect(bx + w_credit, by, w_debt - 0.8, 3.8, style="F", round_corners=True, corner_radius=1.5)
    pdf.set_fill_color(245, 158, 11)
    pdf.rect(bx + w_credit + w_debt, by, w_cc, 3.8, style="F", round_corners=True, corner_radius=1.5)

    pdf.set_xy(17, y_bar_card + 18)
    pdf.set_font(font_family, "", 8.4)
    pdf.set_text_color(55, 65, 81)
    legend = (
        f"Talep Kredi: ₺{credit_amt:,.0f} (%{credit_amt/total_load*100:.1f})   |   "
        f"Mevcut Borç: ₺{debt_amt:,.0f} (%{debt_amt/total_load*100:.1f})   |   "
        f"Kart Borcu: ₺{cc_amt:,.0f} (%{cc_amt/total_load*100:.1f})"
    ).replace(",", ".")
    pdf.cell(176, 5, t(legend))

    # 4. 2x2 SHAP Etken Kartları Izgarası (Görsel 11 alt 4'lü kart düzeni)
    y_grid = 109
    pdf.set_xy(12, y_grid)
    pdf.set_font(font_family, "B", 11)
    pdf.set_text_color(27, 14, 88)
    pdf.cell(186, 6, t("Skorunu Etkileyen Ana Faktörler (SHAP)"))

    cards = shap_result.get("domain_cards", [])[:4]
    card_w, card_h, gap_x, gap_y = 90.5, 44.0, 5.0, 4.5
    grid_start_y = y_grid + 7.5

    for idx, card in enumerate(cards):
        col_i = idx % 2
        row_i = idx // 2
        cx = 12.0 + col_i * (card_w + gap_x)
        cy = grid_start_y + row_i * (card_h + gap_y)

        pdf.set_draw_color(229, 231, 235)
        pdf.set_line_width(0.3)
        pdf.set_fill_color(255, 255, 255)
        pdf.rect(cx, cy, card_w, card_h, style="DF", round_corners=True, corner_radius=3)

        pdf.set_xy(cx + 4, cy + 3.5)
        pdf.set_font(font_family, "B", 9.2)
        pdf.set_text_color(27, 14, 88)
        pdf.cell(66, 5, t(card["title"][:34]))

        c_grade = str(card.get("grade", "B"))
        _, c_rgb, _ = GRADE_RGB.get(c_grade, GRADE_RGB["B"])
        pdf.set_xy(cx + 72, cy + 3.5)
        pdf.set_font(font_family, "B", 9.2)
        pdf.set_text_color(*c_rgb)
        pdf.cell(14, 5, t(c_grade), align="R")

        # 5 segmentli durum çubuğu + aktif nokta
        seg_w = (card_w - 12.0) / 5.0
        level_idx = int(card.get("level_index", 2))
        sy = cy + 11.5
        for s_i, s_rgb in enumerate(SEGMENT_RGB):
            sx = cx + 4.0 + s_i * (seg_w + 1.0)
            if s_i == level_idx:
                pdf.set_fill_color(*s_rgb)
            else:
                # Açık pastel ton
                pdf.set_fill_color(min(s_rgb[0] + 150, 242), min(s_rgb[1] + 150, 242), min(s_rgb[2] + 150, 242))
            pdf.rect(sx, sy, seg_w, 1.5, style="F", round_corners=True, corner_radius=0.6)
            if s_i == level_idx:
                pdf.set_fill_color(*s_rgb)
                pdf.set_draw_color(255, 255, 255)
                pdf.set_line_width(0.5)
                pdf.circle(sx + seg_w / 2.0, sy + 0.75, radius=1.5, style="FD")

        pdf.set_xy(cx + 4, cy + 15.5)
        pdf.set_font(font_family, "", 7.8)
        pdf.set_text_color(75, 85, 99)
        summary_clipped = card["summary_tr"][:155] + ("..." if len(card["summary_tr"]) > 155 else "")
        pdf.multi_cell(card_w - 8, 3.8, t(summary_clipped))

        pdf.set_xy(cx + 4, cy + card_h - 6.5)
        pdf.set_font(font_family, "B", 7.4)
        pdf.set_text_color(107, 114, 128)
        pdf.cell(card_w - 8, 4, t(card["impact_label"]))

    # 5. DiCE Karşı Olgusal Senaryolar
    y_dice = grid_start_y + 2 * card_h + gap_y + 4
    pdf.set_xy(12, y_dice)
    pdf.set_font(font_family, "B", 11)
    pdf.set_text_color(27, 14, 88)
    pdf.cell(186, 6, t("DiCE Alternatif Finansal Senaryolar"))

    y_cur = y_dice + 7
    for sc in dice_result.get("scenarios", [])[:3]:
        pdf.set_draw_color(229, 231, 235)
        pdf.set_fill_color(250, 249, 255)
        pdf.rect(12, y_cur, 186, 14, style="DF", round_corners=True, corner_radius=2.5)
        pdf.set_xy(16, y_cur + 2)
        pdf.set_font(font_family, "B", 8.8)
        pdf.set_text_color(124, 58, 237)
        pdf.cell(
            178,
            4.5,
            t(f"• {sc['title']}  (Risk: %{sc['old_probability_pct']} → %{sc['new_probability_pct']} | Not: {sc['old_grade']} → {sc['new_grade']})"),
        )
        pdf.set_xy(16, y_cur + 7)
        pdf.set_font(font_family, "", 8.0)
        pdf.set_text_color(75, 85, 99)
        pdf.cell(178, 4.5, t(sc["summary_tr"][:118]))
        y_cur += 16

    pdf.set_xy(12, 279)
    pdf.set_font(font_family, "", 7.4)
    pdf.set_text_color(107, 114, 128)
    pdf.multi_cell(
        186,
        3.6,
        t("Bilgilendirme: Bu rapor Home Credit veri seti üzerinde eğitilen XGBoost, SHAP ve DiCE modelleriyle üretilen analitik bir ön değerlendirmedir; banka kredi onayı niteliği taşımaz."),
    )
    return bytes(pdf.output())
