"""
WorkLock Pro - Overview View
Main dashboard shown on startup.
"""

import customtkinter as ctk
from datetime import datetime
import threading

from database.db_manager import get_active_schedule, get_usage_stats, get_setting


class OverviewView(ctk.CTkFrame):
    BG      = "transparent"
    SURFACE = "#13131a"
    ACCENT  = "#7c6af7"
    ACCENT2 = "#5eead4"
    DANGER  = "#ff4d6d"
    TEXT    = "#f0f0ff"
    MUTED   = "#8888aa"

    def __init__(self, master, schedule_service=None, **kwargs):
        super().__init__(master, fg_color=self.BG, **kwargs)
        self._svc = schedule_service
        self._build()
        self._tick()

    def _build(self):
        # Greeting
        hour = datetime.now().hour
        greeting = (
            "Good morning" if hour < 12 else
            "Good afternoon" if hour < 17 else
            "Good evening"
        )

        ctk.CTkLabel(
            self,
            text=greeting + " 👋",
            font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=32, pady=(28, 2))

        ctk.CTkLabel(
            self,
            text="Here's your WorkLock overview",
            font=ctk.CTkFont("Segoe UI Variable", 14),
            text_color=self.MUTED,
        ).pack(anchor="w", padx=32, pady=(0, 24))

        # Status card
        self._status_card = ctk.CTkFrame(self, fg_color=self.SURFACE, corner_radius=20)
        self._status_card.pack(fill="x", padx=32, pady=(0, 16))
        self._build_status_card()

        # Schedule card
        sched_card = ctk.CTkFrame(self, fg_color=self.SURFACE, corner_radius=20)
        sched_card.pack(fill="x", padx=32, pady=(0, 16))

        schedule = get_active_schedule()
        if schedule:
            inner = ctk.CTkFrame(sched_card, fg_color="transparent")
            inner.pack(fill="x", padx=20, pady=20)

            ctk.CTkLabel(
                inner, text="Active Schedule",
                font=ctk.CTkFont("Segoe UI Variable", 13, weight="bold"),
                text_color=self.MUTED,
            ).pack(anchor="w")

            ctk.CTkLabel(
                inner,
                text=f"🕐  {schedule['start_time']} → {schedule['end_time']}",
                font=ctk.CTkFont("Segoe UI Variable", 22, weight="bold"),
                text_color=self.TEXT,
            ).pack(anchor="w", pady=(4, 0))
        else:
            ctk.CTkLabel(
                sched_card, text="No schedule configured",
                font=ctk.CTkFont("Segoe UI Variable", 14),
                text_color=self.MUTED,
            ).pack(pady=20)

        # Stats row
        stats = get_usage_stats()
        stats_row = ctk.CTkFrame(self, fg_color="transparent")
        stats_row.pack(fill="x", padx=32, pady=(0, 16))

        self._mini_card(stats_row, "Today's Usage", self._fmt(stats["today_minutes"]), self.ACCENT)
        self._mini_card(stats_row, "Lock Events", str(stats["lock_count"]), self.DANGER)
        self._mini_card(stats_row, "Emergency Unlocks Left",
                        str(self._get_emergency_remaining()), "#f59e0b")

    def _build_status_card(self):
        for w in self._status_card.winfo_children():
            w.destroy()

        locked = self._svc.is_locked_now() if self._svc else False
        color = self.DANGER if locked else self.ACCENT2
        icon  = "🔒" if locked else "🔓"
        state = "Locked" if locked else "Active"

        inner = ctk.CTkFrame(self._status_card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=20)

        left = ctk.CTkFrame(inner, fg_color="transparent")
        left.pack(side="left")

        ctk.CTkLabel(
            left, text="Current Status",
            font=ctk.CTkFont("Segoe UI Variable", 13, weight="bold"),
            text_color=self.MUTED,
        ).pack(anchor="w")

        ctk.CTkLabel(
            left,
            text=f"{icon}  {state}",
            font=ctk.CTkFont("Segoe UI Variable", 26, weight="bold"),
            text_color=color,
        ).pack(anchor="w", pady=(4, 0))

        # Status indicator dot
        indicator = ctk.CTkFrame(
            inner,
            fg_color=color,
            corner_radius=50,
            width=16, height=16,
        )
        indicator.pack(side="right", padx=8)

    def _mini_card(self, parent, title: str, value: str, color: str):
        card = ctk.CTkFrame(parent, fg_color=self.SURFACE, corner_radius=16)
        card.pack(side="left", fill="both", expand=True, padx=6)

        ctk.CTkLabel(
            card, text=value,
            font=ctk.CTkFont("Segoe UI Variable", 26, weight="bold"),
            text_color=color,
        ).pack(pady=(20, 4))

        ctk.CTkLabel(
            card, text=title,
            font=ctk.CTkFont("Segoe UI Variable", 12),
            text_color=self.MUTED,
        ).pack(pady=(0, 20))

    def _tick(self):
        try:
            self._build_status_card()
        except Exception:
            pass
        self.after(5000, self._tick)

    @staticmethod
    def _fmt(minutes: float) -> str:
        h = int(minutes) // 60
        m = int(minutes) % 60
        return f"{h}h {m}m" if h else f"{m}m"

    @staticmethod
    def _get_emergency_remaining() -> int:
        try:
            from security.security_manager import get_emergency_unlocks_remaining
            return get_emergency_unlocks_remaining()
        except Exception:
            return 0
