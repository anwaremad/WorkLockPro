# WorkLock Pro — Installation & Build Guide

## Overview

WorkLock Pro is a Windows desktop application for schedule-based computer access control.
Built with Python 3.13, CustomTkinter, SQLite, APScheduler, and more.

---

## Requirements

- Windows 10 / 11 (64-bit)
- Python 3.11+ (3.13 recommended)
- pip

---

## Quick Start (Development)

```powershell
# 1. Clone / unzip the project
cd WorkLockPro

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run
python main.py
```

---

## Dependencies (requirements.txt)

| Package | Purpose |
|---|---|
| customtkinter | Modern Tkinter UI |
| Pillow | Image processing |
| matplotlib | Charts |
| APScheduler | Scheduled jobs |
| psutil | Process monitoring |
| pywin32 | Windows Registry / API |
| cryptography | Password hashing |
| plyer | Cross-platform notifications |
| winotify | Windows 10+ toast notifications |

---

## First Launch

1. The app starts with **no password set** — all settings are open.
2. Go to **Settings** → set your **App Password** (to protect schedule/settings).
3. Set a **Master Password** (for emergency unlocks only).
4. Configure your **Schedule** (e.g., 05:00 → 21:00).
5. Enable **Auto Startup** if desired.

---

## Features

### Lock Screen
- Full-screen, borderless, always-on-top
- Animated countdown to next unlock
- Emergency unlock (master password + monthly limit)

### Notifications
Warnings at: 60 min, 30 min, 15 min, 5 min, 1 min before lock.

### Security Monitoring
- Clock rollback detection
- Timezone change detection
- Suspicious time jump detection
- All events logged to SQLite

### Dashboard
- Usage statistics (today / week / month)
- Bar chart (daily usage)
- Donut chart (active vs locked time)

### Logs
- Full event log with filtering
- Severity badges (info / warning / critical)

---

## Build Executable (Nuitka)

```powershell
pip install nuitka ordered-set zstandard

python -m nuitka \
  --standalone \
  --windows-disable-console \
  --windows-icon-from-ico=assets/icons/icon.ico \
  --include-data-dir=assets=assets \
  --include-package=customtkinter \
  --include-package=matplotlib \
  --include-package=PIL \
  --include-package=apscheduler \
  --include-package=cryptography \
  --output-dir=dist \
  main.py
```

The output will be in `dist/main.dist/`.
Rename `main.exe` → `WorkLockPro.exe`.

---

## Build Executable (PyInstaller — easier)

```powershell
pip install pyinstaller

pyinstaller \
  --noconsole \
  --onedir \
  --name WorkLockPro \
  --add-data "assets;assets" \
  main.py
```

Output: `dist/WorkLockPro/WorkLockPro.exe`

---

## Project Structure

```
WorkLockPro/
├── main.py                      # Entry point
├── requirements.txt
├── README.md
├── assets/
│   └── icons/                   # App icons
├── database/
│   ├── __init__.py
│   └── db_manager.py            # SQLite schema + helpers
├── security/
│   ├── __init__.py
│   └── security_manager.py      # Passwords, time monitor
├── services/
│   ├── __init__.py
│   ├── schedule_service.py      # APScheduler lock engine
│   └── startup_service.py       # Windows startup
├── notifications/
│   ├── __init__.py
│   └── notifier.py              # Toast notifications
├── lockscreen/
│   ├── __init__.py
│   └── lock_screen.py           # Full-screen lock UI
├── ui/
│   ├── __init__.py
│   ├── main_window.py           # App shell + sidebar
│   ├── overview_view.py         # Dashboard
│   ├── schedule_view.py         # Schedule editor
│   ├── security_view.py         # Security panel
│   ├── settings_view.py         # App settings
│   └── logs_view.py             # Event log viewer
├── analytics/
│   ├── __init__.py
│   └── analytics_view.py        # Charts + stats
└── utils/
    └── __init__.py
```

---

## Database Schema

Located at `database/worklock.db` (SQLite).

| Table | Purpose |
|---|---|
| settings | Key-value app configuration |
| schedule | Lock/unlock time windows |
| events | Full event/activity log |
| emergency_unlocks | Emergency unlock history |
| usage_sessions | Active session tracking |
| security_alerts | Security-specific alerts |

---

## Security Notes

- Passwords are hashed with PBKDF2-HMAC-SHA256 (260,000 iterations + random salt)
- Emergency unlocks limited to 3/month by default (configurable)
- All bypass attempts are logged with critical severity
- Time manipulation is detected via monotonic clock comparison

---

## Troubleshooting

**Notification not appearing?**
- Ensure Windows Focus Assist is not active
- Check Windows notification settings for the app

**Lock screen not staying on top?**
- Some window managers may override `always-on-top`
- The app re-applies topmost every 500ms

**Startup not working?**
- Run as administrator for Task Scheduler method
- Registry method works without elevation

---

## License

WorkLock Pro — Personal productivity tool.
