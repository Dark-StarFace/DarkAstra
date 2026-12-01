"""Galaxy skins for DarkAstra (Darklyra-compatible token contract)."""

from __future__ import annotations

from typing import TypedDict


class ThemeColors(TypedDict):
    bg: str
    panel: str
    panel2: str
    border: str
    teal: str
    teal_hover: str
    teal_soft: str
    teal_deep: str
    text: str
    muted: str
    accent: str
    star: str
    card_idle: str
    card_selected: str
    income: str
    expense: str
    appearance: str  # light | dark for CTk


# Named galaxy skins (v1)
_SKINS: dict[str, dict[str, str]] = {
    "lyra_night": {
        "label": "Lyra Night",
        "appearance": "dark",
        "bg": "#0B1220",
        "panel": "#111827",
        "panel2": "#1E293B",
        "border": "#334155",
        "teal": "#0D9488",
        "teal_hover": "#14B8A6",
        "teal_soft": "#134E4A",
        "teal_deep": "#0F766E",
        "text": "#E2E8F0",
        "muted": "#94A3B8",
        "accent": "#FB7185",
        "star": "#FFFFFF",
        "card_idle": "#334155",
        "income": "#34D399",
        "expense": "#E07A5F",
    },
    "vega_mint": {
        "label": "Vega Mint",
        "appearance": "dark",
        "bg": "#071512",
        "panel": "#0F1F1C",
        "panel2": "#1A2F2A",
        "border": "#2D4A43",
        "teal": "#10B981",
        "teal_hover": "#34D399",
        "teal_soft": "#064E3B",
        "teal_deep": "#059669",
        "text": "#ECFDF5",
        "muted": "#6EE7B7",
        "accent": "#F472B6",
        "star": "#FFFFFF",
        "card_idle": "#2D4A43",
        "income": "#6EE7B7",
        "expense": "#FB7185",
    },
    "nova_coral": {
        "label": "Nova Ember",
        "appearance": "dark",
        "bg": "#140C0A",
        "panel": "#1C1210",
        "panel2": "#2A1A16",
        "border": "#4A2F28",
        "teal": "#EA580C",
        "teal_hover": "#F97316",
        "teal_soft": "#7C2D12",
        "teal_deep": "#C2410C",
        "text": "#FFF7ED",
        "muted": "#FDBA74",
        "accent": "#F43F5E",
        "star": "#FFFFFF",
        "card_idle": "#4A2F28",
        "income": "#34D399",
        "expense": "#FB7185",
    },
    "nebula_blue": {
        "label": "Nebula Drift",
        "appearance": "dark",
        "bg": "#070B14",
        "panel": "#0C1220",
        "panel2": "#152033",
        "border": "#243447",
        "teal": "#0284C7",
        "teal_hover": "#0EA5E9",
        "teal_soft": "#0C4A6E",
        "teal_deep": "#0369A1",
        "text": "#E0F2FE",
        "muted": "#7DD3FC",
        "accent": "#A78BFA",
        "star": "#FFFFFF",
        "card_idle": "#243447",
        "income": "#38BDF8",
        "expense": "#FB7185",
    },
    "sol_day": {
        "label": "Sol Day",
        "appearance": "light",
        "bg": "#F5F7FB",
        "panel": "#FFFFFF",
        "panel2": "#F0F4FA",
        "border": "#D8E0EC",
        "teal": "#0D9488",
        "teal_hover": "#14B8A6",
        "teal_soft": "#CCFBF1",
        "teal_deep": "#0F766E",
        "text": "#1E293B",
        "muted": "#64748B",
        "accent": "#E07A5F",
        "star": "#FFFFFF",
        "card_idle": "#E2E8F0",
        "income": "#059669",
        "expense": "#DC2626",
    },
}

THEME_IDS = tuple(_SKINS.keys())
THEME_LABELS = {k: v["label"] for k, v in _SKINS.items()}
DEFAULT_THEME = "lyra_night"


def resolve_theme(skin_id: str) -> ThemeColors:
    pack = _SKINS.get(skin_id) or _SKINS[DEFAULT_THEME]
    return ThemeColors(
        bg=pack["bg"],
        panel=pack["panel"],
        panel2=pack["panel2"],
        border=pack["border"],
        teal=pack["teal"],
        teal_hover=pack["teal_hover"],
        teal_soft=pack["teal_soft"],
        teal_deep=pack["teal_deep"],
        text=pack["text"],
        muted=pack["muted"],
        accent=pack["accent"],
        star=pack["star"],
        card_idle=pack["card_idle"],
        card_selected=pack["teal"],
        income=pack["income"],
        expense=pack["expense"],
        appearance=pack["appearance"],
    )
