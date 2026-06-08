"""
WorkLock Pro - Startup Service
Manages Windows auto-startup via Registry or Task Scheduler.
"""

import sys
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

APP_NAME = "WorkLockPro"
APP_EXE = Path(sys.executable).resolve()

REG_RUN_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"


# ── Registry method ───────────────────────────────────────────────────────────

def add_to_registry() -> bool:
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{APP_EXE}"')
        logger.info("Added to registry startup.")
        return True
    except Exception as e:
        logger.error("Registry startup failed: %s", e)
        return False


def remove_from_registry() -> bool:
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, APP_NAME)
        logger.info("Removed from registry startup.")
        return True
    except FileNotFoundError:
        return True  # Already not present
    except Exception as e:
        logger.error("Registry removal failed: %s", e)
        return False


def is_in_registry() -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except Exception:
        return False


# ── Task Scheduler method ─────────────────────────────────────────────────────

_TASK_XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>WorkLock Pro auto-start</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{exe}</Command>
    </Exec>
  </Actions>
</Task>
"""


def add_to_task_scheduler() -> bool:
    try:
        xml = _TASK_XML.format(exe=str(APP_EXE))
        xml_path = Path(sys.prefix) / "worklock_task.xml"
        xml_path.write_text(xml, encoding="utf-16")
        result = subprocess.run(
            ["schtasks", "/Create", "/TN", APP_NAME, "/XML", str(xml_path), "/F"],
            capture_output=True,
            text=True,
        )
        xml_path.unlink(missing_ok=True)
        if result.returncode == 0:
            logger.info("Task Scheduler entry created.")
            return True
        logger.error("schtasks error: %s", result.stderr)
        return False
    except Exception as e:
        logger.error("Task Scheduler failed: %s", e)
        return False


def remove_from_task_scheduler() -> bool:
    try:
        result = subprocess.run(
            ["schtasks", "/Delete", "/TN", APP_NAME, "/F"],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0
    except Exception as e:
        logger.error("Task Scheduler removal failed: %s", e)
        return False


def is_in_task_scheduler() -> bool:
    try:
        result = subprocess.run(
            ["schtasks", "/Query", "/TN", APP_NAME],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0
    except Exception:
        return False


# ── Unified API ───────────────────────────────────────────────────────────────

def enable_startup(method: str = "registry") -> bool:
    if method == "registry":
        return add_to_registry()
    elif method == "scheduler":
        return add_to_task_scheduler()
    return False


def disable_startup(method: str = "registry") -> bool:
    if method == "registry":
        return remove_from_registry()
    elif method == "scheduler":
        return remove_from_task_scheduler()
    return False


def is_startup_enabled(method: str = "registry") -> bool:
    if method == "registry":
        return is_in_registry()
    elif method == "scheduler":
        return is_in_task_scheduler()
    return False
