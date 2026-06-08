"""
WorkLock Pro - Schedule Service
Drives the lock/unlock lifecycle using APScheduler.
"""

import logging
import threading
from datetime import datetime, time as dtime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from tzlocal import get_localzone

from database.db_manager import (
    get_active_schedule,
    get_setting,
    set_setting,
    log_event,
)
from notifications.notifier import notify_lock_warning, notify_locked, notify_unlocked

logger = logging.getLogger(__name__)

_NOTIFICATION_OFFSETS = [60, 30, 15, 5, 1]  # minutes before lock


class ScheduleService:
    def __init__(self, lock_callback=None, unlock_callback=None):
        self.lock_callback = lock_callback
        self.unlock_callback = unlock_callback
        self._scheduler = BackgroundScheduler(timezone=get_localzone())
        self._lock = threading.Lock()
        self._emergency_override = False
        self._emergency_end: datetime | None = None

    # ── Public API ────────────────────────────────────────────────────────────

    def start(self):
        self._scheduler.start()
        self._reload_jobs()
        # Tick every minute to evaluate state
        self._scheduler.add_job(
            self._tick,
            IntervalTrigger(seconds=30),
            id="tick",
            replace_existing=True,
        )
        logger.info("ScheduleService started.")

    def stop(self):
        self._scheduler.shutdown(wait=False)

    def reload(self):
        self._reload_jobs()

    def set_emergency_override(self, duration_minutes: int = 30):
        self._emergency_override = True
        self._emergency_end = datetime.now() + timedelta(minutes=duration_minutes)
        logger.info("Emergency override active for %d minutes.", duration_minutes)

    def is_locked_now(self) -> bool:
        
        # Emergency override active
        if self._emergency_override and self._emergency_end:
            if datetime.now() < self._emergency_end:
                return False
            else:
                self._emergency_override = False
                self._emergency_end = None

        schedule = get_active_schedule()
        if not schedule or not schedule["enabled"]:
            return False

        now = datetime.now().time().replace(second=0, microsecond=0)
        start = _parse_time(schedule["start_time"])
        end = _parse_time(schedule["end_time"])

        if start <= end:
            # Same-day window e.g. 05:00 → 21:00
            allowed = start <= now <= end
        else:
            # Overnight window e.g. 22:00 → 06:00
            allowed = now >= start or now <= end

        return not allowed

    def get_next_unlock_time(self) -> datetime | None:
        schedule = get_active_schedule()
        if not schedule:
            return None
        start = _parse_time(schedule["start_time"])
        now = datetime.now()
        candidate = now.replace(
            hour=start.hour, minute=start.minute, second=0, microsecond=0
        )
        if candidate <= now:
            candidate += timedelta(days=1)
        return candidate

    def get_next_lock_time(self) -> datetime | None:
        schedule = get_active_schedule()
        if not schedule:
            return None
        end = _parse_time(schedule["end_time"])
        now = datetime.now()
        candidate = now.replace(
            hour=end.hour, minute=end.minute, second=0, microsecond=0
        )
        if candidate <= now:
            candidate += timedelta(days=1)
        return candidate

    # ── Internal ──────────────────────────────────────────────────────────────

    def _reload_jobs(self):
        schedule = get_active_schedule()
        if not schedule or not schedule["enabled"]:
            return

        start_h, start_m = map(int, schedule["start_time"].split(":"))
        end_h, end_m = map(int, schedule["end_time"].split(":"))

        # Unlock job
        self._scheduler.add_job(
            self._do_unlock,
            CronTrigger(hour=start_h, minute=start_m),
            id="unlock",
            replace_existing=True,
        )

        # Lock job
        self._scheduler.add_job(
            self._do_lock,
            CronTrigger(hour=end_h, minute=end_m),
            id="lock",
            replace_existing=True,
        )

        # Notification warning jobs
        notify_enabled = get_setting("notifications_enabled", "1") == "1"
        if notify_enabled:
            for offset in _NOTIFICATION_OFFSETS:
                key = f"notify_{offset}min"
                if get_setting(key, "1") != "1":
                    continue
                notif_time = datetime.now().replace(
                    hour=end_h, minute=end_m, second=0, microsecond=0
                ) - timedelta(minutes=offset)
                self._scheduler.add_job(
                    notify_lock_warning,
                    CronTrigger(
                        hour=(end_h * 60 + end_m - offset) // 60 % 24,
                        minute=(end_m - offset) % 60,
                    ),
                    id=f"notify_{offset}",
                    replace_existing=True,
                    kwargs={
                        "minutes_remaining": offset,
                        "lock_time_str": schedule["end_time"],
                    },
                )

    def _tick(self):
        """Called every 30 seconds to reconcile lock state."""
        should_lock = self.is_locked_now()
        current = get_setting("lock_active", "0") == "1"

        if should_lock and not current:
            self._do_lock()
        elif not should_lock and current:
            self._do_unlock()

    def _do_lock(self):
        set_setting("lock_active", "1")
        log_event("lock_activated", "WorkLock activated by schedule")
        notify_locked()
        if self.lock_callback:
            self.lock_callback()
        logger.info("LOCKED.")

    def _do_unlock(self):
        set_setting("lock_active", "0")
        schedule = get_active_schedule()
        end_time = schedule["end_time"] if schedule else "21:00"
        log_event("lock_deactivated", "WorkLock deactivated - allowed period started")
        notify_unlocked(end_time)
        if self.unlock_callback:
            self.unlock_callback()
        logger.info("UNLOCKED.")


def _parse_time(t: str) -> dtime:
    h, m = map(int, t.split(":"))
    return dtime(h, m)
