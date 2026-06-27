"""
activity_detector.py
Polls the foreground window and classifies what the user is doing.
Works on Windows, Linux, and macOS via platform_utils.

Discord Rich Presence display slots:
  name    → bold header      (e.g. "Brave Browser")
  details → line 1           (e.g. "Watching: Lo-Fi Beats")
  state   → line 2           (e.g. "YouTube")
"""

from __future__ import annotations
import os
import re
from dataclasses import dataclass
from typing import Optional

import config
import platform_utils as pu


# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class Activity:
    kind: str
    app_name: str              # bold Discord header  (name field in RPC)
    details: str               # line 1
    state: str      = ""       # line 2
    image_text: str = ""       # tooltip shown on the large icon
    exe_path: str   = ""       # used to extract the app's real icon (Windows)
    large_image_url: str = ""  # pre-set URL for the large image (OS/site icons)
    small_image_url: str = ""  # URL for the small corner badge (site logos)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _app_name(process_name: str, fallback: str = "") -> str:
    return config.PROCESS_NAMES.get(
        process_name,
        fallback or process_name.replace(".exe", "").title(),
    )


def _is_desktop(process_name: str, title: str) -> bool:
    desktop_procs = {
        "progman", "shellexperiencehost.exe",
        "searchui.exe", "startmenuexperiencehost.exe",
    }
    if process_name in desktop_procs and title in ("", "Program Manager"):
        return True
    if process_name == "explorer.exe" and title in ("", "Program Manager"):
        return True
    return False


def _extract_folder(title: str) -> str:
    title = re.sub(r"\s*[-–]\s*File Explorer$", "", title, flags=re.IGNORECASE).strip()
    if not title:
        return "a folder"
    if os.sep in title or "/" in title:
        return os.path.basename(title.rstrip("\\/")) or title
    return title


def _strip_browser_suffix(title: str) -> str:
    for pat in [
        r"\s*[-–|]\s*Google Chrome$",
        r"\s*[-–|]\s*Mozilla Firefox$",
        r"\s*[-–|]\s*Microsoft[\s–\-]+Edge$",
        r"\s*[-–|]\s*Brave$",
        r"\s*[-–|]\s*Opera(?: GX)?$",
        r"\s*[-–|]\s*Vivaldi$",
        r"\s*[-–|]\s*Arc$",
        r"\s*[-–|]\s*Safari$",
    ]:
        title = re.sub(pat, "", title, flags=re.IGNORECASE).strip()
    return title or "the web"


def _is_steam_game(exe_path: str) -> bool:
    return "steamapps" in exe_path.lower()


def _game_name_from_path(title: str, exe_path: str) -> str:
    if title:
        return title
    parts = exe_path.replace("\\", "/").split("/")
    try:
        idx = next(i for i, p in enumerate(parts) if p.lower() == "common")
        return parts[idx + 1]
    except (StopIteration, IndexError):
        return os.path.splitext(os.path.basename(exe_path))[0]


# ── Browser site detection ────────────────────────────────────────────────────

def _parse_browser_activity(raw_title: str) -> tuple[str, str, str]:
    """
    Parse the browser window title to detect specific sites.
    Returns (details, state, small_image_url).
    """
    t = raw_title

    # YouTube
    m = re.search(r"^(.+?)\s*[-–]\s*YouTube", t)
    if m:
        video = _strip_browser_suffix(m.group(1).strip())
        return f"Watching: {video}", "YouTube", config.SITE_ICONS.get("YouTube", "")

    # Netflix
    m = re.search(r"^(.+?)\s*\|\s*Netflix", t)
    if m:
        show = _strip_browser_suffix(m.group(1).strip())
        return f"Watching: {show}", "Netflix", config.SITE_ICONS.get("Netflix", "")

    # Disney+
    m = re.search(r"^(.+?)\s*\|\s*Disney\+", t)
    if m:
        show = _strip_browser_suffix(m.group(1).strip())
        return f"Watching: {show}", "Disney+", config.SITE_ICONS.get("Disney+", "")

    # Twitch
    m = re.search(r"^(.+?)\s*[-–]\s*Twitch", t)
    if m:
        streamer = _strip_browser_suffix(m.group(1).strip())
        return f"Watching: {streamer}", "Twitch", config.SITE_ICONS.get("Twitch", "")

    # Spotify Web
    m = re.search(r"^(.+?)\s*[·•]\s*Spotify", t)
    if m:
        song = _strip_browser_suffix(m.group(1).strip())
        return f"Listening: {song}", "Spotify Web", config.SITE_ICONS.get("Spotify Web", "")

    # Amazon Prime Video
    m = re.search(r"^(.+?)\s*[-–]\s*(?:Amazon\s*)?Prime Video", t, re.IGNORECASE)
    if m:
        show = _strip_browser_suffix(m.group(1).strip())
        return f"Watching: {show}", "Amazon Prime", config.SITE_ICONS.get("Amazon Prime", "")

    # Hulu
    m = re.search(r"^(.+?)\s*[-–|]\s*Hulu", t, re.IGNORECASE)
    if m:
        show = _strip_browser_suffix(m.group(1).strip())
        return f"Watching: {show}", "Hulu", config.SITE_ICONS.get("Hulu", "")

    # GitHub
    m = re.search(r"^(.+?)\s*[·•]\s*GitHub", t) or re.search(r"^(.+?)\s*[-–]\s*GitHub", t)
    if m:
        label = _strip_browser_suffix(m.group(1).strip())
        return label, "GitHub", config.SITE_ICONS.get("GitHub", "")

    # Reddit
    if re.search(r"reddit\.com", t, re.IGNORECASE) or re.search(r"\br/\w+", t):
        sub = re.search(r"r/(\w+)", t)
        sub_name = f"r/{sub.group(1)}" if sub else "Reddit"
        return sub_name, "Browsing Reddit", config.SITE_ICONS.get("Reddit", "")

    # Twitter / X
    if (re.search(r"\bon\s+(?:Twitter|X)\b", t, re.IGNORECASE)
            or "/ X" in t or "| X" in t or "| Twitter" in t):
        clean = _strip_browser_suffix(t)
        return clean or "Twitter / X", "Twitter / X", config.SITE_ICONS.get("Twitter", "")

    # Stack Overflow
    if "Stack Overflow" in t:
        question = re.sub(r"\s*[-–]\s*Stack Overflow.*$", "", t, flags=re.IGNORECASE).strip()
        question = _strip_browser_suffix(question)
        return question or "Stack Overflow", "Stack Overflow", config.SITE_ICONS.get("Stack Overflow", "")

    # Default
    page = _strip_browser_suffix(t)
    return page, "Browsing the Web", ""


# ── Main detector ─────────────────────────────────────────────────────────────

class ActivityDetector:
    def __init__(self) -> None:
        self._last: Optional[Activity] = None

    def detect(self) -> Optional[Activity]:

        # ── Idle check ────────────────────────────────────────────────────────
        if config.IDLE_TIMEOUT > 0:
            idle = pu.get_idle_seconds()
            if idle > config.IDLE_TIMEOUT:
                mins = int(idle // 60)
                return Activity(
                    kind="idle",
                    app_name="Away",
                    details="Not at keyboard",
                    state=f"Away for {mins} min" if mins > 0 else "Just stepped away",
                    image_text="Away",
                    large_image_url=config.PLATFORM_ICONS.get(pu.SYSTEM, ""),
                )

        process_name, title, exe_path = pu.get_foreground_info()

        # ── Desktop ───────────────────────────────────────────────────────────
        if not process_name or _is_desktop(process_name, title):
            act = Activity(
                kind="desktop",
                app_name=pu.PLATFORM_NAME,
                details="On the Desktop",
                state="Idle",
                image_text=pu.PLATFORM_NAME,
                large_image_url=config.PLATFORM_ICONS.get(pu.SYSTEM, ""),
            )
            self._last = act
            return act

        # ── Terminals — never shown as status ─────────────────────────────────
        if process_name in config.TERMINALS:
            return self._last   # None on first run → main.py skips the update

        # ── File Explorer / Finder ────────────────────────────────────────────
        if process_name in ("explorer.exe", "finder"):
            folder = _extract_folder(title)
            act = Activity(
                kind="explorer",
                app_name="File Explorer" if pu.IS_WINDOWS else "Finder",
                details=f'"{folder}"',
                state="Browsing files",
                image_text=f"Looking at: {folder}",
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Browsers ──────────────────────────────────────────────────────────
        if process_name in config.BROWSERS:
            app = _app_name(process_name, "Browser")
            details, state, small_url = _parse_browser_activity(title)
            act = Activity(
                kind="browser",
                app_name=app,
                details=details,
                state=state,
                image_text=app,
                exe_path=exe_path,
                small_image_url=small_url,
            )
            self._last = act
            return act

        # ── Discord ───────────────────────────────────────────────────────────
        if process_name in config.DISCORD_PROCESSES:
            clean = re.sub(r"\s*-\s*Discord\s*$", "", title, flags=re.IGNORECASE).strip()
            clean = re.sub(r"\s*-\s*Discord\s+\w+\s*$", "", clean, flags=re.IGNORECASE).strip()
            if "|" in clean:
                channel, server = clean.split("|", 1)
                details = channel.strip()
                state   = server.strip()
            elif clean.startswith("@") or (clean and clean.lower() not in ("discord", "")):
                # Privacy: never reveal who the user is talking to
                details = "Texting on Discord"
                state   = "Direct Messages"
            else:
                details = "Home"
                state   = "Discord"
            act = Activity(
                kind="discord",
                app_name="Discord",
                details=details,
                state=state,
                image_text="Discord",
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Steam launcher ────────────────────────────────────────────────────
        if process_name in config.STEAM_PROCESSES:
            act = Activity(
                kind="steam",
                app_name="Steam",
                details=title or "Steam client",
                state="Game library",
                image_text="Steam",
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Code editors ──────────────────────────────────────────────────────
        if process_name in config.CODE_EDITORS:
            app   = _app_name(process_name, "Code Editor")
            clean = re.sub(r"\s*[-–]\s*" + re.escape(app) + r"$", "",
                           title, flags=re.IGNORECASE).strip()
            parts   = [p.strip() for p in clean.split(" — ")]
            file_   = parts[0] if parts else ""
            project = parts[1] if len(parts) > 1 else ""
            act = Activity(
                kind="vscode",
                app_name=app,
                details=file_ or "Editing code",
                state=project or "Writing code",
                image_text=app,
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Music players ─────────────────────────────────────────────────────
        if process_name in config.MUSIC_PLAYERS:
            app     = _app_name(process_name, "Music Player")
            raw     = title.strip()
            details = raw
            state   = "Listening to music"

            if process_name in ("spotify.exe", "spotify"):
                clean = re.sub(r"\s*-\s*Spotify\s*(?:Premium|Free)?\s*$", "",
                               raw, flags=re.IGNORECASE).strip()
                if clean and clean.lower() not in ("spotify", ""):
                    parts = clean.split(" - ", 1)
                    if len(parts) == 2:
                        details = parts[1].strip()   # song title
                        state   = f"by {parts[0].strip()}"  # artist
                    else:
                        details = clean
                else:
                    details = "Spotify"
                    state   = "Paused or idle"

            act = Activity(
                kind="music",
                app_name=app,
                details=details or "Playing music",
                state=state,
                image_text=app,
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Video players ─────────────────────────────────────────────────────
        if process_name in config.VIDEO_PLAYERS:
            app   = _app_name(process_name, "Video Player")
            media = re.sub(r"\s*[-–]\s*\w+$", "", title).strip() or "Unknown media"
            act = Activity(
                kind="video",
                app_name=app,
                details=media,
                state="Watching a video",
                image_text=app,
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Office / productivity ─────────────────────────────────────────────
        if process_name in config.OFFICE_APPS:
            app = config.OFFICE_APPS[process_name]
            doc = title.replace(f" - {app}", "").strip()
            act = Activity(
                kind="office",
                app_name=app,
                details=doc or "Working",
                state=f"Using {app}",
                image_text=app,
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Steam games ───────────────────────────────────────────────────────
        if _is_steam_game(exe_path):
            game = _game_name_from_path(title, exe_path)
            act = Activity(
                kind="game",
                app_name=game,
                details="In-game",
                state="Playing on Steam",
                image_text=f"Playing {game}",
                exe_path=exe_path,
            )
            self._last = act
            return act

        # ── Fallback ──────────────────────────────────────────────────────────
        app = _app_name(process_name, title or process_name.replace(".exe", "").title())
        act = Activity(
            kind="unknown",
            app_name=app,
            details=title or "Working",
            state="",
            image_text=app,
            exe_path=exe_path,
        )
        self._last = act
        return act
