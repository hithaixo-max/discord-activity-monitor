"""
platform_utils.py
Cross-platform abstractions for:
  - Foreground window detection  →  get_foreground_info()
  - System idle time             →  get_idle_seconds()

Backends:
  Windows  – win32 APIs   (pywin32)
  Linux    – xdotool      (sudo apt install xdotool xprintidle)
  macOS    – osascript    (built-in)
"""
from __future__ import annotations
import platform
import re
import subprocess
import traceback

import psutil

SYSTEM    = platform.system()          # 'Windows' | 'Linux' | 'Darwin'
IS_WINDOWS = SYSTEM == "Windows"
IS_LINUX   = SYSTEM == "Linux"
IS_MACOS   = SYSTEM == "Darwin"

PLATFORM_NAME = {
    "Windows": "Windows",
    "Linux":   "Linux",
    "Darwin":  "macOS",
}.get(SYSTEM, SYSTEM)


# ── Foreground window ─────────────────────────────────────────────────────────

def _win_foreground() -> tuple[str, str, str]:
    import win32gui
    import win32process
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return "", "", ""
    title  = win32gui.GetWindowText(hwnd) or ""
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    proc   = psutil.Process(pid)
    return proc.name().lower(), title, proc.exe()


def _linux_foreground() -> tuple[str, str, str]:
    win_id = subprocess.check_output(
        ["xdotool", "getactivewindow"], stderr=subprocess.DEVNULL
    ).strip().decode()
    title = subprocess.check_output(
        ["xdotool", "getwindowname", win_id], stderr=subprocess.DEVNULL
    ).strip().decode()
    pid = int(subprocess.check_output(
        ["xdotool", "getwindowpid", win_id], stderr=subprocess.DEVNULL
    ).strip())
    proc = psutil.Process(pid)
    return proc.name().lower(), title, proc.exe()


def _macos_foreground() -> tuple[str, str, str]:
    script = """
tell application "System Events"
    set frontApp to first application process whose frontmost is true
    set appPID to (unix id of frontApp) as string
    try
        set windowTitle to name of first window of frontApp
    on error
        set windowTitle to name of frontApp
    end try
    return windowTitle & "|" & appPID
end tell
"""
    out   = subprocess.check_output(
        ["osascript", "-e", script], stderr=subprocess.DEVNULL
    ).decode().strip()
    parts = out.rsplit("|", 1)
    title = parts[0].strip()
    pid   = int(parts[1].strip())
    proc  = psutil.Process(pid)
    return proc.name().lower(), title, proc.exe()


def get_foreground_info() -> tuple[str, str, str]:
    """Return (process_name_lower, window_title, exe_path) for the active window."""
    try:
        if IS_WINDOWS: return _win_foreground()
        if IS_LINUX:   return _linux_foreground()
        if IS_MACOS:   return _macos_foreground()
    except Exception:
        pass
    return "", "", ""


# ── Idle time ─────────────────────────────────────────────────────────────────

def _win_idle() -> float:
    import ctypes
    import ctypes.wintypes

    class _LII(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

    lii = _LII()
    lii.cbSize = ctypes.sizeof(lii)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
    ms = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
    return max(0.0, ms / 1000.0)


def _linux_idle() -> float:
    ms = int(subprocess.check_output(
        ["xprintidle"], stderr=subprocess.DEVNULL
    ).strip())
    return ms / 1000.0


def _macos_idle() -> float:
    out = subprocess.check_output(
        ["ioreg", "-c", "IOHIDSystem"], stderr=subprocess.DEVNULL
    ).decode()
    m = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', out)
    if m:
        return int(m.group(1)) / 1_000_000_000.0   # nanoseconds → seconds
    return 0.0


def get_idle_seconds() -> float:
    """Return seconds since the last keyboard or mouse input."""
    try:
        if IS_WINDOWS: return _win_idle()
        if IS_LINUX:   return _linux_idle()
        if IS_MACOS:   return _macos_idle()
    except Exception:
        pass
    return 0.0
