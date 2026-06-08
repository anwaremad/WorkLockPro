"""
WorkLock Pro - Lock Screen
Full-screen, borderless, always-on-top lock screen with countdown.
"""

import tkinter as tk
import customtkinter as ctk
from datetime import datetime
import math
import logging
from screeninfo import get_monitors


logger = logging.getLogger(__name__)


class LockScreen(ctk.CTkToplevel):
    """Premium full-screen lock overlay."""

    # Color palette
    BG         = "#0a0a0f"
    SURFACE    = "#13131a"
    ACCENT     = "#7c6af7"
    ACCENT2    = "#5eead4"
    TEXT_PRI   = "#f0f0ff"
    TEXT_SEC   = "#8888aa"
    DANGER     = "#ff4d6d"

    def __init__(self, master, schedule_service, emergency_callback=None):
        super().__init__(master)
        self._schedule_service = schedule_service
        self._emergency_callback = emergency_callback
        self._pulse = 0.0
        self._ring_phase = 0.0
        self._attempt_count = 0
        self._max_attempts = 5

        self._setup_window()
        self._build_ui()

        self._extra_windows = []
        self._create_secondary_monitors()

        self._start_animation()
        self._tick()

# ── Monitor Setup ──────────────────────────────────────────────────────────

    def _create_secondary_monitors(self):
        try:
            monitors = get_monitors()

            # الشاشة الرئيسية متغطية بالفعل
            for monitor in monitors[1:]:

                win = ctk.CTkToplevel(self)

                win.overrideredirect(True)
                win.attributes("-topmost", True)

                win.geometry(
                    f"{monitor.width}x{monitor.height}"
                    f"+{monitor.x}+{monitor.y}"
                )

                win.configure(fg_color=self.BG)

                frame = ctk.CTkFrame(
                    win,
                    fg_color="transparent"
                )
                frame.place(
                    relx=0.5,
                    rely=0.5,
                    anchor="center"
                )

                ctk.CTkLabel(
                    frame,
                    text="🔒",
                    font=ctk.CTkFont(size=80),
                    text_color=self.ACCENT
                ).pack()

                ctk.CTkLabel(
                    frame,
                    text="Device Locked",
                    font=ctk.CTkFont(size=32, weight="bold"),
                    text_color=self.TEXT_PRI
                ).pack(pady=20)

                self._extra_windows.append(win)

        except Exception as e:
            print("MONITOR ERROR:", e)

    def destroy(self):

        for win in getattr(self, "_extra_windows", []):
            try:
                win.destroy()
            except:
                pass

        super().destroy()

    # ── Window setup ──────────────────────────────────────────────────────────
    def _setup_window(self):
        self.title("WorkLock Pro")
        self.configure(fg_color=self.BG)

        # Full-screen
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{sw}x{sh}+0+0")

        # Borderless, always on top
        self.attributes("-fullscreen", True)
        self.attributes("-topmost", True)
        self.lift()
        self.focus_force()

        # Block all close/escape attempts
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self.bind("<Escape>", lambda e: "break")
        self.bind("<Alt-F4>", lambda e: "break")

        # Keep on top periodically
        self._keep_on_top()

    def _keep_on_top(self):
        try:
            self.lift()
            self.attributes("-topmost", True)
            self.focus_force()
        except Exception:
            pass
        self.after(500, self._keep_on_top)

    # ── UI Layout ─────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Background canvas for animated elements
        self._canvas = tk.Canvas(
            self,
            bg=self.BG,
            highlightthickness=0,
        )
        self._canvas.place(relx=0, rely=0, relwidth=1, relheight=1)

        # Central container
        container = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        container.place(relx=0.5, rely=0.5, anchor="center")

        # Lock icon (Unicode)
        self._lock_label = ctk.CTkLabel(
            container,
            text="🔒",
            font=ctk.CTkFont("Segoe UI", 72),
            text_color=self.ACCENT,
        )
        self._lock_label.pack(pady=(0, 16))

        # "Device Locked" heading
        ctk.CTkLabel(
            container,
            text="Device Locked",
            font=ctk.CTkFont("Segoe UI Variable", 40, weight="bold"),
            text_color=self.TEXT_PRI,
        ).pack()

        # Subtitle
        self._subtitle = ctk.CTkLabel(
            container,
            text="",
            font=ctk.CTkFont("Segoe UI Variable", 16),
            text_color=self.TEXT_SEC,
        )
        self._subtitle.pack(pady=(8, 0))

        # Countdown frame
        cd_frame = ctk.CTkFrame(
            container,
            fg_color=self.SURFACE,
            corner_radius=20,
        )
        cd_frame.pack(pady=40, ipadx=48, ipady=24)

        ctk.CTkLabel(
            cd_frame,
            text="TIME REMAINING",
            font=ctk.CTkFont("Segoe UI Variable", 11, weight="bold"),
            text_color=self.TEXT_SEC,
        ).pack(pady=(0, 8))

        self._countdown_label = ctk.CTkLabel(
            cd_frame,
            text="00:00:00",
            font=ctk.CTkFont("Segoe UI Variable", 64, weight="bold"),
            text_color=self.ACCENT,
        )
        self._countdown_label.pack()

        self._next_unlock_label = ctk.CTkLabel(
            cd_frame,
            text="",
            font=ctk.CTkFont("Segoe UI Variable", 14),
            text_color=self.TEXT_SEC,
        )
        self._next_unlock_label.pack(pady=(8, 0))

        # Current time
        self._time_label = ctk.CTkLabel(
            container,
            text="",
            font=ctk.CTkFont("Segoe UI Variable", 20),
            text_color=self.TEXT_SEC,
        )
        self._time_label.pack(pady=(0, 32))

        # Emergency unlock button
        self._emergency_btn = ctk.CTkButton(
            container,
            text="Emergency Unlock",
            font=ctk.CTkFont("Segoe UI Variable", 14),
            fg_color="transparent",
            border_width=1,
            border_color=self.TEXT_SEC,
            text_color=self.TEXT_SEC,
            hover_color=self.SURFACE,
            corner_radius=12,
            width=200,
            height=40,
            command=self._show_emergency_dialog,
        )
        self._emergency_btn.pack()

        # Particles on canvas
        self._particles: list[dict] = []
        self._init_particles()

    def _init_particles(self):
        import random
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        for _ in range(40):
            self._particles.append({
                "x": random.uniform(0, sw),
                "y": random.uniform(0, sh),
                "r": random.uniform(1, 3),
                "vx": random.uniform(-0.3, 0.3),
                "vy": random.uniform(-0.5, -0.1),
                "alpha": random.uniform(0.3, 0.8),
            })

    # ── Animation ─────────────────────────────────────────────────────────────

    def _start_animation(self):
        self._animate()

    def _animate(self):
        try:
            self._pulse = (self._pulse + 0.04) % (2 * math.pi)
            self._ring_phase = (self._ring_phase + 1) % 360
            self._draw_particles()

            # Pulse lock icon
            scale = 1.0 + 0.06 * math.sin(self._pulse)
            size = int(72 * scale)
            try:
                self._lock_label.configure(font=ctk.CTkFont("Segoe UI", size))
            except Exception:
                pass

            self.after(50, self._animate)
        except Exception:
            pass

    def _draw_particles(self):
        try:
            c = self._canvas
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            c.delete("particle")
            for p in self._particles:
                p["x"] = (p["x"] + p["vx"]) % sw
                p["y"] = p["y"] + p["vy"]
                if p["y"] < 0:
                    p["y"] = sh
                alpha_hex = format(int(p["alpha"] * 255), "02x")
                color = f"#7c6a{alpha_hex}" if len(alpha_hex) == 2 else "#7c6a80"
                try:
                    color = f"#{int(124):02x}{int(106):02x}{int(p['alpha']*200):02x}"
                except Exception:
                    color = self.ACCENT
                c.create_oval(
                    p["x"] - p["r"], p["y"] - p["r"],
                    p["x"] + p["r"], p["y"] + p["r"],
                    fill=color, outline="", tags="particle"
                )
        except Exception:
            pass

    # ── Clock & Countdown ─────────────────────────────────────────────────────

    def _tick(self):
        try:
            now = datetime.now()
            self._time_label.configure(
                text=now.strftime("%A, %B %d  ·  %I:%M:%S %p")
            )

            next_unlock = self._schedule_service.get_next_unlock_time()
            if next_unlock:
                delta = next_unlock - now
                total_secs = max(0, int(delta.total_seconds()))
                h = total_secs // 3600
                m = (total_secs % 3600) // 60
                s = total_secs % 60
                self._countdown_label.configure(text=f"{h:02d}:{m:02d}:{s:02d}")
                self._next_unlock_label.configure(
                    text=f"Access restored at {next_unlock.strftime('%I:%M %p')}"
                )
                self._subtitle.configure(
                    text=f"Your device will unlock at {next_unlock.strftime('%I:%M %p')}"
                )

            # Check if we should unlock
            if not self._schedule_service.is_locked_now():
                self.destroy()
                return

        except Exception as e:
            logger.debug("Tick error: %s", e)

        self.after(1000, self._tick)

    # ── Emergency Dialog ──────────────────────────────────────────────────────

    def _show_emergency_dialog(self):
        from security.security_manager import get_emergency_unlocks_remaining

        remaining = get_emergency_unlocks_remaining()
        if remaining <= 0:
            self._show_message("No Emergency Unlocks", "Monthly limit reached (3/3).")
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title("Emergency Unlock")
        dialog.configure(fg_color=self.SURFACE)
        dialog.geometry("420x340")
        dialog.resizable(False, False)
        dialog.attributes("-topmost", True)
        dialog.grab_set()

        ctk.CTkLabel(
            dialog,
            text="Emergency Unlock",
            font=ctk.CTkFont("Segoe UI Variable", 22, weight="bold"),
            text_color=self.TEXT_PRI,
        ).pack(pady=(32, 4))

        ctk.CTkLabel(
            dialog,
            text=f"{remaining} unlock(s) remaining this month",
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.DANGER,
        ).pack(pady=(0, 24))

        ctk.CTkLabel(
            dialog, text="Master Password",
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.TEXT_SEC,
        ).pack()

        pw_entry = ctk.CTkEntry(
            dialog, show="●", width=280, height=44,
            corner_radius=12,
            fg_color="#1e1e2e",
            border_color=self.ACCENT,
            text_color=self.TEXT_PRI,
            font=ctk.CTkFont("Segoe UI Variable", 15),
        )
        pw_entry.pack(pady=8)
        pw_entry.focus()

        ctk.CTkLabel(
            dialog, text="Reason (optional)",
            font=ctk.CTkFont("Segoe UI Variable", 13),
            text_color=self.TEXT_SEC,
        ).pack()

        reason_entry = ctk.CTkEntry(
            dialog, width=280, height=36,
            corner_radius=12,
            fg_color="#1e1e2e",
            border_color=self.TEXT_SEC,
            text_color=self.TEXT_PRI,
            font=ctk.CTkFont("Segoe UI Variable", 13),
        )
        reason_entry.pack(pady=8)

        status_lbl = ctk.CTkLabel(
            dialog, text="",
            font=ctk.CTkFont("Segoe UI Variable", 12),
            text_color=self.DANGER,
        )
        status_lbl.pack()

        def attempt_unlock():
            from security.security_manager import perform_emergency_unlock
            pw = pw_entry.get()
            reason = reason_entry.get()
            ok, msg = perform_emergency_unlock(pw, reason)
            if ok:
                dialog.destroy()
                if self._emergency_callback:
                    self._emergency_callback()
                self.destroy()
            else:
                self._attempt_count += 1
                status_lbl.configure(text=f"❌ {msg}")
                if self._attempt_count >= self._max_attempts:
                    from database.db_manager import log_event
                    log_event("bypass_attempt", "Too many emergency unlock attempts", "critical")
                    dialog.destroy()

        ctk.CTkButton(
            dialog,
            text="Unlock",
            font=ctk.CTkFont("Segoe UI Variable", 15, weight="bold"),
            fg_color=self.ACCENT,
            hover_color="#6355d4",
            text_color="white",
            corner_radius=12,
            width=280, height=44,
            command=attempt_unlock,
        ).pack(pady=12)

        pw_entry.bind("<Return>", lambda e: attempt_unlock())

    def _show_message(self, title: str, msg: str):
        d = ctk.CTkToplevel(self)
        d.configure(fg_color=self.SURFACE)
        d.geometry("340x180")
        d.attributes("-topmost", True)
        d.grab_set()
        ctk.CTkLabel(d, text=title, font=ctk.CTkFont("Segoe UI Variable", 18, weight="bold"),
                     text_color=self.TEXT_PRI).pack(pady=(28, 8))
        ctk.CTkLabel(d, text=msg, font=ctk.CTkFont("Segoe UI Variable", 13),
                     text_color=self.TEXT_SEC).pack()
        ctk.CTkButton(d, text="OK", width=120, command=d.destroy,
                      fg_color=self.ACCENT, corner_radius=10).pack(pady=20)
