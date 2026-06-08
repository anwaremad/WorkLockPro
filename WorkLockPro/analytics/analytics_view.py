"""
WorkLock Pro - Analytics View
Dashboard charts and usage statistics.
"""

import tkinter as tk
import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from datetime import datetime, timedelta
import logging

from database.db_manager import get_usage_stats

logger = logging.getLogger(__name__)

# Chart color palette
CHART_BG    = "#13131a"
GRID_COLOR  = "#1e1e2e"
ACCENT      = "#7c6af7"
ACCENT2     = "#5eead4"
TEXT_COLOR  = "#8888aa"
TEXT_PRI    = "#f0f0ff"


def _styled_figure(figsize=(8, 3.2)) -> Figure:
    fig = Figure(figsize=figsize, facecolor=CHART_BG)
    return fig


class AnalyticsView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._canvases: list[FigureCanvasTkAgg] = []
        self._build()

    def _build(self):
        # Title
        ctk.CTkLabel(
            self,
            text="Statistics",
            font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
            text_color="#f0f0ff",
        ).pack(anchor="w", padx=32, pady=(28, 4))

        ctk.CTkLabel(
            self,
            text="Your usage overview",
            font=ctk.CTkFont("Segoe UI Variable", 14),
            text_color="#8888aa",
        ).pack(anchor="w", padx=32, pady=(0, 24))

        stats = get_usage_stats()

        # Stats cards row
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.pack(fill="x", padx=32, pady=(0, 24))

        self._build_stat_card(cards_frame, "Today", self._fmt_time(stats["today_minutes"]), "🕐", "#7c6af7")
        self._build_stat_card(cards_frame, "This Week", self._fmt_time(stats["week_minutes"]), "📅", "#5eead4")
        self._build_stat_card(cards_frame, "This Month", self._fmt_time(stats["month_minutes"]), "📊", "#f59e0b")
        self._build_stat_card(cards_frame, "Lock Events", str(stats["lock_count"]), "🔒", "#ff4d6d")
        self._build_stat_card(cards_frame, "Bypass Attempts", str(stats["bypass_count"]), "⚠️", "#fb923c")

        # Charts
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=32, pady=(0, 24))

        self._build_bar_chart(scroll, stats["daily_usage"])
        self._build_donut_chart(scroll, stats)

    def _build_stat_card(self, parent, title: str, value: str, icon: str, color: str):
        card = ctk.CTkFrame(
            parent,
            fg_color="#13131a",
            corner_radius=16,
        )
        card.pack(side="left", fill="both", expand=True, padx=6, pady=4)

        ctk.CTkLabel(card, text=icon, font=ctk.CTkFont("Segoe UI", 22)).pack(pady=(16, 4))
        ctk.CTkLabel(
            card, text=value,
            font=ctk.CTkFont("Segoe UI Variable", 22, weight="bold"),
            text_color=color,
        ).pack()
        ctk.CTkLabel(
            card, text=title,
            font=ctk.CTkFont("Segoe UI Variable", 12),
            text_color="#8888aa",
        ).pack(pady=(0, 16))

    def _build_bar_chart(self, parent, daily_usage: dict):
        frame = ctk.CTkFrame(parent, fg_color="#13131a", corner_radius=16)
        frame.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(
            frame, text="Daily Usage (last 7 days)",
            font=ctk.CTkFont("Segoe UI Variable", 16, weight="bold"),
            text_color=TEXT_PRI,
        ).pack(anchor="w", padx=20, pady=(16, 8))

        # Build 7-day labels
        today = datetime.now().date()
        labels = []
        values = []
        for i in range(6, -1, -1):
            d = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            day_label = (today - timedelta(days=i)).strftime("%a")
            labels.append(day_label)
            values.append(daily_usage.get(d, 0) / 60)  # hours

        fig = _styled_figure(figsize=(9, 3))
        ax = fig.add_subplot(111)
        ax.set_facecolor(CHART_BG)
        fig.patch.set_facecolor(CHART_BG)

        bars = ax.bar(labels, values, color=ACCENT, alpha=0.85, width=0.55, zorder=3)
        # Highlight today
        bars[-1].set_color(ACCENT2)

        ax.set_ylim(0, max(max(values) * 1.3, 1))
        ax.set_ylabel("Hours", color=TEXT_COLOR, fontsize=10)
        ax.tick_params(colors=TEXT_COLOR, labelsize=9)
        ax.spines[:].set_visible(False)
        ax.yaxis.grid(True, color=GRID_COLOR, linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)

        for bar, val in zip(bars, values):
            if val > 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.05,
                    f"{val:.1f}h",
                    ha="center", va="bottom",
                    color=TEXT_COLOR, fontsize=8,
                )

        fig.tight_layout(pad=1.5)
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().configure(bg=CHART_BG, highlightthickness=0)
        canvas.get_tk_widget().pack(fill="x", padx=12, pady=(0, 16))
        self._canvases.append(canvas)

    def _build_donut_chart(self, parent, stats: dict):
        frame = ctk.CTkFrame(parent, fg_color="#13131a", corner_radius=16)
        frame.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(
            frame, text="Monthly Breakdown",
            font=ctk.CTkFont("Segoe UI Variable", 16, weight="bold"),
            text_color=TEXT_PRI,
        ).pack(anchor="w", padx=20, pady=(16, 8))

        # Hours vs locked
        used_h = stats["month_minutes"] / 60
        total_h = 30 * 24  # rough month
        locked_h = max(0, total_h - used_h)

        fig = _styled_figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        ax.set_facecolor(CHART_BG)
        fig.patch.set_facecolor(CHART_BG)

        sizes = [used_h, locked_h]
        colors = [ACCENT, GRID_COLOR]
        wedges, _ = ax.pie(
            sizes,
            colors=colors,
            startangle=90,
            wedgeprops={"width": 0.55, "edgecolor": CHART_BG, "linewidth": 2},
        )
        ax.text(0, 0, f"{used_h:.0f}h\nused", ha="center", va="center",
                color=TEXT_PRI, fontsize=11, fontweight="bold")
        ax.legend(
            wedges, ["Active Usage", "Locked/Sleep"],
            loc="lower right", labelcolor=TEXT_COLOR,
            facecolor=CHART_BG, edgecolor="none", fontsize=9,
        )

        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().configure(bg=CHART_BG, highlightthickness=0)
        canvas.get_tk_widget().pack(pady=(0, 16))
        self._canvases.append(canvas)

    def refresh(self):
        for w in self.winfo_children():
            w.destroy()
        self._canvases.clear()
        self._build()

    @staticmethod
    def _fmt_time(minutes: float) -> str:
        h = int(minutes) // 60
        m = int(minutes) % 60
        if h > 0:
            return f"{h}h {m}m"
        return f"{m}m"
