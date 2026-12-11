"""Türkiye bankalarının resmî sitelerinden alınan orijinal logo bileşeni."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

LOGOS_DIR = Path(__file__).resolve().parents[2] / "assets" / "bank_logos"

# Resmî dosya eşleştirmesi ve koyu/kırmızı zemin gerektiren beyaz logolar için marka arka planı
LOGO_SPECS: dict[str, dict[str, str]] = {
    "qnb_yeni_musteri": {"file": "qnb_yeni_musteri.png", "mime": "image/png", "bg": "transparent", "height": "30px"},
    "enpara_ihtiyac": {"file": "enpara_ihtiyac.svg", "mime": "image/svg+xml", "bg": "transparent", "height": "34px"},
    "akbank_direkt": {"file": "akbank_direkt.svg", "mime": "image/svg+xml", "bg": "transparent", "height": "22px"},
    "garanti_bireysel": {"file": "garanti_bireysel.svg", "mime": "image/svg+xml", "bg": "transparent", "height": "30px"},
    "isbank_aninda": {"file": "isbank_aninda.png", "mime": "image/png", "bg": "#003B8E", "height": "24px"},
    "ziraat_tuketici": {"file": "ziraat_tuketici.png", "mime": "image/png", "bg": "transparent", "height": "28px"},
}


@lru_cache(maxsize=16)
def _load_data_uri(filename: str, mime: str) -> str | None:
    path = LOGOS_DIR / filename
    if not path.exists():
        return None
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def get_bank_logo_svg(offer_id: str, bank_name: str) -> str:
    """Bankanın orijinal logosunu yüksek çözünürlüklü HTML img etiketi olarak döndürür."""
    spec = LOGO_SPECS.get(offer_id)
    if spec:
        uri = _load_data_uri(spec["file"], spec["mime"])
        if uri:
            bg = spec["bg"]
            height = spec["height"]
            if bg != "transparent":
                return (
                    f'<div style="display:inline-flex; align-items:center; background:{bg}; '
                    f'padding:5px 11px; border-radius:8px; height:36px;">'
                    f'<img src="{uri}" alt="{bank_name}" style="height:{height}; width:auto; display:block;"/>'
                    f"</div>"
                )
            return (
                f'<div style="display:inline-flex; align-items:center; height:36px;">'
                f'<img src="{uri}" alt="{bank_name}" style="height:{height}; max-width:170px; width:auto; display:block;"/>'
                f"</div>"
            )
    return f'<div style="font-size:1.05rem; font-weight:800; color:#1B0E58;">{bank_name}</div>'
