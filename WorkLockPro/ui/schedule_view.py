"""
WorkLock Pro - Schedule View
Configure allowed usage hours. Password-protected.
"""

import customtkinter as ctk
from database.db_manager import get_active_schedule, update_schedule
from security.security_manager import verify_app_password, has_app_password


class ScheduleView(ctk.CTkFrame):
    SURFACE = "#13131a"
    ACCENT  = "#7c6af7"
    TEXT    = "#f0f0ff"
    MUTED   = "#8888aa"
    DANGER  = "#ff4d6d"

    def __init__(self, master, schedule_service=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._svc = schedule_service
        self._unlocked = not has_app_password()
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self,
            text="Schedule",
            font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=32, pady=(28, 4))

        ctk.CTkLabel(
            self,
            text="Define when your device is accessible",
            font=ctk.CTkFont("Segoe UI Variable", 14),
            text_color=self.MUTED,
        ).pack(anchor="w", padx=32, pady=(0, 24))

        if not self._unlocked:
            self._build_lock_gate()
        else:
            self._build_schedule_editor()

    def _build_lock_gate(self):
        card = ctk.CTkFrame(self, fg_color=self.SURFACE, corner_radius=20)
        card.pack(padx=32, pady=8)

        ctk.CTkLabel(
            card, text="🔑",
            font=ctk.CTkFont("Segoe UI", 40),
        ).pack(pady=(32, 8))

        ctk.CTkLabel(
            card, text="Password Required",
            font=ctk.CTkFont("Segoe UI Variable", 20, weight="bold"),
            text_color=self.TEXT,
        ).pack()

        ctk.CTkLabel(
            card, text="Enter your app password to edit the schedule",
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.MUTED,
        ).pack(pady=(4, 20))

        self._pw_entry = ctk.CTkEntry(
            card, show="●", width=280, height=44,
            corner_radius=12, fg_color="#1e1e2e",
            border_color=self.ACCENT, text_color=self.TEXT,
            font=ctk.CTkFont("Segoe UI Variable", 15),
            placeholder_text="Enter password",
        )
        self._pw_entry.pack(pady=(0, 8))

        self._err_label = ctk.CTkLabel(
            card, text="",
            font=ctk.CTkFont("Segoe UI Variable", 12),
            text_color=self.DANGER,
        )
        self._err_label.pack()

        ctk.CTkButton(
            card, text="Unlock",
            font=ctk.CTkFont("Segoe UI Variable", 15, weight="bold"),
            fg_color=self.ACCENT, hover_color="#6355d4",
            corner_radius=12, width=280, height=44,
            command=self._try_unlock,
        ).pack(pady=(8, 32))

        self._pw_entry.bind("<Return>", lambda e: self._try_unlock())

    def _try_unlock(self):
        pw = self._pw_entry.get()
        if verify_app_password(pw):
            self._unlocked = True
            for w in self.winfo_children():
                w.destroy()
            self._build_schedule_editor()
        else:
            self._err_label.configure(text="❌ Incorrect password")

    def _build_schedule_editor(self):
        schedule = get_active_schedule()
        start = schedule["start_time"] if schedule else "05:00"
        end   = schedule["end_time"]   if schedule else "21:00"

        start_h, start_m = start.split(":")
        end_h, end_m = end.split(":")

        card = ctk.CTkFrame(self, fg_color=self.SURFACE, corner_radius=20)
        card.pack(fill="x", padx=32, pady=8)

        ctk.CTkLabel(
            card, text="Allowed Usage Window",
            font=ctk.CTkFont("Segoe UI Variable", 16, weight="bold"),
            text_color=self.TEXT,
        ).pack(anchor="w", padx=24, pady=(24, 4))

        ctk.CTkLabel(
            card, text="Device is accessible between these hours",
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.MUTED,
        ).pack(anchor="w", padx=24, pady=(0, 20))

        # Time pickers
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(padx=24, pady=(0, 24))

        # Start time
        start_frame = ctk.CTkFrame(row, fg_color="#1e1e2e", corner_radius=16)
        start_frame.pack(side="left", padx=(0, 16), ipadx=20, ipady=16)

        ctk.CTkLabel(
            start_frame, text="Unlock Time",
            font=ctk.CTkFont("Segoe UI Variable", 12, weight="bold"),
            text_color=self.MUTED,
        ).pack(pady=(0, 8))

        start_row = ctk.CTkFrame(start_frame, fg_color="transparent")
        start_row.pack()

        self._start_h = ctk.CTkEntry(
            start_row, width=64, height=48,
            justify="center",
            font=ctk.CTkFont("Segoe UI Variable", 24, weight="bold"),
            fg_color="transparent", border_color=self.ACCENT,
            text_color=self.TEXT, corner_radius=10,
        )
        self._start_h.insert(0, start_h)
        self._start_h.pack(side="left")

        ctk.CTkLabel(start_row, text=":", font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
                     text_color=self.ACCENT).pack(side="left", padx=4)

        self._start_m = ctk.CTkEntry(
            start_row, width=64, height=48,
            justify="center",
            font=ctk.CTkFont("Segoe UI Variable", 24, weight="bold"),
            fg_color="transparent", border_color=self.ACCENT,
            text_color=self.TEXT, corner_radius=10,
        )
        self._start_m.insert(0, start_m)
        self._start_m.pack(side="left")

        # Arrow
        ctk.CTkLabel(row, text="→",
                     font=ctk.CTkFont("Segoe UI Variable", 28),
                     text_color=self.MUTED).pack(side="left", padx=8)

        # End time
        end_frame = ctk.CTkFrame(row, fg_color="#1e1e2e", corner_radius=16)
        end_frame.pack(side="left", ipadx=20, ipady=16)

        ctk.CTkLabel(
            end_frame, text="Lock Time",
            font=ctk.CTkFont("Segoe UI Variable", 12, weight="bold"),
            text_color=self.MUTED,
        ).pack(pady=(0, 8))

        end_row = ctk.CTkFrame(end_frame, fg_color="transparent")
        end_row.pack()

        self._end_h = ctk.CTkEntry(
            end_row, width=64, height=48,
            justify="center",
            font=ctk.CTkFont("Segoe UI Variable", 24, weight="bold"),
            fg_color="transparent", border_color=self.DANGER,
            text_color=self.TEXT, corner_radius=10,
        )
        self._end_h.insert(0, end_h)
        self._end_h.pack(side="left")

        ctk.CTkLabel(end_row, text=":",
                     font=ctk.CTkFont("Segoe UI Variable", 28, weight="bold"),
                     text_color=self.DANGER).pack(side="left", padx=4)

        self._end_m = ctk.CTkEntry(
            end_row, width=64, height=48,
            justify="center",
            font=ctk.CTkFont("Segoe UI Variable", 24, weight="bold"),
            fg_color="transparent", border_color=self.DANGER,
            text_color=self.TEXT, corner_radius=10,
        )
        self._end_m.insert(0, end_m)
        self._end_m.pack(side="left")

        self._status_lbl = ctk.CTkLabel(
            card, text="",
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.MUTED,
        )
        self._status_lbl.pack(pady=4)

        ctk.CTkButton(
            card, text="Save Schedule",
            font=ctk.CTkFont("Segoe UI Variable", 15, weight="bold"),
            fg_color=self.ACCENT, hover_color="#6355d4",
            corner_radius=12, height=44, width=220,
            command=self._save,
        ).pack(pady=(0, 24))

    def _save(self):
        try:
            sh = int(self._start_h.get())
            sm = int(self._start_m.get())
            eh = int(self._end_h.get())
            em = int(self._end_m.get())
            assert 0 <= sh <= 23 and 0 <= sm <= 59
            assert 0 <= eh <= 23 and 0 <= em <= 59
        except Exception:
            self._status_lbl.configure(text="❌ Invalid time values", text_color=self.DANGER)
            return

        start_str = f"{sh:02d}:{sm:02d}"
        end_str   = f"{eh:02d}:{em:02d}"
        update_schedule(start_str, end_str)
        if self._svc:
            self._svc.reload()
        self._status_lbl.configure(
            text=f"✓ Schedule saved: {start_str} → {end_str}",
            text_color="#5eead4",
        )
