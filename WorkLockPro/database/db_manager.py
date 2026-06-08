"""
WorkLock Pro - Database Manager
Handles all SQLite operations and schema management.
"""

import sqlite3
import os
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "database" / "worklock.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def initialize_database():
    """Create all tables if they don't exist."""
    conn = get_connection()
    try:
        cur = conn.cursor()

        # Settings table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        # Schedule table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS schedule (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time  TEXT NOT NULL,
                end_time    TEXT NOT NULL,
                enabled     INTEGER NOT NULL DEFAULT 1,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Events / Activity log
        cur.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type  TEXT NOT NULL,
                description TEXT,
                severity    TEXT NOT NULL DEFAULT 'info',
                timestamp   TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Emergency unlocks
        cur.execute("""
            CREATE TABLE IF NOT EXISTS emergency_unlocks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                reason      TEXT,
                duration_minutes INTEGER NOT NULL DEFAULT 30,
                unlocked_at TEXT NOT NULL DEFAULT (datetime('now')),
                re_locked_at TEXT
            )
        """)

        # Usage sessions
        cur.execute("""
            CREATE TABLE IF NOT EXISTS usage_sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                date        TEXT NOT NULL,
                start_time  TEXT NOT NULL,
                end_time    TEXT,
                duration_minutes REAL DEFAULT 0
            )
        """)

        # Security alerts
        cur.execute("""
            CREATE TABLE IF NOT EXISTS security_alerts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type  TEXT NOT NULL,
                details     TEXT,
                timestamp   TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Insert default settings if not present
        defaults = {
            "app_password_hash": "",
            "master_password_hash": "",
            "theme": "dark",
            "follow_system_theme": "0",
            "startup_method": "registry",
            "auto_startup": "0",
            "emergency_unlocks_used_this_month": "0",
            "emergency_unlock_limit": "3",
            "emergency_unlock_reset_month": str(datetime.now().month),
            "lock_active": "0",
            "current_session_start": "",
            "notifications_enabled": "1",
            "notify_60min": "1",
            "notify_30min": "1",
            "notify_15min": "1",
            "notify_5min": "1",
            "notify_1min": "1",
        }
        for key, value in defaults.items():
            cur.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )

        # Insert default schedule if none exists
        cur.execute("SELECT COUNT(*) as c FROM schedule")
        row = cur.fetchone()
        if row["c"] == 0:
            cur.execute(
                "INSERT INTO schedule (start_time, end_time, enabled) VALUES (?, ?, ?)",
                ("05:00", "21:00", 1),
            )

        conn.commit()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.exception("Failed to initialize database: %s", e)
        conn.rollback()
    finally:
        conn.close()


# ── Settings helpers ──────────────────────────────────────────────────────────

def get_setting(key: str, default: str = "") -> str:
    conn = get_connection()
    try:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default
    finally:
        conn.close()


def set_setting(key: str, value: str):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value)
        )
        conn.commit()
    finally:
        conn.close()


# ── Schedule helpers ──────────────────────────────────────────────────────────

def get_active_schedule() -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM schedule WHERE enabled=1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_schedule(start_time: str, end_time: str):
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM schedule LIMIT 1").fetchone()
        if existing:
            conn.execute(
                "UPDATE schedule SET start_time=?, end_time=?, updated_at=datetime('now') WHERE id=?",
                (start_time, end_time, existing["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO schedule (start_time, end_time) VALUES (?, ?)",
                (start_time, end_time),
            )
        conn.commit()
        log_event("schedule_change", f"Schedule updated: {start_time} → {end_time}")
    finally:
        conn.close()


# ── Event log helpers ─────────────────────────────────────────────────────────

def log_event(event_type: str, description: str = "", severity: str = "info"):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO events (event_type, description, severity) VALUES (?, ?, ?)",
            (event_type, description, severity),
        )
        conn.commit()
    except Exception as e:
        logger.error("Failed to log event: %s", e)
    finally:
        conn.close()


def get_events(limit: int = 100, event_type: str | None = None) -> list[dict]:
    conn = get_connection()
    try:
        if event_type:
            rows = conn.execute(
                "SELECT * FROM events WHERE event_type=? ORDER BY timestamp DESC LIMIT ?",
                (event_type, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ── Emergency unlock helpers ──────────────────────────────────────────────────

def get_emergency_unlocks_this_month() -> int:
    conn = get_connection()
    try:
        month_start = datetime.now().replace(day=1).strftime("%Y-%m-%d")
        row = conn.execute(
            "SELECT COUNT(*) as c FROM emergency_unlocks WHERE unlocked_at >= ?",
            (month_start,),
        ).fetchone()
        return row["c"] if row else 0
    finally:
        conn.close()


def record_emergency_unlock(reason: str = "", duration_minutes: int = 30):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO emergency_unlocks (reason, duration_minutes) VALUES (?, ?)",
            (reason, duration_minutes),
        )
        conn.commit()
        log_event("emergency_unlock", f"Emergency unlock: {reason}", "warning")
    finally:
        conn.close()


# ── Usage session helpers ─────────────────────────────────────────────────────

def start_session():
    now = datetime.now()
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO usage_sessions (date, start_time) VALUES (?, ?)",
            (now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")),
        )
        conn.commit()
        return conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
    finally:
        conn.close()


def end_session(session_id: int):
    now = datetime.now()
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT start_time, date FROM usage_sessions WHERE id=?", (session_id,)
        ).fetchone()
        if row:
            start = datetime.strptime(f"{row['date']} {row['start_time']}", "%Y-%m-%d %H:%M:%S")
            duration = (now - start).total_seconds() / 60
            conn.execute(
                "UPDATE usage_sessions SET end_time=?, duration_minutes=? WHERE id=?",
                (now.strftime("%H:%M:%S"), round(duration, 2), session_id),
            )
            conn.commit()
    finally:
        conn.close()


def get_usage_stats() -> dict:
    conn = get_connection()
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        # Today
        row = conn.execute(
            "SELECT COALESCE(SUM(duration_minutes),0) as total FROM usage_sessions WHERE date=?",
            (today,),
        ).fetchone()
        today_minutes = row["total"] if row else 0

        # This week
        row = conn.execute(
            "SELECT COALESCE(SUM(duration_minutes),0) as total FROM usage_sessions "
            "WHERE date >= date('now', '-7 days')"
        ).fetchone()
        week_minutes = row["total"] if row else 0

        # This month
        row = conn.execute(
            "SELECT COALESCE(SUM(duration_minutes),0) as total FROM usage_sessions "
            "WHERE date >= date('now', 'start of month')"
        ).fetchone()
        month_minutes = row["total"] if row else 0

        # Lock count this month
        row = conn.execute(
            "SELECT COUNT(*) as c FROM events WHERE event_type='lock_activated' "
            "AND timestamp >= date('now', 'start of month')"
        ).fetchone()
        lock_count = row["c"] if row else 0

        # Bypass attempts
        row = conn.execute(
            "SELECT COUNT(*) as c FROM events WHERE event_type='bypass_attempt'"
        ).fetchone()
        bypass_count = row["c"] if row else 0

        # Daily usage for chart (last 7 days)
        rows = conn.execute(
            "SELECT date, COALESCE(SUM(duration_minutes),0) as total FROM usage_sessions "
            "WHERE date >= date('now', '-6 days') GROUP BY date ORDER BY date"
        ).fetchall()
        daily = {r["date"]: r["total"] for r in rows}

        return {
            "today_minutes": today_minutes,
            "week_minutes": week_minutes,
            "month_minutes": month_minutes,
            "lock_count": lock_count,
            "bypass_count": bypass_count,
            "daily_usage": daily,
        }
    finally:
        conn.close()
