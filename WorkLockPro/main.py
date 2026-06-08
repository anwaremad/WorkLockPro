"""
WorkLock Pro - Main Entry Point
Initializes all services and launches the application.
"""

import sys
import os
import logging
import threading

from lockscreen.lock_screen import LockScreen
from services import schedule_service
from ui.main_window import MainWindow

# ── Ensure project root is on path ───────────────────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# ── Configure logging ─────────────────────────────────────────────────────────
LOG_DIR = os.path.join(PROJECT_ROOT, "database")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "worklock.log"), encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("main")


def main():
    logger.info("WorkLock Pro starting up...")

    # 1. Initialize database
    from database.db_manager import initialize_database, start_session, log_event
    initialize_database()
    log_event("app_start", "WorkLock Pro started")

    # Track usage session
    session_id = start_session()

    # 2. Start schedule service
    from services.schedule_service import ScheduleService
    schedule_service = ScheduleService()

    # 3. Start time monitor
    from security.security_manager import TimeMonitor

    def on_security_alert(alert_type: str, details: str):
        from database.db_manager import log_event as _log
        _log(alert_type, details, "critical")

    time_monitor = TimeMonitor(callback=on_security_alert, interval=30.0)
    time_monitor.start()

    # 4. Launch GUI
    import customtkinter as ctk
    from database.db_manager import get_setting

    theme = get_setting("theme", "dark")
    ctk.set_appearance_mode(theme if theme in ("dark", "light", "system") else "dark")

    from ui.main_window import MainWindow

    def on_lock():
        if hasattr(app, "on_lock"):
            app.after(0, app.on_lock)

    def on_unlock():
        if hasattr(app, "on_unlock"):
            app.after(0, app.on_unlock)

    schedule_service.lock_callback = on_lock
    schedule_service.unlock_callback = on_unlock
    schedule_service.start()

    app = MainWindow(schedule_service, time_monitor)

    from lockscreen.lock_screen import LockScreen

    test_lock = LockScreen(
    app,
    schedule_service
)
    def cleanup():
        try:
            from database.db_manager import end_session, log_event as _log
            end_session(session_id)
            _log("app_stop", "WorkLock Pro stopped")
            schedule_service.stop()
            time_monitor.stop()
        except Exception as e:
            logger.error("Cleanup error: %s", e)

    app.protocol("WM_DELETE_WINDOW", lambda: (cleanup() or app.destroy()))

    logger.info("GUI launched.")
    app.mainloop()

    cleanup()
    logger.info("WorkLock Pro shut down cleanly.")


if __name__ == "__main__":
    main()
