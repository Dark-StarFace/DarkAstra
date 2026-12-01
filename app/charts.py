"""Simple income/expense bar chart on a Tk canvas."""

from __future__ import annotations

import tkinter as tk
from typing import Optional, Sequence


def draw_income_expense_bars(
    canvas: tk.Canvas,
    series: Sequence[tuple[str, int, int]],
    *,
    income_color: str,
    expense_color: str,
    bg: str,
    text_color: str,
    muted: str,
    max_bars: int = 14,
) -> None:
    canvas.delete("all")
    width = int(canvas.winfo_width() or 640)
    height = int(canvas.winfo_height() or 180)
    if width < 40 or height < 40:
        width, height = 640, 180

    canvas.configure(bg=bg, highlightthickness=0)
    pad_l, pad_r, pad_t, pad_b = 36, 16, 16, 28
    plot_w = max(1, width - pad_l - pad_r)
    plot_h = max(1, height - pad_t - pad_b)

    if not series:
        canvas.create_text(
            width // 2,
            height // 2,
            text="Belum ada data untuk grafik",
            fill=muted,
            font=("Inter", 12),
        )
        return

    data = list(series[-max_bars:])
    peak = max((max(inc, exp) for _, inc, exp in data), default=1) or 1
    n = len(data)
    slot = plot_w / n
    bar_w = max(4, slot * 0.35)

    # baseline
    baseline = pad_t + plot_h
    canvas.create_line(pad_l, baseline, width - pad_r, baseline, fill=muted)

    for i, (label, income, expense) in enumerate(data):
        x_center = pad_l + slot * i + slot / 2
        # income bar (left)
        ih = (income / peak) * (plot_h * 0.92)
        canvas.create_rectangle(
            x_center - bar_w - 1,
            baseline - ih,
            x_center - 1,
            baseline,
            fill=income_color,
            outline="",
        )
        # expense bar (right)
        eh = (expense / peak) * (plot_h * 0.92)
        canvas.create_rectangle(
            x_center + 1,
            baseline - eh,
            x_center + bar_w + 1,
            baseline,
            fill=expense_color,
            outline="",
        )
        # date label (short)
        short = label[5:] if len(label) >= 10 else label  # MM-DD
        canvas.create_text(
            x_center,
            baseline + 12,
            text=short,
            fill=text_color,
            font=("Inter", 8),
        )

    canvas.create_text(
        pad_l,
        10,
        anchor="w",
        text="■ Masuk",
        fill=income_color,
        font=("Inter", 9),
    )
    canvas.create_text(
        pad_l + 70,
        10,
        anchor="w",
        text="■ Keluar",
        fill=expense_color,
        font=("Inter", 9),
    )


def format_rp(amount: int) -> str:
    neg = amount < 0
    n = abs(int(amount))
    s = f"{n:,}".replace(",", ".")
    return f"-Rp{s}" if neg else f"Rp{s}"
