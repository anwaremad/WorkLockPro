"""
WorkLock Pro - Security View
Shows security alerts and time monitoring status.
"""

import customtkinter as ctk
from database.db_manager import get_events
from security.security_manager import get_emergency_unlocks_remaining


class SecurityView(ctk.CTkFrame):
    SURFACE = "#13131a"
    ACCENT  = "#7c6af7"
    DANGER  = "#ff4d6d"
    WARNING = "#f59e0b"
    TEXT    = "#f0f0ff"
    MUTED   = "#8888aa"
    SUCCESS = "#5eead4"

    def __init__(self, master, time_monitor=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._monitor = time_monitor
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self,
            text="Security",
            font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=32, pady=(28, 4))

        ctk.CTkLabel(
            self,
            text="Tamper detection and security monitoring",
            font=ctk.CTkFont("Segoe UI Variable", 14),
            text_color=self.MUTED,
        ).pack(anchor="w", padx=32, pady=(0, 24))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=32, pady=(0, 24))

        # Status cards
        status_row = ctk.CTkFrame(scroll, fg_color="transparent")
        status_row.pack(fill="x", pady=(0, 16))

        remaining = get_emergency_unlocks_remaining()
        self._status_card(status_row, "Time Monitor", "Active", self.SUCCESS, "🛡️")
        self._status_card(status_row, "Emergency Unlocks Left", str(remaining),
                          self.WARNING if remaining < 2 else self.SUCCESS, "🚨")
        self._status_card(status_row, "Clock Monitoring", "Active", self.SUCCESS, "⏰")

        # Recent security events
        card = ctk.CTkFrame(scroll, fg_color=self.SURFACE, corner_radius=20)
        card.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(
            card, text="Recent Security Events",
            font=ctk.CTkFont("Segoe UI Variable", 16, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=20, pady=(20, 12))

        security_event_types = [
            "bypass_attempt", "clock_rollback", "clock_jump",
            "timezone_change", "emergency_unlock", "emergency_unlock_failed",
        ]

        events = [
            e for e in get_events(limit=50)
            if e["event_type"] in security_event_types
        ]

        if not events:
            ctk.CTkLabel(
                card, text="✓ No security events detected",
                font=ctk.CTkFont("Segoe UI Variable", 14),
                text_color=self.SUCCESS,
            ).pack(pady=(0, 20))
        else:
            for ev in events[:20]:
                self._event_row(card, ev)
            ctk.CTkFrame(card, fg_color="transparent", height=8).pack()

        # Security info panel
        info_card = ctk.CTkFrame(scroll, fg_color=self.SURFACE, corner_radius=20)
        info_card.pack(fill="x")

        ctk.CTkLabel(
            info_card, text="Monitored Threats",
            font=ctk.CTkFont("Segoe UI Variable", 16, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=20, pady=(20, 12))

        threats = [
            ("⏰", "Clock Rollback", "Detects if system time is moved backward"),
            ("⏩", "Clock Jump", "Detects suspicious forward time jumps"),
            ("🌐", "Timezone Change", "Alerts on timezone modifications"),
            ("🚫", "Termination Attempts", "Monitors app kill attempts"),
            ("⚠️", "Bypass Attempts", "Tracks emergency unlock failures"),
        ]
        for icon, name, desc in threats:
            row = ctk.CTkFrame(info_card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=4)
            ctk.CTkLabel(row, text=icon, font=ctk.CTkFont("Segoe UI", 18), width=32).pack(side="left")
            mid = ctk.CTkFrame(row, fg_color="transparent")
            mid.pack(side="left", padx=8)
            ctk.CTkLabel(mid, text=name,
                         font=ctk.CTkFont("Segoe UI Variable", 13, weight="bold"),
                         text_color=self.TEXT).pack(anchor="w")
            ctk.CTkLabel(mid, text=desc,
                         font=ctk.CTkFont("Segoe UI Variable", 11),
                         text_color=self.MUTED).pack(anchor="w")
            ctk.CTkLabel(row, text="● Active",
                         font=ctk.CTkFont("Segoe UI Variable", 11),
                         text_color=self.SUCCESS).pack(side="right")

        ctk.CTkFrame(info_card, fg_color="transparent", height=16).pack()

    def _status_card(self, parent, title: str, value: str, color: str, icon: str):
        card = ctk.CTkFrame(parent, fg_color=self.SURFACE, corner_radius=16)
        card.pack(side="left", fill="both", expand=True, padx=6)
        ctk.CTkLabel(card, text=icon, font=ctk.CTkFont("Segoe UI", 24)).pack(pady=(16, 4))
        ctk.CTkLabel(card, text=value,
                     font=ctk.CTkFont("Segoe UI Variable", 20, weight="bold"),
                     text_color=color).pack()
        ctk.CTkLabel(card, text=title,
                     font=ctk.CTkFont("Segoe UI Variable", 11),
                     text_color=self.MUTED).pack(pady=(0, 16))

    def _event_row(self, parent, ev: dict):
        color_map = {"critical": self.DANGER, "warning": self.WARNING, "info": self.MUTED}
        color = color_map.get(ev["severity"], self.MUTED)

        row = ctk.CTkFrame(parent, fg_color="#1e1e2e", corner_radius=10)
        row.pack(fill="x", padx=16, pady=3)

        indicator = ctk.CTkFrame(row, fg_color=color, corner_radius=4, width=4)
        indicator.pack(side="left", fill="y", padx=(0, 12))

        mid = ctk.CTkFrame(row, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, pady=10)

        ctk.CTkLabel(mid, text=ev["event_type"].replace("_", " ").title(),
                     font=ctk.CTkFont("Segoe UI Variable", 12, weight="bold"),
                     text_color=self.TEXT).pack(anchor="w")
        if ev.get("description"):
            ctk.CTkLabel(mid, text=ev["description"],
                         font=ctk.CTkFont("Segoe UI Variable", 10),
                         text_color=self.MUTED).pack(anchor="w")

        ctk.CTkLabel(row, text=ev["timestamp"][:16],
                     font=ctk.CTkFont("Segoe UI Variable", 10),
                     text_color=self.MUTED).pack(side="right", padx=12)
