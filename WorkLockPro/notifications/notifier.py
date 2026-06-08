"""
WorkLock Pro - Notification Service
Sends Windows toast notifications before lock events.
"""

import logging
import threading
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def _send_toast(title: str, message: str):
    """Try multiple Windows notification methods."""
    try:
        from winotify import Notification, audio
        toast = Notification(
            app_id="WorkLock Pro",
            title=title,
            msg=message,
            duration="short",
        )
        toast.set_audio(audio.Default, loop=False)
        toast.show()
        return
    except Exception:
        pass

    try:
        from plyer import notification
        notification.notify(
            title=title,
            message=message,
            app_name="WorkLock Pro",
            timeout=8,
        )
        return
    except Exception:
        pass

    # Fallback: Windows MessageBox (non-blocking)
    try:
        import ctypes
        threading.Thread(
            target=lambda: ctypes.windll.user32.MessageBoxW(
                0, message, f"WorkLock Pro — {title}", 0x40 | 0x1000
            ),
            daemon=True,
        ).start()
    except Exception as e:
        logger.error("All notification methods failed: %s", e)


def notify_lock_warning(minutes_remaining: int, lock_time_str: str):
    if minutes_remaining == 60:
        title = "1 hour until device lock"
        msg = f"Your device will lock at {lock_time_str}. Please save your work."
    elif minutes_remaining == 30:
        title = "30 minutes until device lock"
        msg = f"Your device will lock at {lock_time_str}. Please save your work."
    elif minutes_remaining == 15:
        title = "15 minutes until device lock"
        msg = f"Device locking soon at {lock_time_str}. Save all open work now."
    elif minutes_remaining == 5:
        title = "⚠️ 5 minutes until device lock"
        msg = f"Device locks at {lock_time_str}. Save everything immediately!"
    elif minutes_remaining == 1:
        title = "🔒 1 minute until device lock!"
        msg = "Device is about to lock. Save your work NOW."
    else:
        title = f"{minutes_remaining} minutes until device lock"
        msg = f"Device will lock at {lock_time_str}."

    logger.info("Sending notification: %s", title)
    _send_toast(title, msg)


def notify_locked():
    _send_toast("🔒 Device Locked", "WorkLock Pro has restricted access until the next allowed period.")


def notify_unlocked(unlock_time_str: str):
    _send_toast("🔓 Device Unlocked", f"Access restored until {unlock_time_str}. Have a productive session!")
