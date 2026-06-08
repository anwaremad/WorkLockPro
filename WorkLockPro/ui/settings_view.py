"""
WorkLock Pro - Settings View
App password, master password, startup method, notifications, theme.
"""

import customtkinter as ctk
from database.db_manager import get_setting, set_setting
from security.security_manager import (
    set_app_password, set_master_password,
    verify_app_password, has_app_password,
)
from services.startup_service import enable_startup, disable_startup, is_startup_enabled


class SettingsView(ctk.CTkFrame):
    SURFACE = "#13131a"
    SURFACE2 = "#1e1e2e"
    ACCENT  = "#7c6af7"
    TEXT    = "#f0f0ff"
    MUTED   = "#8888aa"
    DANGER  = "#ff4d6d"
    SUCCESS = "#5eead4"

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self,
            text="Settings",
            font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=32, pady=(28, 4))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=32, pady=(0, 24))

        self._build_password_section(scroll)
        self._build_startup_section(scroll)
        self._build_notifications_section(scroll)
        self._build_theme_section(scroll)
        self._build_emergency_section(scroll)

    # ── Section builders ──────────────────────────────────────────────────────

    def _build_password_section(self, parent):
        card = self._card(parent, "🔑 Password Protection")

        # App password
        self._section_label(card, "App Password", "Required to change settings")
        self._pw_old = self._pw_entry(card, "Current password (if set)")
        self._pw_new = self._pw_entry(card, "New password")
        self._pw_confirm = self._pw_entry(card, "Confirm new password")
        self._pw_status = self._status_label(card)

        ctk.CTkButton(
            card, text="Update App Password",
            fg_color=self.ACCENT, hover_color="#6355d4",
            font=ctk.CTkFont("Segoe UI Variable", 13, weight="bold"),
            corner_radius=10, height=40, width=220,
            command=self._update_app_password,
        ).pack(anchor="w", pady=(4, 16))

        self._separator(card)

        # Master password
        self._section_label(card, "Master Password", "Used for emergency unlocks only")
        self._mw_new = self._pw_entry(card, "New master password")
        self._mw_confirm = self._pw_entry(card, "Confirm master password")
        self._mw_status = self._status_label(card)

        ctk.CTkButton(
            card, text="Update Master Password",
            fg_color="#2a2a3e", hover_color="#3a3a5e",
            text_color=self.TEXT,
            font=ctk.CTkFont("Segoe UI Variable", 13, weight="bold"),
            corner_radius=10, height=40, width=220,
            command=self._update_master_password,
        ).pack(anchor="w", pady=(4, 20))

    def _build_startup_section(self, parent):
        card = self._card(parent, "🚀 Auto Startup")

        method_var = ctk.StringVar(
            value=get_setting("startup_method", "registry")
        )

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(anchor="w", pady=(0, 12))

        for val, label in [("registry", "Registry"), ("scheduler", "Task Scheduler")]:
            ctk.CTkRadioButton(
                row, text=label, variable=method_var, value=val,
                font=ctk.CTkFont("Segoe UI Variable", 13),
                text_color=self.TEXT,
                fg_color=self.ACCENT,
                command=lambda: set_setting("startup_method", method_var.get()),
            ).pack(side="left", padx=(0, 20))

        startup_var = ctk.BooleanVar(
            value=is_startup_enabled(get_setting("startup_method", "registry"))
        )
        self._startup_status = self._status_label(card)

        def toggle_startup():
            method = method_var.get()
            set_setting("startup_method", method)
            if startup_var.get():
                ok = enable_startup(method)
                self._startup_status.configure(
                    text="✓ Auto-startup enabled" if ok else "❌ Failed to enable",
                    text_color=self.SUCCESS if ok else self.DANGER,
                )
            else:
                ok = disable_startup(method)
                self._startup_status.configure(
                    text="Auto-startup disabled" if ok else "❌ Failed to disable",
                    text_color=self.MUTED if ok else self.DANGER,
                )

        ctk.CTkSwitch(
            card, text="Start with Windows",
            variable=startup_var,
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.TEXT,
            fg_color="#2a2a3e", progress_color=self.ACCENT,
            command=toggle_startup,
        ).pack(anchor="w", pady=(0, 20))

    def _build_notifications_section(self, parent):
        card = self._card(parent, "🔔 Notifications")

        notif_var = ctk.BooleanVar(value=get_setting("notifications_enabled", "1") == "1")

        def toggle_notif():
            set_setting("notifications_enabled", "1" if notif_var.get() else "0")

        ctk.CTkSwitch(
            card, text="Enable lock warnings",
            variable=notif_var,
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.TEXT,
            fg_color="#2a2a3e", progress_color=self.ACCENT,
            command=toggle_notif,
        ).pack(anchor="w", pady=(0, 12))

        for minutes, key in [(60, "notify_60min"), (30, "notify_30min"),
                              (15, "notify_15min"), (5, "notify_5min"), (1, "notify_1min")]:
            var = ctk.BooleanVar(value=get_setting(key, "1") == "1")

            def _cmd(k=key, v=var):
                set_setting(k, "1" if v.get() else "0")

            ctk.CTkCheckBox(
                card,
                text=f"  {minutes} minute{'s' if minutes > 1 else ''} before lock",
                variable=var,
                font=ctk.CTkFont("Segoe UI Variable", 13),
                text_color=self.MUTED,
                fg_color=self.ACCENT, hover_color="#6355d4",
                checkmark_color="white",
                command=_cmd,
            ).pack(anchor="w", pady=3)

        ctk.CTkFrame(card, fg_color="transparent", height=12).pack()

    def _build_theme_section(self, parent):
        card = self._card(parent, "🎨 Appearance")

        theme_var = ctk.StringVar(value=get_setting("theme", "dark"))

        def set_theme(t: str):
            set_setting("theme", t)
            ctk.set_appearance_mode(t)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(anchor="w", pady=(0, 16))

        for val, label in [("dark", "Dark"), ("light", "Light"), ("system", "System")]:
            ctk.CTkRadioButton(
                row, text=label, variable=theme_var, value=val,
                font=ctk.CTkFont("Segoe UI Variable", 13),
                text_color=self.TEXT, fg_color=self.ACCENT,
                command=lambda t=val: set_theme(t),
            ).pack(side="left", padx=(0, 20))

    def _build_emergency_section(self, parent):
        card = self._card(parent, "🚨 Emergency Unlock Settings")

        self._section_label(
            card, "Monthly Limit",
            "Maximum emergency unlocks allowed per month"
        )

        limit_var = ctk.StringVar(value=get_setting("emergency_unlock_limit", "3"))
        limit_entry = ctk.CTkEntry(
            card, textvariable=limit_var,
            width=80, height=40, justify="center",
            fg_color=self.SURFACE2, border_color=self.ACCENT,
            text_color=self.TEXT,
            font=ctk.CTkFont("Segoe UI Variable", 16, weight="bold"),
            corner_radius=10,
        )
        limit_entry.pack(anchor="w", pady=(4, 8))

        limit_status = self._status_label(card)

        def save_limit():
            try:
                v = int(limit_var.get())
                assert 1 <= v <= 20
                set_setting("emergency_unlock_limit", str(v))
                limit_status.configure(text="✓ Saved", text_color=self.SUCCESS)
            except Exception:
                limit_status.configure(text="❌ Enter a number 1–20", text_color=self.DANGER)

        ctk.CTkButton(
            card, text="Save Limit",
            fg_color=self.ACCENT, hover_color="#6355d4",
            corner_radius=10, height=38, width=140,
            font=ctk.CTkFont("Segoe UI Variable", 13),
            command=save_limit,
        ).pack(anchor="w", pady=(0, 20))

    # ── Password actions ──────────────────────────────────────────────────────

    def _update_app_password(self):
        old = self._pw_old.get()
        new = self._pw_new.get()
        confirm = self._pw_confirm.get()

        if has_app_password() and not verify_app_password(old):
            self._pw_status.configure(text="❌ Current password incorrect", text_color=self.DANGER)
            return
        if len(new) < 4:
            self._pw_status.configure(text="❌ Password must be ≥ 4 characters", text_color=self.DANGER)
            return
        if new != confirm:
            self._pw_status.configure(text="❌ Passwords don't match", text_color=self.DANGER)
            return
        set_app_password(new)
        self._pw_status.configure(text="✓ App password updated", text_color=self.SUCCESS)
        for e in (self._pw_old, self._pw_new, self._pw_confirm):
            e.delete(0, "end")

    def _update_master_password(self):
        new = self._mw_new.get()
        confirm = self._mw_confirm.get()
        if len(new) < 4:
            self._mw_status.configure(text="❌ Password must be ≥ 4 characters", text_color=self.DANGER)
            return
        if new != confirm:
            self._mw_status.configure(text="❌ Passwords don't match", text_color=self.DANGER)
            return
        set_master_password(new)
        self._mw_status.configure(text="✓ Master password updated", text_color=self.SUCCESS)
        for e in (self._mw_new, self._mw_confirm):
            e.delete(0, "end")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _card(self, parent, title: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=self.SURFACE, corner_radius=20)
        card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(
            card, text=title,
            font=ctk.CTkFont("Segoe UI Variable", 15, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=20, pady=(20, 12))
        return card

    def _section_label(self, parent, title: str, subtitle: str = ""):
        ctk.CTkLabel(parent, text=title,
                     font=ctk.CTkFont("Segoe UI Variable", 13, weight="bold"),
                     text_color=self.TEXT).pack(anchor="w", padx=20)
        if subtitle:
            ctk.CTkLabel(parent, text=subtitle,
                         font=ctk.CTkFont("Segoe UI Variable", 11),
                         text_color=self.MUTED).pack(anchor="w", padx=20, pady=(0, 6))

    def _pw_entry(self, parent, placeholder: str) -> ctk.CTkEntry:
        e = ctk.CTkEntry(
            parent, show="●", width=320, height=40,
            corner_radius=10, fg_color=self.SURFACE2,
            border_color="#2a2a3e", text_color=self.TEXT,
            font=ctk.CTkFont("Segoe UI Variable", 14),
            placeholder_text=placeholder,
        )
        e.pack(anchor="w", padx=20, pady=3)
        return e

    def _status_label(self, parent) -> ctk.CTkLabel:
        lbl = ctk.CTkLabel(parent, text="",
                           font=ctk.CTkFont("Segoe UI Variable", 12),
                           text_color=self.MUTED)
        lbl.pack(anchor="w", padx=20, pady=(0, 4))
        return lbl

    def _separator(self, parent):
        ctk.CTkFrame(parent, fg_color="#2a2a3e", height=1).pack(fill="x", padx=20, pady=12)
