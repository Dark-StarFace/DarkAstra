"""SQLite ledger for DarkAstra."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Iterator, Optional

from app.settings_store import DB_PATH, ensure_app_dir

DEFAULT_WALLETS = (
    "GoPay",
    "OVO",
    "Dana",
    "ShopeePay",
    "LinkAja",
    "Cash",
    "Bank",
    "Other",
)

DEFAULT_CATEGORIES = (
    "Makan",
    "Transport",
    "Pulsa/Data",
    "Belanja",
    "Tagihan",
    "Hiburan",
    "Gaji",
    "Transfer Masuk",
    "Transfer Dompet",
    "Lainnya",
)

SCHEMA_VERSION = "2"


@dataclass
class Transaction:
    id: int
    amount: int
    direction: str  # expense | income | transfer
    wallet: str
    wallet_to: str
    category: str
    merchant: str
    note: str
    occurred_at: str
    source: str
    fingerprint: str = ""


def _connect() -> sqlite3.Connection:
    ensure_app_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = _connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _meta_get(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return str(row["value"]) if row else default


def _meta_set(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )


def _migrate_to_v2(conn: sqlite3.Connection) -> None:
    """Rebuild transactions with transfer + fingerprint support."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(transactions)")}
    if "wallet_to" in cols and "fingerprint" in cols:
        # Still may have old CHECK — rebuild if needed by probing insert
        _meta_set(conn, "schema_version", SCHEMA_VERSION)
        return

    conn.execute("ALTER TABLE transactions RENAME TO transactions_legacy")
    conn.executescript(
        """
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount INTEGER NOT NULL,
            direction TEXT NOT NULL CHECK(direction IN ('expense','income','transfer')),
            wallet TEXT NOT NULL,
            wallet_to TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'Lainnya',
            merchant TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            occurred_at TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'manual',
            fingerprint TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_tx_occurred ON transactions(occurred_at);
        CREATE INDEX IF NOT EXISTS idx_tx_wallet ON transactions(wallet);
        CREATE INDEX IF NOT EXISTS idx_tx_fp ON transactions(fingerprint);
        """
    )
    legacy_cols = {r["name"] for r in conn.execute("PRAGMA table_info(transactions_legacy)")}
    select_wallet_to = "''" if "wallet_to" not in legacy_cols else "COALESCE(wallet_to,'')"
    select_fp = "''" if "fingerprint" not in legacy_cols else "COALESCE(fingerprint,'')"
    conn.execute(
        f"""
        INSERT INTO transactions
        (id, amount, direction, wallet, wallet_to, category, merchant, note,
         occurred_at, source, fingerprint, created_at, updated_at)
        SELECT id, amount, direction, wallet, {select_wallet_to}, category, merchant, note,
               occurred_at, source, {select_fp}, created_at, updated_at
        FROM transactions_legacy
        """
    )
    conn.execute("DROP TABLE transactions_legacy")
    _meta_set(conn, "schema_version", SCHEMA_VERSION)


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS wallets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL DEFAULT 'ewallet',
                archived INTEGER NOT NULL DEFAULT 0,
                sort_order INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                archived INTEGER NOT NULL DEFAULT 0
            );
            """
        )

        tx_exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='transactions'"
        ).fetchone()
        if not tx_exists:
            conn.executescript(
                """
                CREATE TABLE transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    amount INTEGER NOT NULL,
                    direction TEXT NOT NULL CHECK(direction IN ('expense','income','transfer')),
                    wallet TEXT NOT NULL,
                    wallet_to TEXT NOT NULL DEFAULT '',
                    category TEXT NOT NULL DEFAULT 'Lainnya',
                    merchant TEXT NOT NULL DEFAULT '',
                    note TEXT NOT NULL DEFAULT '',
                    occurred_at TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'manual',
                    fingerprint TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            _meta_set(conn, "schema_version", SCHEMA_VERSION)
        else:
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(transactions)")}
            if "wallet_to" not in cols or "fingerprint" not in cols:
                _migrate_to_v2(conn)
            else:
                _meta_set(conn, "schema_version", SCHEMA_VERSION)

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tx_occurred ON transactions(occurred_at)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tx_wallet ON transactions(wallet)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tx_fp ON transactions(fingerprint)"
        )

        for i, name in enumerate(DEFAULT_WALLETS):
            kind = "cash" if name == "Cash" else ("bank" if name == "Bank" else "ewallet")
            conn.execute(
                "INSERT OR IGNORE INTO wallets(name, kind, sort_order) VALUES (?,?,?)",
                (name, kind, i),
            )
        for name in DEFAULT_CATEGORIES:
            conn.execute("INSERT OR IGNORE INTO categories(name) VALUES (?)", (name,))


def list_wallets(include_archived: bool = False) -> list[str]:
    with get_conn() as conn:
        if include_archived:
            rows = conn.execute(
                "SELECT name FROM wallets ORDER BY sort_order, name"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT name FROM wallets WHERE archived=0 ORDER BY sort_order, name"
            ).fetchall()
    return [r["name"] for r in rows]


def list_categories() -> list[str]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT name FROM categories WHERE archived=0 ORDER BY name"
        ).fetchall()
    return [r["name"] for r in rows]


def make_fingerprint(
    *,
    amount: int,
    direction: str,
    wallet: str,
    merchant: str = "",
    occurred_at: Optional[str] = None,
) -> str:
    day = (occurred_at or datetime.now().isoformat(sep=" "))[:10]
    merch = (merchant or "").strip().lower()
    return f"{day}|{direction}|{wallet}|{int(amount)}|{merch}"


def find_duplicates(
    *,
    amount: int,
    direction: str,
    wallet: str,
    merchant: str = "",
    occurred_at: Optional[str] = None,
    exclude_id: Optional[int] = None,
) -> list[Transaction]:
    fp = make_fingerprint(
        amount=amount,
        direction=direction,
        wallet=wallet,
        merchant=merchant,
        occurred_at=occurred_at,
    )
    day = (occurred_at or datetime.now().isoformat(sep=" "))[:10]
    sql = """
        SELECT * FROM transactions
        WHERE direction=? AND wallet=? AND amount=?
          AND date(occurred_at)=date(?)
          AND lower(trim(merchant))=lower(trim(?))
    """
    params: list[Any] = [direction, wallet, int(amount), day, merchant or ""]
    if exclude_id is not None:
        sql += " AND id<>?"
        params.append(exclude_id)
    sql += " ORDER BY id DESC LIMIT 5"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
        # also match exact fingerprint if set
        if not rows:
            rows = conn.execute(
                "SELECT * FROM transactions WHERE fingerprint=? ORDER BY id DESC LIMIT 5",
                (fp,),
            ).fetchall()
    return [_row_to_tx(r) for r in rows]


def add_transaction(
    *,
    amount: int,
    direction: str,
    wallet: str,
    category: str = "Lainnya",
    merchant: str = "",
    note: str = "",
    occurred_at: Optional[str] = None,
    source: str = "manual",
    wallet_to: str = "",
    fingerprint: str = "",
) -> int:
    now = datetime.now().replace(microsecond=0).isoformat(sep=" ")
    occurred = occurred_at or now
    if direction == "transfer":
        category = category or "Transfer Dompet"
    fp = fingerprint or make_fingerprint(
        amount=amount,
        direction=direction,
        wallet=wallet,
        merchant=merchant if direction != "transfer" else f"{wallet}->{wallet_to}",
        occurred_at=occurred,
    )
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO transactions
            (amount, direction, wallet, wallet_to, category, merchant, note,
             occurred_at, source, fingerprint, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                int(amount),
                direction,
                wallet,
                wallet_to or "",
                category or "Lainnya",
                merchant or "",
                note or "",
                occurred,
                source,
                fp,
                now,
                now,
            ),
        )
        return int(cur.lastrowid)


def add_transfer(
    *,
    amount: int,
    wallet_from: str,
    wallet_to: str,
    note: str = "",
    occurred_at: Optional[str] = None,
    source: str = "manual",
) -> int:
    if wallet_from == wallet_to:
        raise ValueError("Dompet asal dan tujuan harus berbeda")
    return add_transaction(
        amount=amount,
        direction="transfer",
        wallet=wallet_from,
        wallet_to=wallet_to,
        category="Transfer Dompet",
        merchant=f"{wallet_from} → {wallet_to}",
        note=note or f"Transfer {wallet_from} → {wallet_to}",
        occurred_at=occurred_at,
        source=source,
    )


def update_transaction(tx_id: int, **fields: Any) -> None:
    allowed = {
        "amount",
        "direction",
        "wallet",
        "wallet_to",
        "category",
        "merchant",
        "note",
        "occurred_at",
        "source",
        "fingerprint",
    }
    sets = []
    vals: list[Any] = []
    for k, v in fields.items():
        if k in allowed:
            sets.append(f"{k}=?")
            vals.append(v)
    if not sets:
        return
    sets.append("updated_at=?")
    vals.append(datetime.now().replace(microsecond=0).isoformat(sep=" "))
    vals.append(tx_id)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE transactions SET {', '.join(sets)} WHERE id=?",
            vals,
        )


def delete_transaction(tx_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM transactions WHERE id=?", (tx_id,))


def _row_to_tx(row: sqlite3.Row) -> Transaction:
    keys = row.keys()
    return Transaction(
        id=row["id"],
        amount=row["amount"],
        direction=row["direction"],
        wallet=row["wallet"],
        wallet_to=row["wallet_to"] if "wallet_to" in keys else "",
        category=row["category"],
        merchant=row["merchant"],
        note=row["note"],
        occurred_at=row["occurred_at"],
        source=row["source"],
        fingerprint=row["fingerprint"] if "fingerprint" in keys else "",
    )


def period_bounds(preset: str, today: Optional[date] = None) -> tuple[str, str]:
    today = today or date.today()
    if preset == "hari":
        start = end = today
    elif preset == "minggu":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif preset == "bulan":
        start = today.replace(day=1)
        if today.month == 12:
            end = date(today.year, 12, 31)
        else:
            end = date(today.year, today.month + 1, 1) - timedelta(days=1)
    elif preset == "tahun":
        start = date(today.year, 1, 1)
        end = date(today.year, 12, 31)
    else:
        return ("1970-01-01", "9999-12-31")
    return (start.isoformat(), end.isoformat())


def query_transactions(
    *,
    wallet: Optional[str] = None,
    preset: str = "bulan",
    direction: Optional[str] = None,
    limit: int = 500,
) -> list[Transaction]:
    start, end = period_bounds(preset)
    sql = """
        SELECT * FROM transactions
        WHERE date(occurred_at) >= date(?) AND date(occurred_at) <= date(?)
    """
    params: list[Any] = [start, end]
    if wallet and wallet != "Semua":
        sql += " AND (wallet=? OR (direction='transfer' AND wallet_to=?))"
        params.extend([wallet, wallet])
    if direction in {"expense", "income", "transfer"}:
        sql += " AND direction=?"
        params.append(direction)
    sql += " ORDER BY occurred_at DESC, id DESC LIMIT ?"
    params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_tx(r) for r in rows]


def summarize(
    *,
    wallet: Optional[str] = None,
    preset: str = "bulan",
) -> dict[str, int]:
    """Income/expense only — transfers excluded from totals."""
    start, end = period_bounds(preset)
    sql = """
        SELECT direction, COALESCE(SUM(amount),0) AS total
        FROM transactions
        WHERE date(occurred_at) >= date(?) AND date(occurred_at) <= date(?)
          AND direction IN ('income','expense')
    """
    params: list[Any] = [start, end]
    if wallet and wallet != "Semua":
        sql += " AND wallet=?"
        params.append(wallet)
    sql += " GROUP BY direction"
    income = expense = 0
    with get_conn() as conn:
        for row in conn.execute(sql, params):
            if row["direction"] == "income":
                income = int(row["total"])
            elif row["direction"] == "expense":
                expense = int(row["total"])
    return {
        "income": income,
        "expense": expense,
        "net": income - expense,
    }


def series_by_day(
    *,
    wallet: Optional[str] = None,
    preset: str = "bulan",
) -> list[tuple[str, int, int]]:
    start, end = period_bounds(preset)
    sql = """
        SELECT date(occurred_at) AS d, direction, COALESCE(SUM(amount),0) AS total
        FROM transactions
        WHERE date(occurred_at) >= date(?) AND date(occurred_at) <= date(?)
          AND direction IN ('income','expense')
    """
    params: list[Any] = [start, end]
    if wallet and wallet != "Semua":
        sql += " AND wallet=?"
        params.append(wallet)
    sql += " GROUP BY d, direction ORDER BY d"
    buckets: dict[str, list[int]] = {}
    with get_conn() as conn:
        for row in conn.execute(sql, params):
            d = row["d"]
            if d not in buckets:
                buckets[d] = [0, 0]
            if row["direction"] == "income":
                buckets[d][0] = int(row["total"])
            elif row["direction"] == "expense":
                buckets[d][1] = int(row["total"])
    return [(d, v[0], v[1]) for d, v in buckets.items()]


def export_csv_rows(
    *,
    wallet: Optional[str] = None,
    preset: str = "bulan",
) -> list[dict[str, Any]]:
    txs = query_transactions(wallet=wallet, preset=preset, limit=10000)
    arah_map = {"income": "Masuk", "expense": "Keluar", "transfer": "Transfer"}
    rows = []
    for t in txs:
        rows.append(
            {
                "id": t.id,
                "tanggal": t.occurred_at,
                "arah": arah_map.get(t.direction, t.direction),
                "nominal": t.amount,
                "dompet": t.wallet,
                "dompet_tujuan": t.wallet_to,
                "kategori": t.category,
                "merchant": t.merchant,
                "catatan": t.note,
                "sumber": t.source,
            }
        )
    return rows
