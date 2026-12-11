"""Görsel 9 ile uyumlu 5 segmentli SHAP etken akordeonları."""

from __future__ import annotations

from typing import Any

import streamlit as st

SEGMENT_COLORS = ["#EF4444", "#F97316", "#FACC15", "#86EFAC", "#16A34A"]
BADGE_STYLE = {
    "A+": ("#DCFCE7", "#15803D"),
    "A": ("#DCFCE7", "#16A34A"),
    "B": ("#FEF3C7", "#B45309"),
    "C": ("#FFEDD5", "#C2410C"),
    "D": ("#FEE2E2", "#B91C1C"),
}


def render_shap_factor_accordions(domain_cards: list[dict[str, Any]]) -> None:
    """SHAP değerlerinden türetilen anlaşılır Türkçe faktör akordeonlarını çizer."""
    for idx, card in enumerate(domain_cards):
        grade = card["grade"]
        badge_bg, badge_fg = BADGE_STYLE.get(grade, ("#F3F4F6", "#374151"))
        level_idx = int(card.get("level_index", 2))

        with st.expander(f"{card['title']}  —  Not: {grade}", expanded=(idx == 0)):
            segments_html = []
            for seg_i, color in enumerate(SEGMENT_COLORS):
                opacity = "1.0" if seg_i == level_idx else "0.22"
                dot = (
                    f"<span style='position:absolute; top:-4px; left:50%; transform:translateX(-50%); "
                    f"width:13px; height:13px; border-radius:50%; background:{color}; border:2.5px solid #FFFFFF; "
                    f"box-shadow:0 0 0 1.5px {color};'></span>"
                    if seg_i == level_idx
                    else ""
                )
                segments_html.append(
                    f"<div style='position:relative; flex:1; height:5px; border-radius:999px; background:{color}; opacity:{opacity};'>{dot}</div>"
                )

            acc_html = " ".join(
                line.strip()
                for line in f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.8rem;">
                    <span style="font-size:0.84rem; color:#5A5872;">Net SHAP Katkısı (log-odds): <b>{card['net_shap']:+.3f}</b></span>
                    <span style="background:{badge_bg}; color:{badge_fg}; font-weight:800; font-size:0.82rem; padding:0.2rem 0.65rem; border-radius:999px;">{grade}</span>
                </div>
                <div style="display:flex; gap:6px; align-items:center; margin:0.6rem 0 1rem 0;">
                    {''.join(segments_html)}
                </div>
                <div style="font-size:0.93rem; color:#374151; line-height:1.55; margin-bottom:0.75rem;">
                    {card['summary_tr']}
                </div>
                <span style="display:inline-block; background:#F3F4F6; color:#4B5563; font-size:0.78rem; font-weight:600; padding:0.25rem 0.65rem; border-radius:8px;">
                    {card['impact_label']}
                </span>
                """.splitlines()
                if line.strip()
            )
            st.markdown(acc_html, unsafe_allow_html=True)

