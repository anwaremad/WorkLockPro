"""
WorkLock Pro - Logs View
Displays event log from the SQLite database.
"""

import customtkinter as ctk
from database.db_manager import get_events

SEVERITY_COLORS = {
    "info":     "#8888aa",
    "warning":  "#f59e0b",
    "critical": "#ff4d6d",
}

EVENT_ICONS = {
    "lock_activated":        "🔒",
    "lock_deactivated":      "🔓",
    "emergency_unlock":      "🚨",
    "emergency_unlock_failed":"❌",
    "schedule_change":       "📅",
    "password_changed":      "🔑",
    "bypass_attempt":        "⚠️",
    "clock_rollback":        "⏰",
    "clock_jump":            "⏩",
    "timezone_change":       "🌐",
}


class LogsView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build()

    def _build(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(28, 16))

        ctk.CTkLabel(
            header,
            text="Activity Logs",
            font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
            text_color="#f0f0ff",
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="⟳ Refresh",
            font=ctk.CTkFont("Segoe UI Variable", 13),
            fg_color="#1e1e2e",
            hover_color="#2a2a3e",
            text_color="#8888aa",
            corner_radius=10,
            width=100, height=36,
            command=self.refresh,
        ).pack(side="right")

        # Filter bar
        filter_frame = ctk.CTkFrame(self, fg_color="transparent")
        filter_frame.pack(fill="x", padx=32, pady=(0, 12))

        self._filter_var = ctk.StringVar(value="All")
        filters = ["All", "Lock", "Unlock", "Security", "Settings"]
        for f in filters:
            ctk.CTkButton(
                filter_frame,
                text=f,
                font=ctk.CTkFont("Segoe UI Variable", 12),
                fg_color="#13131a",
                hover_color="#1e1e2e",
                text_color="#8888aa",
                corner_radius=8,
                width=80, height=30,
                command=lambda x=f: self._filter(x),
            ).pack(side="left", padx=4)

        # Scrollable log list
        self._scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color="#2a2a3e",
        )
        self._scroll.pack(fill="both", expand=True, padx=32, pady=(0, 24))

        self._load_logs()

    def _load_logs(self, event_type=None):
        for w in self._scroll.winfo_children():
            w.destroy()

        events = get_events(limit=200, event_type=event_type)

        if not events:
            ctk.CTkLabel(
                self._scroll,
                text="No events recorded yet.",
                font=ctk.CTkFont("Segoe UI Variable", 14),
                text_color="#8888aa",
            ).pack(pady=40)
            return

        for ev in events:
            self._build_log_row(ev)

    def _build_log_row(self, ev: dict):
        row = ctk.CTkFrame(
            self._scroll,
            fg_color="#13131a",
            corner_radius=12,
        )
        row.pack(fill="x", pady=3)

        icon = EVENT_ICONS.get(ev["event_type"], "📋")
        color = SEVERITY_COLORS.get(ev["severity"], "#8888aa")

        # Left: icon
        ctk.CTkLabel(
            row, text=icon,
            font=ctk.CTkFont("Segoe UI", 18),
            width=44,
        ).pack(side="left", padx=(12, 4))

        # Middle: type + description
        mid = ctk.CTkFrame(row, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, pady=10)

        ctk.CTkLabel(
            mid,
            text=ev["event_type"].replace("_", " ").title(),
            font=ctk.CTkFont("Segoe UI Variable", 13, weight="bold"),
            text_color="#f0f0ff",
            anchor="w",
        ).pack(anchor="w")

        if ev.get("description"):
            ctk.CTkLabel(
                mid,
                text=ev["description"],
                font=ctk.CTkFont("Segoe UI Variable", 11),
                text_color="#8888aa",
                anchor="w",
            ).pack(anchor="w")

        # Right: timestamp + severity badge
        right = ctk.CTkFrame(row, fg_color="transparent")
        right.pack(side="right", padx=12)

        ctk.CTkLabel(
            right,
            text=ev["timestamp"][:16],
            font=ctk.CTkFont("Segoe UI Variable", 11),
            text_color="#8888aa",
        ).pack(anchor="e")

        severity_badge = ctk.CTkFrame(
            right,
            fg_color=color,
            corner_radius=6,
        )
        severity_badge.pack(anchor="e", pady=2)
        ctk.CTkLabel(
            severity_badge,
            text=ev["severity"].upper(),
            font=ctk.CTkFont("Segoe UI Variable", 9, weight="bold"),
            text_color="white",
        ).pack(padx=6, pady=2)

    def _filter(self, category: str):
        mapping = {
            "All": None,
            "Lock": "lock_activated",
            "Unlock": "lock_deactivated",
            "Security": "bypass_attempt",
            "Settings": "schedule_change",
        }
        self._load_logs(event_type=mapping.get(category))

    def refresh(self):
        for w in self.winfo_children():
            w.destroy()
        self._build()
