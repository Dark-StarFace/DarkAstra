"""Import bank/e-wallet CSV into the ledger (heuristic column mapping)."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.db import add_transaction, find_duplicates, list_wallets


@dataclass
class ImportResult:
    added: int = 0
    skipped_dup: int = 0
    skipped_bad: int = 0
    errors: list[str] | None = None


_DATE_KEYS = ("tanggal", "date", "tgl", "waktu", "time", "transaction date", "posting date")
_DESC_KEYS = (
    "keterangan",
    "deskripsi",
    "description",
    "narration",
    "uraian",
    "remark",
    "merchant",
    "note",
    "catatan",
)
_AMOUNT_KEYS = ("nominal", "amount", "jumlah", "nilai", "transaction amount")
_DEBIT_KEYS = ("debit", "keluar", "withdrawal", "db", "pengeluaran")
_CREDIT_KEYS = ("credit", "kredit", "masuk", "deposit", "cr", "pemasukan")
_DIR_KEYS = ("tipe", "type", "arah", "mutasi", "side")
_WALLET_KEYS = ("dompet", "wallet", "rekening", "account", "akun")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _find_col(headers: list[str], keys: tuple[str, ...]) -> Optional[str]:
    norms = {_norm(h): h for h in headers}
    for k in keys:
        if k in norms:
            return norms[k]
    for nh, orig in norms.items():
        for k in keys:
            if k in nh:
                return orig
    return None


def _parse_amount(raw: str) -> Optional[int]:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s or s in {"-", "—"}:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.replace("Rp", "").replace("rp", "").replace("IDR", "").replace("idr", "")
    s = s.replace(" ", "").strip("()")
    # 1.234.567,89 or 1,234,567.89
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s and "." not in s:
        # could be 15000,00 or European
        if re.match(r"^\d+,\d{1,2}$", s):
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    else:
        s = s.replace(",", "")
    try:
        val = float(s)
    except ValueError:
        digits = re.sub(r"[^\d.-]", "", s)
        try:
            val = float(digits)
        except ValueError:
            return None
    n = int(round(abs(val)))
    if n <= 0:
        return None
    return -n if (neg or val < 0) else n


def _parse_date(raw: str) -> Optional[str]:
    s = (raw or "").strip()
    if not s:
        return None
    # already ISO-ish
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y",
        "%d %b %Y",
        "%d %B %Y",
    ):
        try:
            return datetime.strptime(s[:19], fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    # 01/12/26
    for fmt in ("%d/%m/%y", "%d-%m-%y"):
        try:
            return datetime.strptime(s[:8], fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return None


def _guess_direction(
    *,
    amount_signed: Optional[int],
    debit: Optional[int],
    credit: Optional[int],
    dir_raw: str,
) -> tuple[Optional[str], Optional[int]]:
    low = (dir_raw or "").lower()
    if any(x in low for x in ("keluar", "debit", "db", "out", "expense", "pengeluaran")):
        return "expense", abs(debit or amount_signed or 0) or None
    if any(x in low for x in ("masuk", "credit", "cr", "in", "income", "pemasukan")):
        return "income", abs(credit or amount_signed or 0) or None
    if credit and credit > 0 and not debit:
        return "income", credit
    if debit and debit > 0 and not credit:
        return "expense", debit
    if amount_signed is not None:
        if amount_signed < 0:
            return "expense", abs(amount_signed)
        return "expense" if amount_signed > 0 and not credit else "income", abs(amount_signed)
    return None, None


def preview_headers(path: Path) -> list[str]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or [])


def import_bank_csv(
    path: Path,
    *,
    default_wallet: str = "Bank",
    skip_duplicates: bool = True,
    max_rows: int = 5000,
) -> ImportResult:
    path = Path(path)
    result = ImportResult(errors=[])
    wallets = set(list_wallets())

    with open(path, newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(f, dialect=dialect)
        headers = list(reader.fieldnames or [])
        if not headers:
            result.errors.append("CSV tanpa header.")
            return result

        col_date = _find_col(headers, _DATE_KEYS)
        col_desc = _find_col(headers, _DESC_KEYS)
        col_amount = _find_col(headers, _AMOUNT_KEYS)
        col_debit = _find_col(headers, _DEBIT_KEYS)
        col_credit = _find_col(headers, _CREDIT_KEYS)
        col_dir = _find_col(headers, _DIR_KEYS)
        col_wallet = _find_col(headers, _WALLET_KEYS)

        if not col_date:
            result.errors.append("Kolom tanggal tidak ketemu.")
            return result
        if not (col_amount or col_debit or col_credit):
            result.errors.append("Kolom nominal/debit/kredit tidak ketemu.")
            return result

        for i, row in enumerate(reader):
            if i >= max_rows:
                break
            occurred = _parse_date(str(row.get(col_date) or ""))
            if not occurred:
                result.skipped_bad += 1
                continue

            amount_signed = _parse_amount(str(row.get(col_amount) or "")) if col_amount else None
            debit = _parse_amount(str(row.get(col_debit) or "")) if col_debit else None
            credit = _parse_amount(str(row.get(col_credit) or "")) if col_credit else None
            direction, amount = _guess_direction(
                amount_signed=amount_signed,
                debit=debit,
                credit=credit,
                dir_raw=str(row.get(col_dir) or "") if col_dir else "",
            )
            if not direction or not amount:
                # fallback: single amount column as expense
                if amount_signed:
                    direction = "expense" if amount_signed > 0 else "income"
                    amount = abs(amount_signed)
                else:
                    result.skipped_bad += 1
                    continue

            desc = str(row.get(col_desc) or "").strip() if col_desc else ""
            wallet = default_wallet
            if col_wallet:
                w = str(row.get(col_wallet) or "").strip()
                if w:
                    wallet = w if w in wallets else default_wallet

            if skip_duplicates:
                dups = find_duplicates(
                    amount=amount,
                    direction=direction,
                    wallet=wallet,
                    merchant=desc[:80],
                    occurred_at=occurred,
                )
                if dups:
                    result.skipped_dup += 1
                    continue

            add_transaction(
                amount=amount,
                direction=direction,
                wallet=wallet,
                category="Lainnya",
                merchant=desc[:80],
                note=f"Import CSV: {path.name}",
                occurred_at=occurred,
                source="csv",
            )
            result.added += 1

    return result
