#!/usr/bin/env python3
"""DarkAstra — buku kas semi-otomatis (Windows)."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any, Optional

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import __version__
from app.backup import create_backup, default_backup_name, inspect_backup, restore_backup
from app.charts import draw_income_expense_bars, format_rp
from app.csv_import import import_bank_csv
from app.db import (
    add_transaction,
    add_transfer,
    delete_transaction,
    export_csv_rows,
    find_duplicates,
    init_db,
    list_categories,
    list_wallets,
    query_transactions,
    series_by_day,
    summarize,
)
from app.ocr import extract_text, ocr_available, ocr_status_message
from app.parser import Draft, parse_notification_text
from app.settings_store import load_settings, save_settings
from app.themes import DEFAULT_THEME, THEME_IDS, THEME_LABELS, resolve_theme
from app.updater import (
    DEFAULT_REPO,
    download_asset,
    fetch_latest,
    pick_assets,
    version_tuple,
)

ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"

# Mutable theme globals
C = resolve_theme(DEFAULT_THEME)


def _register_fonts() -> None:
    try:
        from ctypes import windll

        for name in (
            "Manrope-Bold.ttf",
            "Manrope-SemiBold.ttf",
            "Manrope-Medium.ttf",
            "Inter-Regular.ttf",
            "Inter-Medium.ttf",
            "Inter-SemiBold.ttf",
        ):
            path = FONTS / name
            if path.exists():
                windll.gdi32.AddFontResourceExW(str(path), 0x10, 0)
    except Exception:
        pass


def _font(family: str, size: int, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=family, size=size, weight=weight)


def push_theme(skin_id: str) -> None:
    global C
    C = resolve_theme(skin_id)
    ctk.set_appearance_mode(C["appearance"])


class DarkAstraApp(ctk.CTk):
    def __init__(self) -> None:
        _register_fonts()
        init_db()
        self._settings = load_settings()
        push_theme(str(self._settings.get("theme") or DEFAULT_THEME))
        super().__init__()
        self.title(f"DarkAstra {__version__}")
        self.geometry("1080x720")
        self.minsize(920, 600)
        self.configure(fg_color=C["bg"])

        self._f_title = _font("Manrope", 26, "bold")
        self._f_h2 = _font("Manrope", 15, "bold")
        self._f_body = _font("Inter", 13)
        self._f_small = _font("Inter", 11)
        self._f_btn = _font("Inter", 13, "bold")
        self._f_num = _font("Inter", 18, "bold")

        self.wallet_filter = tk.StringVar(value="Semua")
        self.period_filter = tk.StringVar(value="bulan")
        self.page_var = tk.StringVar(value="Beranda")
        self._draft: Optional[Draft] = None
        self._edit_id: Optional[int] = None
        self._photo_refs: list[Any] = []

        self._build_shell()
        self.show_page("Beranda")
        self.bind_all("<Control-v>", self._on_global_paste)
        self.after(400, self._maybe_check_updates_silent)

    # ── shell ──────────────────────────────────────────────
    def _build_shell(self) -> None:
        self.header = ctk.CTkFrame(self, fg_color=C["panel"], height=64, corner_radius=0)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        left = ctk.CTkFrame(self.header, fg_color="transparent")
        left.pack(side="left", padx=18, pady=10)
        self.brand_lbl = ctk.CTkLabel(
            left, text="✦ DarkAstra", font=self._f_title, text_color=C["teal"]
        )
        self.brand_lbl.pack(side="left")
        self.tag_lbl = ctk.CTkLabel(
            left,
            text="  Dari notif ke kas",
            font=self._f_small,
            text_color=C["muted"],
        )
        self.tag_lbl.pack(side="left", padx=(8, 0), pady=(8, 0))

        right = ctk.CTkFrame(self.header, fg_color="transparent")
        right.pack(side="right", padx=16)
        self.period_seg = ctk.CTkSegmentedButton(
            right,
            values=["hari", "minggu", "bulan", "tahun", "semua"],
            variable=self.period_filter,
            command=self._on_filters_changed,
            font=self._f_small,
            fg_color=C["panel2"],
            selected_color=C["teal"],
            selected_hover_color=C["teal_hover"],
            unselected_color=C["panel2"],
            unselected_hover_color=C["border"],
            text_color=C["text"],
        )
        self.period_seg.pack(side="left", padx=(0, 8))
        self.settings_btn = ctk.CTkButton(
            right,
            text="Pengaturan",
            width=110,
            height=32,
            font=self._f_small,
            fg_color=C["panel2"],
            hover_color=C["border"],
            text_color=C["text"],
            command=self.open_settings,
        )
        self.settings_btn.pack(side="left")

        self.nav = ctk.CTkSegmentedButton(
            self,
            values=["Beranda", "Tambah", "Dompet", "Laporan"],
            variable=self.page_var,
            command=self.show_page,
            font=self._f_btn,
            fg_color=C["panel2"],
            selected_color=C["teal_deep"],
            selected_hover_color=C["teal"],
            unselected_color=C["panel2"],
            unselected_hover_color=C["border"],
            text_color=C["star"],
            height=36,
        )
        self.nav.pack(fill="x", padx=18, pady=(12, 8))

        self.wallet_bar = ctk.CTkScrollableFrame(
            self, fg_color="transparent", height=44, orientation="horizontal"
        )
        self.wallet_bar.pack(fill="x", padx=14)
        self._rebuild_wallet_chips()

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=18, pady=(8, 16))

        self.status = ctk.CTkLabel(
            self, text=ocr_status_message(), font=self._f_small, text_color=C["muted"], anchor="w"
        )
        self.status.pack(fill="x", padx=20, pady=(0, 8))

        self._pages: dict[str, ctk.CTkFrame] = {}
        for name in ("Beranda", "Tambah", "Dompet", "Laporan"):
            fr = ctk.CTkFrame(self.body, fg_color="transparent")
            self._pages[name] = fr
        self._build_home(self._pages["Beranda"])
        self._build_add(self._pages["Tambah"])
        self._build_wallets(self._pages["Dompet"])
        self._build_report(self._pages["Laporan"])

    def _rebuild_wallet_chips(self) -> None:
        for w in self.wallet_bar.winfo_children():
            w.destroy()
        names = ["Semua"] + list_wallets()
        for name in names:
            selected = self.wallet_filter.get() == name
            btn = ctk.CTkButton(
                self.wallet_bar,
                text=name,
                width=84,
                height=30,
                font=self._f_small,
                fg_color=C["teal"] if selected else C["panel2"],
                hover_color=C["teal_hover"] if selected else C["border"],
                text_color=C["star"] if selected else C["text"],
                command=lambda n=name: self._set_wallet(n),
            )
            btn.pack(side="left", padx=4, pady=4)

    def _set_wallet(self, name: str) -> None:
        self.wallet_filter.set(name)
        self._rebuild_wallet_chips()
        self._on_filters_changed()

    def _on_filters_changed(self, *_: Any) -> None:
        page = self.page_var.get()
        if page == "Beranda":
            self.refresh_home()
        elif page == "Laporan":
            self.refresh_report()
        elif page == "Dompet":
            self.refresh_wallets()

    def show_page(self, name: str) -> None:
        self.page_var.set(name)
        for n, fr in self._pages.items():
            fr.pack_forget()
        self._pages[name].pack(fill="both", expand=True)
        if name == "Beranda":
            self.refresh_home()
        elif name == "Tambah":
            self._focus_amount()
        elif name == "Dompet":
            self.refresh_wallets()
        elif name == "Laporan":
            self.refresh_report()

    def set_status(self, text: str) -> None:
        self.status.configure(text=text)

    # ── Beranda ────────────────────────────────────────────
    def _build_home(self, parent: ctk.CTkFrame) -> None:
        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.pack(fill="x")
        self.sum_income = self._stat_card(top, "Pemasukan", "Rp0", C["income"])
        self.sum_expense = self._stat_card(top, "Pengeluaran", "Rp0", C["expense"])
        self.sum_net = self._stat_card(top, "Bersih", "Rp0", C["teal"])
        self.sum_income.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.sum_expense.pack(side="left", expand=True, fill="x", padx=4)
        self.sum_net.pack(side="left", expand=True, fill="x", padx=(8, 0))

        chart_wrap = ctk.CTkFrame(parent, fg_color=C["panel"], corner_radius=12)
        chart_wrap.pack(fill="x", pady=(12, 8))
        ctk.CTkLabel(
            chart_wrap, text="Grafik masuk vs keluar", font=self._f_h2, text_color=C["text"]
        ).pack(anchor="w", padx=14, pady=(10, 0))
        self.chart_canvas = tk.Canvas(
            chart_wrap, height=180, bg=C["panel"], highlightthickness=0
        )
        self.chart_canvas.pack(fill="x", padx=8, pady=8)
        self.chart_canvas.bind("<Configure>", lambda e: self._redraw_chart())

        list_wrap = ctk.CTkFrame(parent, fg_color=C["panel"], corner_radius=12)
        list_wrap.pack(fill="both", expand=True, pady=(4, 0))
        head = ctk.CTkFrame(list_wrap, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(10, 4))
        ctk.CTkLabel(head, text="Transaksi", font=self._f_h2, text_color=C["text"]).pack(
            side="left"
        )
        ctk.CTkButton(
            head,
            text="+ Tambah cepat",
            width=120,
            height=28,
            font=self._f_small,
            fg_color=C["teal"],
            hover_color=C["teal_hover"],
            text_color=C["star"],
            command=lambda: self.show_page("Tambah"),
        ).pack(side="right")
        self.tx_list = ctk.CTkScrollableFrame(list_wrap, fg_color="transparent")
        self.tx_list.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _stat_card(self, parent: ctk.CTkFrame, title: str, value: str, color: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=C["panel"], corner_radius=12, height=88)
        ctk.CTkLabel(card, text=title, font=self._f_small, text_color=C["muted"]).pack(
            anchor="w", padx=14, pady=(12, 0)
        )
        lbl = ctk.CTkLabel(card, text=value, font=self._f_num, text_color=color)
        lbl.pack(anchor="w", padx=14, pady=(2, 12))
        card._value_lbl = lbl  # type: ignore[attr-defined]
        return card

    def refresh_home(self) -> None:
        wallet = self.wallet_filter.get()
        preset = self.period_filter.get()
        s = summarize(wallet=wallet, preset=preset)
        self.sum_income._value_lbl.configure(text=format_rp(s["income"]), text_color=C["income"])  # type: ignore
        self.sum_expense._value_lbl.configure(text=format_rp(s["expense"]), text_color=C["expense"])  # type: ignore
        self.sum_net._value_lbl.configure(text=format_rp(s["net"]), text_color=C["teal"])  # type: ignore
        self._redraw_chart()
        for w in self.tx_list.winfo_children():
            w.destroy()
        txs = query_transactions(wallet=wallet, preset=preset, limit=80)
        if not txs:
            ctk.CTkLabel(
                self.tx_list,
                text="Belum ada transaksi di filter ini.",
                font=self._f_body,
                text_color=C["muted"],
            ).pack(pady=20)
            return
        for tx in txs:
            self._tx_row(self.tx_list, tx)

    def _redraw_chart(self) -> None:
        if not hasattr(self, "chart_canvas"):
            return
        series = series_by_day(
            wallet=self.wallet_filter.get(), preset=self.period_filter.get()
        )
        draw_income_expense_bars(
            self.chart_canvas,
            series,
            income_color=C["income"],
            expense_color=C["expense"],
            bg=C["panel"],
            text_color=C["muted"],
            muted=C["muted"],
        )

    def _tx_row(self, parent: ctk.CTkFrame, tx: Any) -> None:
        row = ctk.CTkFrame(parent, fg_color=C["panel2"], corner_radius=8, height=52)
        row.pack(fill="x", pady=3, padx=4)
        if tx.direction == "income":
            sign, color = "+", C["income"]
        elif tx.direction == "transfer":
            sign, color = "⇄", C["teal"]
        else:
            sign, color = "−", C["expense"]
        title = tx.merchant or tx.category or "(tanpa nama)"
        if tx.direction == "transfer" and tx.wallet_to:
            meta_wallet = f"{tx.wallet} → {tx.wallet_to}"
        else:
            meta_wallet = tx.wallet
        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=10, pady=6)
        ctk.CTkLabel(left, text=title, font=self._f_body, text_color=C["text"], anchor="w").pack(
            anchor="w"
        )
        ctk.CTkLabel(
            left,
            text=f"{meta_wallet} · {tx.category} · {tx.occurred_at[:16]}",
            font=self._f_small,
            text_color=C["muted"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            row,
            text=f"{sign}{format_rp(tx.amount)}",
            font=self._f_btn,
            text_color=color,
        ).pack(side="right", padx=(0, 8))
        ctk.CTkButton(
            row,
            text="Hapus",
            width=56,
            height=28,
            font=self._f_small,
            fg_color=C["border"],
            hover_color=C["accent"],
            text_color=C["text"],
            command=lambda i=tx.id: self._delete_tx(i),
        ).pack(side="right", padx=4, pady=8)

    def _delete_tx(self, tx_id: int) -> None:
        if messagebox.askyesno("Hapus", "Hapus transaksi ini?"):
            delete_transaction(tx_id)
            self.refresh_home()
            self.set_status("Transaksi dihapus.")

    # ── Tambah ─────────────────────────────────────────────
    def _build_add(self, parent: ctk.CTkFrame) -> None:
        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        form = ctk.CTkFrame(grid, fg_color=C["panel"], corner_radius=12)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(form, text="Input cepat", font=self._f_h2, text_color=C["text"]).pack(
            anchor="w", padx=16, pady=(14, 6)
        )

        self.amount_var = tk.StringVar()
        self.dir_var = tk.StringVar(value="Keluar")
        self.wallet_var = tk.StringVar(
            value=str(self._settings.get("last_wallet") or "GoPay")
        )
        self.wallet_to_var = tk.StringVar(value="OVO")
        self.category_var = tk.StringVar(value="Makan")
        self.merchant_var = tk.StringVar()
        self.note_var = tk.StringVar()

        ctk.CTkLabel(form, text="Nominal (Rp)", font=self._f_small, text_color=C["muted"]).pack(
            anchor="w", padx=16
        )
        self.amount_entry = ctk.CTkEntry(
            form,
            textvariable=self.amount_var,
            font=self._f_num,
            height=44,
            fg_color=C["panel2"],
            border_color=C["border"],
            text_color=C["text"],
        )
        self.amount_entry.pack(fill="x", padx=16, pady=(2, 6))
        self.amount_entry.bind("<Return>", lambda e: self._save_manual())

        chips = ctk.CTkFrame(form, fg_color="transparent")
        chips.pack(fill="x", padx=12, pady=(0, 8))
        for label, val in (("10rb", 10000), ("15rb", 15000), ("25rb", 25000), ("50rb", 50000)):
            ctk.CTkButton(
                chips,
                text=label,
                width=64,
                height=28,
                font=self._f_small,
                fg_color=C["panel2"],
                hover_color=C["teal_soft"],
                text_color=C["text"],
                command=lambda v=val: self.amount_var.set(str(v)),
            ).pack(side="left", padx=3)

        row2 = ctk.CTkFrame(form, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=4)
        ctk.CTkSegmentedButton(
            row2,
            values=["Keluar", "Masuk", "Transfer"],
            variable=self.dir_var,
            command=self._on_dir_changed,
            font=self._f_small,
            width=280,
            fg_color=C["panel2"],
            selected_color=C["teal"],
            selected_hover_color=C["teal_hover"],
            unselected_color=C["panel2"],
            text_color=C["text"],
        ).pack(side="left")

        self.wallet_menu = ctk.CTkOptionMenu(
            form,
            values=list_wallets(),
            variable=self.wallet_var,
            fg_color=C["panel2"],
            button_color=C["teal_deep"],
            button_hover_color=C["teal"],
            text_color=C["text"],
            font=self._f_body,
        )
        self.wallet_menu.pack(fill="x", padx=16, pady=6)
        self.wallet_to_label = ctk.CTkLabel(
            form, text="Dompet tujuan (transfer)", font=self._f_small, text_color=C["muted"]
        )
        self.wallet_to_menu = ctk.CTkOptionMenu(
            form,
            values=list_wallets(),
            variable=self.wallet_to_var,
            fg_color=C["panel2"],
            button_color=C["teal_deep"],
            button_hover_color=C["teal"],
            text_color=C["text"],
            font=self._f_body,
        )
        self._on_dir_changed(self.dir_var.get())
        self.category_menu = ctk.CTkOptionMenu(
            form,
            values=list_categories(),
            variable=self.category_var,
            fg_color=C["panel2"],
            button_color=C["teal_deep"],
            button_hover_color=C["teal"],
            text_color=C["text"],
            font=self._f_body,
        )
        self.category_menu.pack(fill="x", padx=16, pady=6)
        ctk.CTkEntry(
            form,
            textvariable=self.merchant_var,
            placeholder_text="Merchant / penerima",
            fg_color=C["panel2"],
            border_color=C["border"],
            text_color=C["text"],
            font=self._f_body,
        ).pack(fill="x", padx=16, pady=4)
        ctk.CTkEntry(
            form,
            textvariable=self.note_var,
            placeholder_text="Catatan",
            fg_color=C["panel2"],
            border_color=C["border"],
            text_color=C["text"],
            font=self._f_body,
        ).pack(fill="x", padx=16, pady=4)

        templates = ctk.CTkFrame(form, fg_color="transparent")
        templates.pack(fill="x", padx=12, pady=8)
        for name, amount, cat in (
            ("Makan 15rb", 15000, "Makan"),
            ("Parkir 5rb", 5000, "Transport"),
            ("Pulsa 25rb", 25000, "Pulsa/Data"),
        ):
            ctk.CTkButton(
                templates,
                text=name,
                width=100,
                height=28,
                font=self._f_small,
                fg_color=C["teal_soft"],
                hover_color=C["teal"],
                text_color=C["text"],
                command=lambda a=amount, c=cat, n=name: self._apply_template(a, c, n),
            ).pack(side="left", padx=3)

        ctk.CTkButton(
            form,
            text="Simpan transaksi",
            height=40,
            font=self._f_btn,
            fg_color=C["teal"],
            hover_color=C["teal_hover"],
            text_color=C["star"],
            command=self._save_manual,
        ).pack(fill="x", padx=16, pady=(8, 16))

        # Capture / draft panel
        cap = ctk.CTkFrame(grid, fg_color=C["panel"], corner_radius=12)
        cap.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(
            cap, text="Tangkap notif", font=self._f_h2, text_color=C["text"]
        ).pack(anchor="w", padx=16, pady=(14, 4))
        ctk.CTkLabel(
            cap,
            text="Paste teks (Ctrl+V) · drop/pilih screenshot · konfirmasi dulu",
            font=self._f_small,
            text_color=C["muted"],
        ).pack(anchor="w", padx=16)

        self.drop_zone = ctk.CTkFrame(
            cap, fg_color=C["panel2"], border_width=2, border_color=C["teal"], corner_radius=12, height=120
        )
        self.drop_zone.pack(fill="x", padx=16, pady=10)
        self.drop_zone.pack_propagate(False)
        ctk.CTkLabel(
            self.drop_zone,
            text="Tempeli teks notif di sini\natau pilih gambar screenshot",
            font=self._f_body,
            text_color=C["muted"],
            justify="center",
        ).pack(expand=True)

        actions = ctk.CTkFrame(cap, fg_color="transparent")
        actions.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkButton(
            actions,
            text="Paste teks",
            width=100,
            fg_color=C["teal_deep"],
            hover_color=C["teal"],
            command=self._paste_text_draft,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            actions,
            text="Pilih gambar",
            width=110,
            fg_color=C["panel2"],
            hover_color=C["border"],
            text_color=C["text"],
            command=self._pick_image_ocr,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            actions,
            text="Sample tes",
            width=100,
            fg_color=C["panel2"],
            hover_color=C["border"],
            text_color=C["text"],
            command=self._load_sample_menu,
        ).pack(side="left", padx=4)

        self.draft_box = ctk.CTkTextbox(
            cap, height=140, fg_color=C["panel2"], text_color=C["text"], font=self._f_small
        )
        self.draft_box.pack(fill="both", expand=True, padx=16, pady=6)

        draft_btns = ctk.CTkFrame(cap, fg_color="transparent")
        draft_btns.pack(fill="x", padx=12, pady=(4, 14))
        ctk.CTkButton(
            draft_btns,
            text="Isi form dari draft",
            fg_color=C["teal"],
            hover_color=C["teal_hover"],
            text_color=C["star"],
            command=self._apply_draft_to_form,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            draft_btns,
            text="Simpan draft",
            fg_color=C["teal_deep"],
            hover_color=C["teal"],
            command=self._save_draft_direct,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            draft_btns,
            text="Buang",
            fg_color=C["border"],
            hover_color=C["accent"],
            text_color=C["text"],
            command=self._clear_draft,
        ).pack(side="left", padx=4)

    def _focus_amount(self) -> None:
        try:
            self.amount_entry.focus_set()
        except Exception:
            pass

    def _apply_template(self, amount: int, category: str, note: str) -> None:
        self.amount_var.set(str(amount))
        self.dir_var.set("Keluar")
        self._on_dir_changed("Keluar")
        self.category_var.set(category)
        self.merchant_var.set(note)
        self._focus_amount()

    def _on_dir_changed(self, value: str | None = None) -> None:
        is_transfer = (value or self.dir_var.get()) == "Transfer"
        if is_transfer:
            self.wallet_to_label.pack(anchor="w", padx=16, pady=(4, 0))
            self.wallet_to_menu.pack(fill="x", padx=16, pady=6)
        else:
            self.wallet_to_label.pack_forget()
            self.wallet_to_menu.pack_forget()

    def _parse_amount_field(self) -> Optional[int]:
        raw = self.amount_var.get().strip().replace(".", "").replace(",", "").replace(" ", "")
        raw = raw.lower().replace("rp", "").replace("rb", "000")
        if not raw:
            return None
        try:
            return int(raw)
        except ValueError:
            return None

    def _direction_value(self) -> str:
        label = self.dir_var.get()
        if label == "Masuk":
            return "income"
        if label == "Transfer":
            return "transfer"
        return "expense"

    def _confirm_not_duplicate(
        self,
        *,
        amount: int,
        direction: str,
        wallet: str,
        merchant: str = "",
    ) -> bool:
        dups = find_duplicates(
            amount=amount, direction=direction, wallet=wallet, merchant=merchant
        )
        if not dups:
            return True
        sample = dups[0]
        return messagebox.askyesno(
            "Mirip transaksi yang ada",
            "Kelihatannya sudah ada transaksi mirip hari ini:\n\n"
            f"• {format_rp(sample.amount)} · {sample.wallet} · {sample.merchant or sample.category}\n"
            f"  {sample.occurred_at}\n\n"
            "Simpan tetap?",
        )

    def _save_manual(self) -> None:
        amount = self._parse_amount_field()
        if not amount or amount <= 0:
            messagebox.showwarning("Nominal", "Isi nominal yang valid.")
            return
        wallet = self.wallet_var.get()
        direction = self._direction_value()
        merchant = self.merchant_var.get().strip()
        note = self.note_var.get().strip()

        if direction == "transfer":
            wallet_to = self.wallet_to_var.get()
            if wallet == wallet_to:
                messagebox.showwarning("Transfer", "Pilih dua dompet yang berbeda.")
                return
            if not self._confirm_not_duplicate(
                amount=amount,
                direction="transfer",
                wallet=wallet,
                merchant=f"{wallet} → {wallet_to}",
            ):
                return
            add_transfer(
                amount=amount,
                wallet_from=wallet,
                wallet_to=wallet_to,
                note=note,
                source="manual",
            )
            save_settings({"last_wallet": wallet})
            self._settings["last_wallet"] = wallet
            self.amount_var.set("")
            self.note_var.set("")
            self.set_status(f"Transfer {format_rp(amount)}: {wallet} → {wallet_to}")
            self.show_page("Beranda")
            return

        if not self._confirm_not_duplicate(
            amount=amount, direction=direction, wallet=wallet, merchant=merchant
        ):
            return
        add_transaction(
            amount=amount,
            direction=direction,
            wallet=wallet,
            category=self.category_var.get(),
            merchant=merchant,
            note=note,
            source="manual",
        )
        save_settings({"last_wallet": wallet})
        self._settings["last_wallet"] = wallet
        self.amount_var.set("")
        self.merchant_var.set("")
        self.note_var.set("")
        self.set_status(f"Tersimpan: {format_rp(amount)} · {wallet}")
        self.show_page("Beranda")

    def _paste_text_draft(self) -> None:
        try:
            text = self.clipboard_get()
        except tk.TclError:
            text = ""
        if not text.strip():
            messagebox.showinfo("Clipboard", "Clipboard kosong. Copy teks notif dulu.")
            return
        self._set_draft(parse_notification_text(text, source="clipboard"))

    def _on_global_paste(self, _event: Any = None) -> str:
        if self.page_var.get() != "Tambah":
            return ""
        # If focus is on amount entry, let default paste happen for numbers
        focus = self.focus_get()
        if focus == self.amount_entry:
            return ""
        try:
            clip = self.clipboard_get()
        except tk.TclError:
            return "break"
        # Image paste via pillow grab is limited on Windows; try text first
        if clip and len(clip.strip()) > 0 and not clip.strip().isdigit():
            self._set_draft(parse_notification_text(clip, source="clipboard"))
            return "break"
        return ""

    def _pick_image_ocr(self) -> None:
        path = filedialog.askopenfilename(
            title="Pilih screenshot notif",
            filetypes=[("Gambar", "*.png;*.jpg;*.jpeg;*.webp;*.bmp"), ("Semua", "*.*")],
        )
        if not path:
            return
        self._ocr_path(Path(path))

    def _ocr_path(self, path: Path) -> None:
        if not ocr_available():
            # Still allow synthetic: if accompanying .txt exists
            txt = path.with_suffix(".txt")
            if txt.exists():
                self._set_draft(
                    parse_notification_text(txt.read_text(encoding="utf-8"), source="ocr")
                )
                self.set_status("OCR engine belum ada — pakai file teks sample.")
                return
            messagebox.showwarning(
                "OCR",
                "Tesseract belum terpasang.\n"
                "Install Tesseract OCR, atau paste teks notif / pakai sample .txt.",
            )
            return
        text = extract_text(path)
        if not text.strip():
            messagebox.showwarning("OCR", "Tidak ada teks terbaca dari gambar.")
            return
        self._set_draft(parse_notification_text(text, source="ocr"))
        self.set_status(f"OCR selesai: {path.name}")

    def _load_sample_menu(self) -> None:
        sample_dir = ROOT / "Referensi" / "Sample Notif"
        files = sorted(sample_dir.glob("*.txt"))
        if not files:
            messagebox.showinfo("Sample", "Belum ada sample di Referensi/Sample Notif/")
            return
        # Cycle / pick first via simple dialog
        names = [f.name for f in files]
        pick = filedialog.askopenfilename(
            title="Pilih sample teks",
            initialdir=str(sample_dir),
            filetypes=[("Teks", "*.txt")],
        )
        if not pick:
            return
        text = Path(pick).read_text(encoding="utf-8")
        self._set_draft(parse_notification_text(text, source="clipboard"))
        # Also try sibling png if present
        png = Path(pick).with_suffix(".png")
        if png.exists() and ocr_available():
            ocr_text = extract_text(png)
            if ocr_text.strip():
                self._set_draft(parse_notification_text(ocr_text, source="ocr"))
                self.set_status(f"Sample OCR: {png.name}")
                return
        self.set_status(f"Sample dimuat: {Path(pick).name}")

    def _set_draft(self, draft: Draft) -> None:
        self._draft = draft
        conf = draft.confidence
        lines = [
            "=== DRAFT (belum disimpan) ===",
            f"Nominal : {format_rp(draft.amount) if draft.amount else '(ragu)'}  [{conf.get('amount','ragu')}]",
            f"Arah    : {draft.direction or '-'}  [{conf.get('direction','ragu')}]",
            f"Dompet  : {draft.wallet or '(pilih manual)'}  [{conf.get('wallet','ragu')}]",
            f"Merchant: {draft.merchant or '-'}  [{conf.get('merchant','ragu')}]",
            f"Kategori: {draft.category}",
            "",
            "--- teks ---",
            draft.raw_text[:800],
        ]
        self.draft_box.delete("1.0", "end")
        self.draft_box.insert("1.0", "\n".join(lines))

    def _apply_draft_to_form(self) -> None:
        if not self._draft:
            messagebox.showinfo("Draft", "Belum ada draft.")
            return
        d = self._draft
        if d.amount:
            self.amount_var.set(str(d.amount))
        if d.direction:
            self.dir_var.set("Masuk" if d.direction == "income" else "Keluar")
        if d.wallet:
            self.wallet_var.set(d.wallet)
        if d.category:
            self.category_var.set(d.category)
        self.merchant_var.set(d.merchant or "")
        self.note_var.set(d.note or "")
        self.set_status("Draft diisi ke form — cek lalu Simpan.")

    def _save_draft_direct(self) -> None:
        if not self._draft or not self._draft.amount:
            messagebox.showwarning("Draft", "Draft belum punya nominal. Isi form manual.")
            return
        d = self._draft
        wallet = d.wallet or self.wallet_var.get() or "Other"
        direction = d.direction or "expense"
        merchant = d.merchant or ""
        if not self._confirm_not_duplicate(
            amount=int(d.amount),
            direction=direction,
            wallet=wallet,
            merchant=merchant,
        ):
            return
        add_transaction(
            amount=int(d.amount),
            direction=direction,
            wallet=wallet,
            category=d.category or "Lainnya",
            merchant=merchant,
            note=d.note or "",
            occurred_at=d.occurred_at,
            source=d.source or "clipboard",
        )
        save_settings({"last_wallet": wallet})
        self._clear_draft()
        self.set_status(f"Draft disimpan: {format_rp(int(d.amount))}")
        self.show_page("Beranda")

    def _clear_draft(self) -> None:
        self._draft = None
        self.draft_box.delete("1.0", "end")

    # ── Dompet ─────────────────────────────────────────────
    def _build_wallets(self, parent: ctk.CTkFrame) -> None:
        ctk.CTkLabel(
            parent,
            text="Ringkasan per e-wallet (mengikuti filter periode)",
            font=self._f_h2,
            text_color=C["text"],
        ).pack(anchor="w", pady=(0, 8))
        self.wallet_cards = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self.wallet_cards.pack(fill="both", expand=True)

    def refresh_wallets(self) -> None:
        for w in self.wallet_cards.winfo_children():
            w.destroy()
        preset = self.period_filter.get()
        for name in list_wallets():
            s = summarize(wallet=name, preset=preset)
            card = ctk.CTkFrame(self.wallet_cards, fg_color=C["panel"], corner_radius=12)
            card.pack(fill="x", pady=5)
            ctk.CTkLabel(card, text=name, font=self._f_h2, text_color=C["teal"]).pack(
                anchor="w", padx=14, pady=(10, 2)
            )
            ctk.CTkLabel(
                card,
                text=f"Masuk {format_rp(s['income'])}   ·   Keluar {format_rp(s['expense'])}   ·   Bersih {format_rp(s['net'])}",
                font=self._f_body,
                text_color=C["text"],
            ).pack(anchor="w", padx=14, pady=(0, 12))
            ctk.CTkButton(
                card,
                text="Lihat di Beranda",
                width=140,
                height=28,
                font=self._f_small,
                fg_color=C["panel2"],
                hover_color=C["teal"],
                text_color=C["text"],
                command=lambda n=name: (self._set_wallet(n), self.show_page("Beranda")),
            ).pack(anchor="e", padx=14, pady=(0, 12))

    # ── Laporan ────────────────────────────────────────────
    def _build_report(self, parent: ctk.CTkFrame) -> None:
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x")
        ctk.CTkLabel(bar, text="Laporan", font=self._f_h2, text_color=C["text"]).pack(
            side="left"
        )
        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.pack(side="right")
        ctk.CTkButton(
            right,
            text="Import CSV bank",
            width=130,
            fg_color=C["panel2"],
            hover_color=C["border"],
            text_color=C["text"],
            command=self._import_csv,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            right,
            text="Export CSV",
            width=110,
            fg_color=C["teal"],
            hover_color=C["teal_hover"],
            text_color=C["star"],
            command=self._export_csv,
        ).pack(side="left")
        self.report_summary = ctk.CTkLabel(
            parent, text="", font=self._f_body, text_color=C["muted"], anchor="w"
        )
        self.report_summary.pack(fill="x", pady=(8, 4))
        wrap = ctk.CTkFrame(parent, fg_color=C["panel"], corner_radius=12)
        wrap.pack(fill="both", expand=True)
        self.report_canvas = tk.Canvas(wrap, height=260, bg=C["panel"], highlightthickness=0)
        self.report_canvas.pack(fill="both", expand=True, padx=8, pady=8)
        self.report_canvas.bind("<Configure>", lambda e: self.refresh_report())

    def refresh_report(self) -> None:
        if not hasattr(self, "report_canvas"):
            return
        wallet = self.wallet_filter.get()
        preset = self.period_filter.get()
        s = summarize(wallet=wallet, preset=preset)
        self.report_summary.configure(
            text=f"Filter: {wallet} · {preset}  →  Masuk {format_rp(s['income'])} · Keluar {format_rp(s['expense'])} · Bersih {format_rp(s['net'])}"
        )
        series = series_by_day(wallet=wallet, preset=preset)
        draw_income_expense_bars(
            self.report_canvas,
            series,
            income_color=C["income"],
            expense_color=C["expense"],
            bg=C["panel"],
            text_color=C["muted"],
            muted=C["muted"],
            max_bars=31,
        )

    def _export_csv(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"darkastra_{self.period_filter.get()}.csv",
        )
        if not path:
            return
        rows = export_csv_rows(
            wallet=self.wallet_filter.get(), preset=self.period_filter.get()
        )
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "id",
                    "tanggal",
                    "arah",
                    "nominal",
                    "dompet",
                    "dompet_tujuan",
                    "kategori",
                    "merchant",
                    "catatan",
                    "sumber",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)
        self.set_status(f"CSV diexport: {path}")
        messagebox.showinfo("Export", f"Tersimpan:\n{path}")

    def _import_csv(self) -> None:
        path = filedialog.askopenfilename(
            title="Import CSV bank / mutasi",
            filetypes=[("CSV", "*.csv"), ("Semua", "*.*")],
        )
        if not path:
            return
        wallet = self.wallet_filter.get()
        if wallet == "Semua":
            wallet = str(self._settings.get("last_wallet") or "Bank")
        if not messagebox.askyesno(
            "Import CSV",
            "Import mutasi dari file?\n\n"
            f"Dompet default: {wallet}\n"
            "Baris mirip (duplikat) akan dilewati.\n"
            "Cek hasil di Beranda setelah selesai.",
        ):
            return
        try:
            result = import_bank_csv(Path(path), default_wallet=wallet, skip_duplicates=True)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Import CSV", f"Gagal: {e}")
            return
        err = ""
        if result.errors:
            err = "\n" + "\n".join(result.errors)
        messagebox.showinfo(
            "Import CSV",
            f"Berhasil: {result.added}\n"
            f"Lewati duplikat: {result.skipped_dup}\n"
            f"Lewati baris rusak: {result.skipped_bad}"
            f"{err}",
        )
        self.set_status(f"Import CSV: +{result.added} transaksi")
        self.refresh_home()
        self.refresh_report()

    # ── Settings ───────────────────────────────────────────
    def open_settings(self) -> None:
        if hasattr(self, "_settings_overlay") and self._settings_overlay.winfo_exists():
            return
        self._settings_overlay = ctk.CTkFrame(self, fg_color=("#000000", "#000000"))
        self._settings_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._settings_overlay.configure(fg_color=C["bg"])
        card = ctk.CTkFrame(
            self._settings_overlay, fg_color=C["panel"], corner_radius=16, width=520
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(card, text="Pengaturan", font=self._f_title, text_color=C["text"]).pack(
            padx=24, pady=(20, 8)
        )
        ctk.CTkLabel(
            card, text="Tema galaksi", font=self._f_h2, text_color=C["muted"]
        ).pack(anchor="w", padx=24)
        menu = ctk.CTkOptionMenu(
            card,
            values=[f"{k} — {THEME_LABELS[k]}" for k in THEME_IDS],
            fg_color=C["panel2"],
            button_color=C["teal_deep"],
            button_hover_color=C["teal"],
            text_color=C["text"],
        )
        current = str(self._settings.get("theme") or DEFAULT_THEME)
        menu.set(f"{current} — {THEME_LABELS.get(current, current)}")
        menu.pack(fill="x", padx=24, pady=8)

        ctk.CTkLabel(
            card,
            text="Cadangan data (bukan akun cloud)",
            font=self._f_h2,
            text_color=C["muted"],
        ).pack(anchor="w", padx=24, pady=(10, 4))
        ctk.CTkLabel(
            card,
            text="Simpan zip ke Drive/USB. Install ulang → Restore → data lama balik.",
            font=self._f_small,
            text_color=C["muted"],
        ).pack(anchor="w", padx=24)
        data_btns = ctk.CTkFrame(card, fg_color="transparent")
        data_btns.pack(fill="x", padx=20, pady=8)
        ctk.CTkButton(
            data_btns,
            text="Backup…",
            width=120,
            fg_color=C["teal_deep"],
            hover_color=C["teal"],
            text_color=C["star"],
            command=self._backup_data,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            data_btns,
            text="Restore…",
            width=120,
            fg_color=C["panel2"],
            hover_color=C["border"],
            text_color=C["text"],
            command=self._restore_data,
        ).pack(side="left", padx=4)

        ctk.CTkLabel(
            card,
            text=f"Data: %LOCALAPPDATA%\\DarkAstra\\\nVersi {__version__}\n{ocr_status_message()}",
            font=self._f_small,
            text_color=C["muted"],
            justify="left",
        ).pack(anchor="w", padx=24, pady=8)

        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(fill="x", padx=20, pady=(8, 20))

        def apply_and_close() -> None:
            raw = menu.get().split(" — ")[0].strip()
            if raw not in THEME_IDS:
                raw = DEFAULT_THEME
            save_settings({"theme": raw})
            self._settings["theme"] = raw
            self._settings_overlay.destroy()
            self._recolor_app(raw)
            self.set_status(f"Tema: {THEME_LABELS.get(raw, raw)}")

        ctk.CTkButton(
            btns,
            text="Cek update",
            width=120,
            fg_color=C["panel2"],
            hover_color=C["border"],
            text_color=C["text"],
            command=self._check_updates,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            btns,
            text="Batal",
            width=90,
            fg_color=C["border"],
            text_color=C["text"],
            command=self._settings_overlay.destroy,
        ).pack(side="right", padx=4)
        ctk.CTkButton(
            btns,
            text="Simpan",
            width=100,
            fg_color=C["teal"],
            hover_color=C["teal_hover"],
            text_color=C["star"],
            command=apply_and_close,
        ).pack(side="right", padx=4)

    def _backup_data(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Simpan backup DarkAstra",
            defaultextension=".zip",
            filetypes=[("Backup ZIP", "*.zip")],
            initialfile=default_backup_name(),
        )
        if not path:
            return
        try:
            dest = create_backup(Path(path))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Backup", f"Gagal: {e}")
            return
        self.set_status(f"Backup OK: {dest.name}")
        messagebox.showinfo(
            "Backup",
            f"Cadangan tersimpan:\n{dest}\n\n"
            "Simpan file ini di Drive/USB. Update app tidak menghapus data lokal; "
            "backup berguna kalau ganti PC / install ulang bersih.",
        )

    def _restore_data(self) -> None:
        path = filedialog.askopenfilename(
            title="Pilih backup DarkAstra",
            filetypes=[("Backup ZIP", "*.zip"), ("Semua", "*.*")],
        )
        if not path:
            return
        info = inspect_backup(Path(path))
        if not info["ok"]:
            messagebox.showerror("Restore", info["error"] or "Backup tidak valid")
            return
        if not messagebox.askyesno(
            "Restore",
            "Ganti data lokal dengan isi backup?\n\n"
            f"File: {Path(path).name}\n"
            f"Dibuat: {info.get('created_at') or '(tidak ada meta)'}\n"
            f"Isi: {', '.join(info.get('files') or [])}\n\n"
            "Data sekarang akan disalin dulu ke folder pre_restore_* "
            "di %LOCALAPPDATA%\\DarkAstra\\ sebagai pengaman.",
        ):
            return
        try:
            safety = restore_backup(Path(path), keep_pre_restore=True)
            init_db()
            self._settings = load_settings()
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Restore", f"Gagal: {e}")
            return
        if hasattr(self, "_settings_overlay") and self._settings_overlay.winfo_exists():
            self._settings_overlay.destroy()
        theme = str(self._settings.get("theme") or DEFAULT_THEME)
        self._recolor_app(theme)
        self.set_status("Restore selesai")
        messagebox.showinfo(
            "Restore",
            "Data dipulihkan.\n"
            f"Salinan pengaman: {safety}\n\n"
            "Silakan sesuaikan transaksi baru secara manual di Tambah.",
        )

    def _recolor_app(self, skin_id: str) -> None:
        push_theme(skin_id)
        # Rebuild UI cleanly for theme tokens
        for child in self.winfo_children():
            child.destroy()
        self._build_shell()
        self.show_page(self.page_var.get() or "Beranda")

    def _check_updates(self) -> None:
        self.set_status("Mengecek update…")
        threading.Thread(target=self._check_updates_worker, daemon=True).start()

    def _check_updates_worker(self) -> None:
        repo = str(self._settings.get("github_repo") or DEFAULT_REPO)
        try:
            data = fetch_latest(repo)
            tag, html, setup_url, zip_url = pick_assets(data)
            self.after(0, self._check_updates_done, tag, html, None, setup_url, zip_url)
        except urllib.error.HTTPError as e:
            err = "NO_RELEASE" if e.code == 404 else f"HTTP {e.code}"
            self.after(0, self._check_updates_done, None, f"https://github.com/{repo}/releases", err, "", "")
        except Exception as e:  # noqa: BLE001
            self.after(
                0,
                self._check_updates_done,
                None,
                f"https://github.com/{repo}/releases",
                str(e),
                "",
                "",
            )

    def _check_updates_done(
        self,
        remote: Optional[str],
        url: str,
        error: Optional[str],
        setup_url: str = "",
        zip_url: str = "",
    ) -> None:
        if error and remote is None:
            self.set_status("Cek update selesai")
            if error == "NO_RELEASE":
                messagebox.showinfo(
                    "Update",
                    f"Belum ada release publik.\nVersi lokal: {__version__}\n\n"
                    "Setelah release pertama, unduhan in-app akan aktif.",
                )
            else:
                messagebox.showwarning("Update", f"Gagal cek update: {error}")
                if messagebox.askyesno("Update", "Buka halaman Releases?"):
                    webbrowser.open(url)
            return

        self.set_status("Cek update selesai")
        remote = remote or ""
        if remote and version_tuple(remote) > version_tuple(__version__):
            if messagebox.askyesno(
                "Update",
                f"Ada versi baru!\n\nLokal: {__version__}\nTerbaru: {remote}\n\nUnduh sekarang?",
            ):
                asset = setup_url or zip_url
                if not asset:
                    messagebox.showinfo("Update", "Tidak ada file Setup/Portable di release.")
                    webbrowser.open(url)
                    return
                threading.Thread(
                    target=self._download_update_worker,
                    args=(asset, bool(setup_url), remote),
                    daemon=True,
                ).start()
            elif messagebox.askyesno("Update", "Buka halaman release saja?"):
                webbrowser.open(url)
        else:
            messagebox.showinfo(
                "Update",
                f"DarkAstra sudah yang terbaru.\nLokal: {__version__}"
                + (f"\nRemote: {remote}" if remote else ""),
            )

    def _download_update_worker(self, url: str, is_setup: bool, remote: str) -> None:
        try:
            def prog(pct: int) -> None:
                self.after(0, lambda: self.set_status(f"Mengunduh update… {pct}%"))

            dest = download_asset(url, remote=remote, progress=prog)
            self.after(0, self._download_update_done, dest, is_setup, None)
        except Exception as e:  # noqa: BLE001
            self.after(0, self._download_update_done, None, is_setup, str(e))

    def _download_update_done(
        self, path: Optional[Path], is_setup: bool, error: Optional[str]
    ) -> None:
        if error or path is None:
            self.set_status("Unduhan gagal")
            messagebox.showerror("Update", f"Gagal unduh: {error or 'unknown'}")
            return
        self.set_status(f"Update siap: {path.name}")
        if is_setup:
            if messagebox.askyesno("Update", f"Jalankan installer?\n{path}"):
                subprocess.Popen([str(path)], shell=True)
        else:
            messagebox.showinfo(
                "Update",
                f"Portable ZIP di:\n{path}\n\nExtract lalu ganti folder app.",
            )
            webbrowser.open(path.parent.as_uri())

    def _maybe_check_updates_silent(self) -> None:
        return


def _ensure_samples() -> None:
    sample_dir = ROOT / "Referensi" / "Sample Notif"
    sample_dir.mkdir(parents=True, exist_ok=True)
    samples = {
        "01_gopay_kopi.txt": "GoPay: Pembayaran Rp15.000 ke Kopi Kenangan",
        "02_dana_terima.txt": "Dana: Kamu menerima Rp100.000 dari Budi",
        "03_transfer_keluar.txt": "Transfer keluar Rp250.000",
    }
    for name, text in samples.items():
        path = sample_dir / name
        if not path.exists():
            path.write_text(text + "\n", encoding="utf-8")
        png = path.with_suffix(".png")
        if not png.exists():
            _make_synthetic_notif_png(png, text)


def _make_synthetic_notif_png(path: Path, text: str) -> None:
    img = Image.new("RGB", (720, 220), "#0B1220")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((24, 24, 696, 196), radius=18, fill="#111827", outline="#0D9488", width=2)
    try:
        font = ImageFont.truetype(str(FONTS / "Inter-SemiBold.ttf"), 22)
        small = ImageFont.truetype(str(FONTS / "Inter-Regular.ttf"), 16)
    except Exception:
        font = ImageFont.load_default()
        small = font
    draw.text((48, 48), "Notifikasi (synthetic)", fill="#94A3B8", font=small)
    # wrap rough
    draw.text((48, 90), text[:54], fill="#E2E8F0", font=font)
    if len(text) > 54:
        draw.text((48, 126), text[54:108], fill="#E2E8F0", font=font)
    img.save(path)


def main() -> None:
    _ensure_samples()
    ctk.set_default_color_theme("green")
    app = DarkAstraApp()
    app.mainloop()


if __name__ == "__main__":
    main()
