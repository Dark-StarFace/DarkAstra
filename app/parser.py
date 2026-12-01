"""Parse Indonesian e-wallet notification text into a draft."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Draft:
    amount: Optional[int] = None
    direction: Optional[str] = None  # expense | income
    wallet: Optional[str] = None
    merchant: str = ""
    category: str = "Lainnya"
    note: str = ""
    occurred_at: str = field(
        default_factory=lambda: datetime.now().replace(microsecond=0).isoformat(sep=" ")
    )
    source: str = "clipboard"
    confidence: dict[str, str] = field(default_factory=dict)  # field -> yakin|ragu
    raw_text: str = ""


_AMOUNT_RE = re.compile(
    r"(?:rp\.?\s*|idr\s*)?([\d]{1,3}(?:[.\s]\d{3})+|\d+)(?:\s*,\s*\d+)?",
    re.IGNORECASE,
)

_WALLET_PATTERNS = [
    (re.compile(r"\bgopay\b|\bgo-?pay\b", re.I), "GoPay"),
    (re.compile(r"\bovo\b", re.I), "OVO"),
    (re.compile(r"\bdana\b", re.I), "Dana"),
    (re.compile(r"\bshopee\s*pay\b|\bspay\b", re.I), "ShopeePay"),
    (re.compile(r"\blink\s*aja\b|\blinkaja\b", re.I), "LinkAja"),
]

_INCOME_KW = (
    "menerima",
    "terima",
    "diterima",
    "refund",
    "dikembalikan",
    "masuk",
    "dari",
    "received",
    "top up berhasil",
    "topup berhasil",
)
_EXPENSE_KW = (
    "dibayar",
    "pembayaran",
    "bayar",
    "transfer ke",
    "ditransfer",
    "keluar",
    "belanja",
    "purchase",
    "paid",
)

_MERCHANT_RE = [
    re.compile(r"(?:ke|di|kepada)\s+([A-Za-z0-9][A-Za-z0-9 &.'-]{1,40})", re.I),
    re.compile(r"(?:dari|from)\s+([A-Za-z0-9][A-Za-z0-9 &.'-]{1,40})", re.I),
]


def _parse_amount(text: str) -> Optional[int]:
    # Prefer matches near Rp / IDR
    preferred = re.finditer(
        r"(?:rp\.?|idr)\s*([\d]{1,3}(?:[.\s]\d{3})+|\d+)",
        text,
        re.IGNORECASE,
    )
    candidates: list[int] = []
    for m in preferred:
        candidates.append(_digits_to_int(m.group(1)))
    if not candidates:
        for m in _AMOUNT_RE.finditer(text):
            n = _digits_to_int(m.group(1))
            if n >= 1000:  # skip tiny noise
                candidates.append(n)
    if not candidates:
        return None
    # Usually the payment amount is the largest plausible figure under 1e9
    plausible = [c for c in candidates if 100 <= c <= 2_000_000_000]
    return max(plausible) if plausible else max(candidates)


def _digits_to_int(raw: str) -> int:
    cleaned = re.sub(r"[^\d]", "", raw)
    return int(cleaned) if cleaned else 0


def _detect_direction(text: str) -> tuple[Optional[str], str]:
    low = text.lower()
    # Order matters: "dari" alone is weak income; pair with menerima
    income_hits = sum(1 for k in _INCOME_KW if k in low)
    expense_hits = sum(1 for k in _EXPENSE_KW if k in low)
    if "menerima" in low or "kamu menerima" in low or "refund" in low:
        return "income", "yakin"
    if "pembayaran" in low or "dibayar" in low or "transfer ke" in low:
        return "expense", "yakin"
    if expense_hits > income_hits:
        return "expense", "ragu"
    if income_hits > expense_hits:
        return "income", "ragu"
    return None, "ragu"


def _detect_wallet(text: str) -> tuple[Optional[str], str]:
    for rx, name in _WALLET_PATTERNS:
        if rx.search(text):
            return name, "yakin"
    return None, "ragu"


def _detect_merchant(text: str, direction: Optional[str]) -> str:
    for rx in _MERCHANT_RE:
        m = rx.search(text)
        if m:
            name = m.group(1).strip(" .,-")
            # Avoid capturing wallet names as merchant
            if name.lower() in {"gopay", "ovo", "dana", "shopeepay", "linkaja", "rp"}:
                continue
            return name[:60]
    return ""


def _guess_category(merchant: str, direction: Optional[str], text: str) -> str:
    low = (merchant + " " + text).lower()
    if any(x in low for x in ("kopi", "makan", "resto", "warung", "kenangan", "mcd")):
        return "Makan"
    if any(x in low for x in ("parkir", "grab", "gojek", "tol", "angkot")):
        return "Transport"
    if any(x in low for x in ("pulsa", "kuota", "data", "xl", "telkomsel")):
        return "Pulsa/Data"
    if direction == "income":
        return "Transfer Masuk"
    return "Lainnya"


def parse_notification_text(text: str, source: str = "clipboard") -> Draft:
    text = (text or "").strip()
    draft = Draft(raw_text=text, source=source)
    if not text:
        draft.confidence = {
            "amount": "ragu",
            "direction": "ragu",
            "wallet": "ragu",
            "merchant": "ragu",
        }
        return draft

    amount = _parse_amount(text)
    direction, dir_conf = _detect_direction(text)
    wallet, wal_conf = _detect_wallet(text)
    merchant = _detect_merchant(text, direction)

    draft.amount = amount
    draft.direction = direction or "expense"
    draft.wallet = wallet
    draft.merchant = merchant
    draft.category = _guess_category(merchant, draft.direction, text)
    draft.note = text.splitlines()[0][:120] if text else ""
    draft.confidence = {
        "amount": "yakin" if amount else "ragu",
        "direction": dir_conf if direction else "ragu",
        "wallet": wal_conf,
        "merchant": "yakin" if merchant else "ragu",
    }
    return draft
