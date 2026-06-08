"""
WorkLock Pro - Main Application Window
Sidebar navigation, view routing, system tray integration.
"""

import sys
import threading
import logging
import customtkinter as ctk
from datetime import datetime

logger = logging.getLogger(__name__)

# Color constants
BG      = "#0a0a0f"
SIDEBAR = "#0d0d14"
SURFACE = "#13131a"
ACCENT  = "#7c6af7"
ACCENT2 = "#5eead4"
TEXT    = "#f0f0ff"
MUTED   = "#8888aa"
DANGER  = "#ff4d6d"

NAV_ITEMS = [
    ("overview",   "Overview",    "⊞"),
    ("schedule",   "Schedule",    "🕐"),
    ("stats",      "Statistics",  "📊"),
    ("security",   "Security",    "🛡️"),
    ("logs",       "Logs",        "📋"),
    ("settings",   "Settings",    "⚙️"),
]


class MainWindow(ctk.CTk):
    def __init__(self, schedule_service, time_monitor):
        super().__init__()
        self._svc = schedule_service
        self._monitor = time_monitor
        self._lock_screen = None
        self._current_page = None
        self._nav_buttons: dict[str, ctk.CTkButton] = {}

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._setup_window()
        self._build_ui()
        self._navigate("overview")
        self._start_lock_check()

    # ── Window setup ──────────────────────────────────────────────────────────

    def _setup_window(self):
        self.title("WorkLock Pro")
        self.geometry("1100x720")
        self.minsize(900, 600)
        self.configure(fg_color=BG)

        # Center on screen
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - 1100) // 2
        y = (sh - 720) // 2
        self.geometry(f"1100x720+{x}+{y}")

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── UI Layout ─────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Root grid: sidebar | main
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content_area()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(
            self,
            fg_color=SIDEBAR,
            corner_radius=0,
            width=220,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        # App logo / name
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo_frame.pack(pady=(28, 8), padx=20, fill="x")

        ctk.CTkLabel(
            logo_frame, text="🔐",
            font=ctk.CTkFont("Segoe UI", 28),
        ).pack(side="left")

        name_col = ctk.CTkFrame(logo_frame, fg_color="transparent")
        name_col.pack(side="left", padx=8)

        ctk.CTkLabel(
            name_col, text="WorkLock",
            font=ctk.CTkFont("Segoe UI Variable", 17, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            name_col, text="Pro",
            font=ctk.CTkFont("Segoe UI Variable", 11),
            text_color=ACCENT,
        ).pack(anchor="w")

        # Divider
        ctk.CTkFrame(sidebar, fg_color="#1e1e2e", height=1).pack(fill="x", padx=16, pady=16)

        # Navigation items
        nav_container = ctk.CTkFrame(sidebar, fg_color="transparent")
        nav_container.pack(fill="x", padx=12)

        for page_id, label, icon in NAV_ITEMS:
            btn = ctk.CTkButton(
                nav_container,
                text=f"  {icon}  {label}",
                font=ctk.CTkFont("Segoe UI Variable", 14),
                fg_color="transparent",
                hover_color="#1e1e2e",
                text_color=MUTED,
                anchor="w",
                height=44,
                corner_radius=10,
                command=lambda pid=page_id: self._navigate(pid),
            )
            btn.pack(fill="x", pady=2)
            self._nav_buttons[page_id] = btn

        # Spacer
        ctk.CTkFrame(sidebar, fg_color="transparent").pack(expand=True)

        # Status indicator at bottom
        self._sidebar_status = ctk.CTkFrame(sidebar, fg_color="transparent")
        self._sidebar_status.pack(fill="x", padx=16, pady=20)
        self._update_sidebar_status()

    def _build_content_area(self):
        self._content = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0,
        )
        self._content.grid(row=0, column=1, sticky="nsew")
        self._content.grid_columnconfigure(0, weight=1)
        self._content.grid_rowconfigure(0, weight=1)

    # ── Navigation ────────────────────────────────────────────────────────────

    def _navigate(self, page_id: str):
        # Update button states
        for pid, btn in self._nav_buttons.items():
            if pid == page_id:
                btn.configure(fg_color="#1e1e2e", text_color=TEXT)
            else:
                btn.configure(fg_color="transparent", text_color=MUTED)

        # Clear content
        for w in self._content.winfo_children():
            w.destroy()

        self._current_page = page_id

        if page_id == "overview":
            from ui.overview_view import OverviewView
            view = OverviewView(self._content, schedule_service=self._svc)
        elif page_id == "schedule":
            from ui.schedule_view import ScheduleView
            view = ScheduleView(self._content, schedule_service=self._svc)
        elif page_id == "stats":
            from analytics.analytics_view import AnalyticsView
            view = AnalyticsView(self._content)
        elif page_id == "security":
            from ui.security_view import SecurityView
            view = SecurityView(self._content, time_monitor=self._monitor)
        elif page_id == "logs":
            from ui.logs_view import LogsView
            view = LogsView(self._content)
        elif page_id == "settings":
            from ui.settings_view import SettingsView
            view = SettingsView(self._content)
        else:
            return

        view.pack(fill="both", expand=True)

    # ── Lock screen management ────────────────────────────────────────────────

    def _start_lock_check(self):
        self._check_lock_state()

    def _check_lock_state(self):
        try:
            should_lock = self._svc.is_locked_now()
            has_screen  = (
                self._lock_screen is not None
                and self._lock_screen.winfo_exists()
            )

            if should_lock and not has_screen:
                self._show_lock_screen()
            elif not should_lock and has_screen:
                self._hide_lock_screen()

        except Exception as e:
            logger.debug("Lock check error: %s", e)

        self.after(2000, self._check_lock_state)

    def _show_lock_screen(self):
        from lockscreen.lock_screen import LockScreen
        self._lock_screen = LockScreen(
            self,
            schedule_service=self._svc,
            emergency_callback=self._on_emergency_unlock,
        )
        logger.info("Lock screen shown.")

    def _hide_lock_screen(self):
        if self._lock_screen and self._lock_screen.winfo_exists():
            self._lock_screen.destroy()
        self._lock_screen = None
        logger.info("Lock screen hidden.")

    def _on_emergency_unlock(self):
        self._hide_lock_screen()
        self._svc.set_emergency_override(30)
        self._update_sidebar_status()

    # ── Sidebar status ────────────────────────────────────────────────────────

    def _update_sidebar_status(self):
        for w in self._sidebar_status.winfo_children():
            w.destroy()

        locked = self._svc.is_locked_now()
        color  = DANGER if locked else ACCENT2
        icon   = "🔒" if locked else "🔓"
        status = "Locked" if locked else "Unlocked"

        indicator = ctk.CTkFrame(
            self._sidebar_status,
            fg_color=SURFACE,
            corner_radius=10,
        )
        indicator.pack(fill="x")

        row = ctk.CTkFrame(indicator, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=10)

        ctk.CTkFrame(row, fg_color=color, corner_radius=50, width=8, height=8).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(
            row, text=f"{icon} {status}",
            font=ctk.CTkFont("Segoe UI Variable", 12),
            text_color=color,
        ).pack(side="left")

        self.after(5000, self._update_sidebar_status)

    # ── Window events ─────────────────────────────────────────────────────────

    def _on_close(self):
        # Minimize to tray instead of closing
        self.withdraw()
        self._setup_tray()

    def _setup_tray(self):
        """Try to create a system tray icon."""
        try:
            import pystray
            from PIL import Image, ImageDraw

            # Create a simple icon
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.ellipse([4, 4, 60, 60], fill=(124, 106, 247))
            d.text((20, 18), "🔐", fill="white")

            def on_show(icon, item):
                icon.stop()
                self.after(0, self.deiconify)

            def on_quit(icon, item):
                icon.stop()
                self.after(0, self.destroy)

            menu = pystray.Menu(
                pystray.MenuItem("Show WorkLock Pro", on_show, default=True),
                pystray.MenuItem("Quit", on_quit),
            )

            tray = pystray.Icon("WorkLock Pro", img, "WorkLock Pro", menu)
            threading.Thread(target=tray.run, daemon=True).start()
        except ImportError:
            # pystray not available, just minimize
            self.iconify()
        except Exception as e:
            logger.debug("Tray error: %s", e)
            self.iconify()

    def on_lock(self):
        """Called by schedule service when lock activates."""
        self.after(0, self._check_lock_state)

    def on_unlock(self):
        """Called by schedule service when lock deactivates."""
        self.after(0, self._check_lock_state)
