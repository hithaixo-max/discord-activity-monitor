"""
tray.py
System tray icon for Discord Activity Monitor.
Works on Windows, Linux, and macOS via pystray.

Right-click the tray icon to:
  - Pause / Resume status updates
  - Toggle auto-start with the OS
  - Quit the app
"""
from __future__ import annotations
import os
import sys
import threading
from typing import Optional

from PIL import Image, ImageDraw
import pystray

from platform_utils import IS_WINDOWS, IS_LINUX, IS_MACOS, PLATFORM_NAME

APP_NAME = "Discord Activity Monitor"
_MAIN_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")

# Windows registry key
_REG_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
# Linux autostart file
_LINUX_DESKTOP = os.path.expanduser("~/.config/autostart/discord-activity-monitor.desktop")
# macOS LaunchAgent plist
_MACOS_PLIST   = os.path.expanduser("~/Library/LaunchAgents/com.discord-activity-monitor.plist")


# ── Tray icon image ───────────────────────────────────────────────────────────

def _make_icon() -> Image.Image:
    """Discord-blurple circle as the tray icon."""
    img  = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([2, 2, 62, 62],   fill=(88, 101, 242))   # blurple
    draw.ellipse([22, 22, 42, 42], fill=(255, 255, 255))   # white centre dot
    return img


# ── Auto-start ────────────────────────────────────────────────────────────────

def _autostart_enabled() -> bool:
    if IS_WINDOWS:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_RUN) as k:
                winreg.QueryValueEx(k, APP_NAME)
                return True
        except OSError:
            return False
    if IS_LINUX:
        return os.path.exists(_LINUX_DESKTOP)
    if IS_MACOS:
        return os.path.exists(_MACOS_PLIST)
    return False


def _set_autostart(enable: bool) -> None:
    try:
        if IS_WINDOWS:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_RUN,
                                0, winreg.KEY_SET_VALUE) as k:
                if enable:
                    exe = sys.executable.replace("python.exe", "pythonw.exe")
                    winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ,
                                      f'"{exe}" "{_MAIN_PY}"')
                else:
                    try:
                        winreg.DeleteValue(k, APP_NAME)
                    except FileNotFoundError:
                        pass

        elif IS_LINUX:
            if enable:
                os.makedirs(os.path.dirname(_LINUX_DESKTOP), exist_ok=True)
                with open(_LINUX_DESKTOP, "w") as f:
                    f.write(
                        f"[Desktop Entry]\n"
                        f"Type=Application\n"
                        f"Name={APP_NAME}\n"
                        f"Exec={sys.executable} {_MAIN_PY}\n"
                        f"Hidden=false\n"
                        f"NoDisplay=false\n"
                        f"X-GNOME-Autostart-enabled=true\n"
                    )
            else:
                try:
                    os.remove(_LINUX_DESKTOP)
                except FileNotFoundError:
                    pass

        elif IS_MACOS:
            if enable:
                os.makedirs(os.path.dirname(_MACOS_PLIST), exist_ok=True)
                with open(_MACOS_PLIST, "w") as f:
                    f.write(
                        f'<?xml version="1.0" encoding="UTF-8"?>\n'
                        f'<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"'
                        f' "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                        f'<plist version="1.0"><dict>\n'
                        f'  <key>Label</key>'
                        f'<string>com.discord-activity-monitor</string>\n'
                        f'  <key>ProgramArguments</key><array>\n'
                        f'    <string>{sys.executable}</string>\n'
                        f'    <string>{_MAIN_PY}</string>\n'
                        f'  </array>\n'
                        f'  <key>RunAtLoad</key><true/>\n'
                        f'</dict></plist>\n'
                    )
            else:
                try:
                    os.remove(_MACOS_PLIST)
                except FileNotFoundError:
                    pass

    except Exception as exc:
        print(f"[tray] Auto-start toggle failed: {exc}")


# ── TrayIcon class ────────────────────────────────────────────────────────────

class TrayIcon:
    """Manages the system-tray presence of the app."""

    def __init__(self) -> None:
        self._paused = False
        self._icon: Optional[pystray.Icon] = None

    @property
    def paused(self) -> bool:
        return self._paused

    def toggle_pause(self) -> None:
        self._paused = not self._paused
        if self._icon:
            self._icon.update_menu()
        print(f"[tray] {'Paused' if self._paused else 'Resumed'}")

    def set_tooltip(self, text: str) -> None:
        if self._icon:
            try:
                self._icon.title = text
            except Exception:
                pass

    def start(self) -> None:
        """Start the tray icon in a background daemon thread."""

        def _on_pause(icon, item):
            self.toggle_pause()

        def _on_autostart(icon, item):
            _set_autostart(not _autostart_enabled())

        def _on_quit(icon, item):
            icon.stop()
            os._exit(0)

        menu = pystray.Menu(
            pystray.MenuItem(
                lambda _: "▶  Resume" if self._paused else "⏸  Pause",
                _on_pause,
            ),
            pystray.MenuItem(
                f"Auto-start with {PLATFORM_NAME}",
                _on_autostart,
                checked=lambda _: _autostart_enabled(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", _on_quit),
        )

        self._icon = pystray.Icon(APP_NAME, _make_icon(), APP_NAME, menu)
        threading.Thread(target=self._icon.run, daemon=True).start()
        print("[tray] Icon started — right-click the system tray to pause or quit.")
