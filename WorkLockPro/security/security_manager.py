"""
WorkLock Pro - Security Manager
Password hashing, time-change detection, tamper monitoring.
"""

import hashlib
import hmac
import os
import time
import logging
import threading
from datetime import datetime

from database.db_manager import get_setting, set_setting, log_event

logger = logging.getLogger(__name__)

_SALT_SIZE = 32
_ITERATIONS = 260_000


# ── Password utilities ────────────────────────────────────────────────────────

def _hash_password(password: str) -> str:
    salt = os.urandom(_SALT_SIZE)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return salt.hex() + ":" + key.hex()


def _verify_password(password: str, stored: str) -> bool:
    if not stored or ":" not in stored:
        return False
    try:
        salt_hex, key_hex = stored.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(key_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def set_app_password(password: str):
    hashed = _hash_password(password)
    set_setting("app_password_hash", hashed)
    log_event("password_changed", "App password updated")


def verify_app_password(password: str) -> bool:
    stored = get_setting("app_password_hash")
    if not stored:
        # No password set → first-run, accept any
        return True
    return _verify_password(password, stored)


def has_app_password() -> bool:
    return bool(get_setting("app_password_hash"))


def set_master_password(password: str):
    hashed = _hash_password(password)
    set_setting("master_password_hash", hashed)
    log_event("master_password_changed", "Master password updated", "warning")


def verify_master_password(password: str) -> bool:
    stored = get_setting("master_password_hash")
    if not stored:
        return True
    return _verify_password(password, stored)


def has_master_password() -> bool:
    return bool(get_setting("master_password_hash"))


# ── Time-change detection ─────────────────────────────────────────────────────

class TimeMonitor:
    """
    Runs in a background thread and detects:
    - Clock rollback (system time going backward)
    - Timezone change
    - Suspicious jumps
    """

    def __init__(self, callback=None, interval: float = 30.0):
        self._callback = callback  # called with (alert_type, details)
        self._interval = interval
        self._last_wall = time.time()
        self._last_monotonic = time.monotonic()
        self._last_tz = self._get_tz_offset()
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    @staticmethod
    def _get_tz_offset() -> int:
        try:
            import time as _t
            return -_t.timezone  # seconds east of UTC
        except Exception:
            return 0

    def start(self):
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="TimeMonitor")
        self._thread.start()
        logger.info("TimeMonitor started.")

    def stop(self):
        self._stop_event.set()

    def _run(self):
        while not self._stop_event.wait(self._interval):
            self._check()

    def _check(self):
        now_wall = time.time()
        now_mono = time.monotonic()
        tz_offset = self._get_tz_offset()

        elapsed_mono = now_mono - self._last_monotonic
        elapsed_wall = now_wall - self._last_wall

        # Detect rollback: wall clock moved backward
        if elapsed_wall < -2:
            details = f"Clock rolled back by {abs(elapsed_wall):.1f}s"
            logger.warning("SECURITY: %s", details)
            log_event("clock_rollback", details, "critical")
            if self._callback:
                self._callback("clock_rollback", details)

        # Detect suspicious forward jump (> interval * 2 + 60s tolerance)
        threshold = self._interval * 2 + 60
        if elapsed_wall > threshold and elapsed_mono < self._interval * 2:
            details = f"Clock jumped forward by {elapsed_wall:.1f}s (monotonic: {elapsed_mono:.1f}s)"
            logger.warning("SECURITY: %s", details)
            log_event("clock_jump", details, "warning")
            if self._callback:
                self._callback("clock_jump", details)

        # Detect timezone change
        if tz_offset != self._last_tz:
            details = f"Timezone changed from offset {self._last_tz}s to {tz_offset}s"
            logger.warning("SECURITY: %s", details)
            log_event("timezone_change", details, "warning")
            if self._callback:
                self._callback("timezone_change", details)
            self._last_tz = tz_offset

        self._last_wall = now_wall
        self._last_monotonic = now_mono


# ── Emergency unlock control ──────────────────────────────────────────────────

MONTHLY_LIMIT = 3


def get_emergency_unlocks_remaining() -> int:
    from database.db_manager import get_emergency_unlocks_this_month
    limit = int(get_setting("emergency_unlock_limit", str(MONTHLY_LIMIT)))
    used = get_emergency_unlocks_this_month()
    return max(0, limit - used)


def perform_emergency_unlock(password: str, reason: str = "") -> tuple[bool, str]:
    from database.db_manager import record_emergency_unlock
    if not verify_master_password(password):
        log_event("emergency_unlock_failed", "Wrong master password", "warning")
        return False, "Invalid master password."

    remaining = get_emergency_unlocks_remaining()
    if remaining <= 0:
        log_event("emergency_unlock_denied", "Monthly limit reached", "warning")
        return False, f"Monthly emergency unlock limit reached ({MONTHLY_LIMIT}/month)."

    record_emergency_unlock(reason)
    return True, f"Emergency unlock granted. {remaining - 1} remaining this month."
