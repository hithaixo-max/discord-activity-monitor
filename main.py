"""
main.py  —  Discord Activity Monitor
Shows what you're doing on your PC as a Discord Rich Presence status,
visible to all vanilla Discord users (no mods needed on their end).

Run with console:   python main.py
Run silently:       pythonw main.py   (Windows — no terminal window, tray icon only)

Stop: right-click the system tray icon → Quit
      or press Ctrl-C in the terminal
"""

import logging
import os
import signal
import sys
import time

import config
from activity_detector import ActivityDetector
from rpc_manager import RPCManager
from tray import TrayIcon

# ── Paths ─────────────────────────────────────────────────────────────────────
_DIR      = os.path.dirname(os.path.abspath(__file__))
_LOG_FILE = os.path.join(_DIR, "activity.log")
_TOS_FILE = os.path.join(_DIR, ".tos_accepted")

# ── File logging ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(_LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

# How often to check the foreground window (seconds).
# This is NOT the Discord update rate — we only push when something changes.
POLL_INTERVAL = 2

# Minimum seconds between Discord updates when content changes within the same app.
# Discord enforces a hard 15-second rate limit per connection — going lower causes
# silent drops. App switches bypass this via reconnect.
SAME_APP_COOLDOWN = 16


# ── Terms of Service acceptance ───────────────────────────────────────────────

_TOS_TEXT = """
╔══════════════════════════════════════════════════════════════════════════════╗
║              DISCORD ACTIVITY MONITOR — TERMS OF SERVICE                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                            ║
║  By using this software you agree to the following:                        ║
║                                                                            ║
║  1. USE AT YOUR OWN RISK                                                   ║
║     This software interacts with Discord via its local Rich Presence IPC   ║
║     API — the same mechanism used by games and apps officially supported   ║
║     by Discord. However, the author(s) make no guarantees regarding        ║
║     Discord's acceptance of its use. Your account is your responsibility.  ║
║                                                                            ║
║  2. NO LIABILITY FOR ACCOUNT ACTIONS                                       ║
║     The author(s) are NOT liable for any Discord account suspension,       ║
║     ban, termination, or any other action taken by Discord against your    ║
║     account as a result of using this software, whether modified or not.   ║
║                                                                            ║
║  3. OPEN SOURCE — MODIFICATIONS ALLOWED                                    ║
║     This software is open source. You are free to use, modify, and         ║
║     distribute it. Any modifications you make are entirely your own        ║
║     responsibility. Modified versions do not transfer liability to the     ║
║     original author(s).                                                    ║
║                                                                            ║
║  4. NO MALICIOUS USE                                                       ║
║     You agree not to use or modify this software for any malicious,        ║
║     harmful, or illegal purpose.                                           ║
║                                                                            ║
║  Full Terms of Service: see TERMS_OF_SERVICE.md in this folder.            ║
║                                                                            ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""


def _check_tos() -> None:
    """Prompt the user to accept the Terms of Service on first run."""
    if os.path.exists(_TOS_FILE):
        return  # already accepted

    print(_TOS_TEXT)
    print("  You must accept the Terms of Service before using this application.")
    print('  Type  "I AGREE"  (without quotes) and press Enter to continue,')
    print("  or close this window to exit.\n")

    try:
        answer = input("  Your answer: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n  Exiting — Terms not accepted.")
        sys.exit(0)

    if answer.upper() == "I AGREE":
        with open(_TOS_FILE, "w") as f:
            f.write("Terms of Service accepted.\n")
        print("\n  Terms accepted. Starting Discord Activity Monitor...\n")
    else:
        print("\n  Terms not accepted. Exiting.")
        sys.exit(0)


# ── Hotkey ────────────────────────────────────────────────────────────────────

def _register_hotkey(tray: TrayIcon) -> None:
    try:
        import keyboard
        keyboard.add_hotkey(config.PAUSE_HOTKEY, tray.toggle_pause, suppress=False)
        log.info(f"[main] Hotkey '{config.PAUSE_HOTKEY}' registered → pause/resume")
    except ImportError:
        log.warning("[main] 'keyboard' package not installed — hotkey disabled.")
    except Exception as exc:
        log.warning(f"[main] Could not register hotkey: {exc}")


# ── Main loop ─────────────────────────────────────────────────────────────────

def main() -> None:
    _check_tos()

    log.info("=" * 62)
    log.info("  Discord Activity Monitor")
    log.info("  Made by Vexontra <3")
    log.info("  github.com/Vexontra/discord-activity-monitor")
    log.info("=" * 62)

    tray = TrayIcon()
    tray.start()
    _register_hotkey(tray)

    detector = ActivityDetector()
    rpc      = RPCManager()

    def _shutdown(sig, frame):
        log.info("\n[main] Shutting down…")
        rpc.clear()
        rpc.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    log.info("[main] Connecting to Discord…")
    rpc.connect()

    last_sent = 0.0
    last_key  = ""   # full fingerprint: app|details|state
    last_app  = ""   # just the app name, to detect switches

    while True:
        # ── Reconnect if needed ───────────────────────────────────────────────
        if not rpc.connected:
            rpc.connect()
            if not rpc.connected:
                time.sleep(5)
                continue

        time.sleep(POLL_INTERVAL)

        # ── Paused? ───────────────────────────────────────────────────────────
        if tray.paused:
            tray.set_tooltip("Discord Activity Monitor — Paused")
            continue

        # ── Detect ────────────────────────────────────────────────────────────
        activity = detector.detect()
        if activity is None:
            continue   # terminal focused with no prior activity cached

        now     = time.time()
        key     = f"{activity.app_name}|{activity.details}|{activity.state}"
        elapsed = now - last_sent

        app_changed    = activity.app_name != last_app
        detail_changed = key != last_key

        # Send rules:
        #   App switched          → immediate (reconnect resets rate limit)
        #   Same app, new content → after SAME_APP_COOLDOWN seconds
        #   Nothing changed       → keepalive every UPDATE_INTERVAL seconds
        should_send = (
            app_changed
            or (detail_changed and elapsed >= SAME_APP_COOLDOWN)
            or elapsed >= config.UPDATE_INTERVAL
        )

        if not should_send:
            continue

        last_sent = now
        last_key  = key
        last_app  = activity.app_name

        log.info(
            f"[main] {activity.kind}: {activity.app_name!r} | "
            f"{activity.details!r} | {activity.state!r}"
        )
        tray.set_tooltip(
            f"Discord Activity Monitor\n{activity.app_name} — {activity.details}"
        )

        ok = rpc.update(activity)
        if not ok:
            log.warning("[main] Update failed — will retry next cycle.")


if __name__ == "__main__":
    main()
