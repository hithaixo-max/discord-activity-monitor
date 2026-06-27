"""
icon_extractor.py

All icon work (exe extraction and site logo download) runs in background daemon
threads so the main loop is NEVER blocked by network I/O or disk reads.

Pattern:
  - First call for an unseen exe/site → starts a background thread, returns None.
  - While upload is in progress       → returns None (presence sent without icon).
  - Once uploaded                     → returns the catbox URL on every future call.

Icons silently appear on the next Discord update once the upload finishes.
"""

from __future__ import annotations
import io
import os
import platform
import threading
import traceback
from typing import Optional

import requests
from PIL import Image

_IS_WINDOWS = platform.system() == "Windows"
if _IS_WINDOWS:
    import win32con
    import win32gui
    import win32ui

_lock = threading.Lock()

# ── Exe icon cache ────────────────────────────────────────────────────────────
_exe_cache:   dict[str, Optional[str]] = {}   # exe_path → catbox URL | None
_exe_pending: set[str]                 = set() # paths currently uploading

# ── Site logo cache ───────────────────────────────────────────────────────────
_site_cache:   dict[str, Optional[str]] = {}   # site_name → catbox URL | None
_site_pending: set[str]                 = set() # names currently uploading


# ── GDI exe icon extraction (Windows only) ────────────────────────────────────

def _extract_png(exe_path: str, size: int = 128) -> Optional[bytes]:
    """Extract the largest icon from a Windows .exe and return PNG bytes."""
    large_icons: list = []
    small_icons: list = []
    hdc_screen = None
    try:
        large_icons, small_icons = win32gui.ExtractIconEx(exe_path, 0, 10)
        if not large_icons:
            return None

        hicon      = large_icons[0]
        hdc_screen = win32gui.GetDC(0)
        hdc        = win32ui.CreateDCFromHandle(hdc_screen)
        hdc_mem    = hdc.CreateCompatibleDC()
        bmp        = win32ui.CreateBitmap()
        bmp.CreateCompatibleBitmap(hdc, size, size)
        hdc_mem.SelectObject(bmp)

        brush = win32ui.CreateBrush(win32con.BS_SOLID, 0x00FFFFFF, 0)
        hdc_mem.FillRect((0, 0, size, size), brush)

        win32gui.DrawIconEx(
            hdc_mem.GetHandleOutput(), 0, 0, hicon,
            size, size, 0, None, win32con.DI_NORMAL,
        )

        info = bmp.GetInfo()
        data = bmp.GetBitmapBits(True)
        img  = Image.frombuffer(
            "RGBA", (info["bmWidth"], info["bmHeight"]),
            data, "raw", "BGRA", 0, 1,
        )
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    except Exception:
        traceback.print_exc()
        return None

    finally:
        for h in large_icons:
            try: win32gui.DestroyIcon(h)
            except Exception: pass
        for h in small_icons:
            try: win32gui.DestroyIcon(h)
            except Exception: pass
        if hdc_screen is not None:
            try: win32gui.ReleaseDC(0, hdc_screen)
            except Exception: pass


# ── Background workers ────────────────────────────────────────────────────────

def _worker_exe(exe_path: str) -> None:
    """Background thread: extract exe icon and upload to catbox."""
    if not _IS_WINDOWS:
        # Icon extraction is Windows-only; gracefully skip on Linux/macOS
        with _lock:
            _exe_cache[exe_path] = None
            _exe_pending.discard(exe_path)
        return
    try:
        print(f"[icon] Extracting icon: {os.path.basename(exe_path)}")
        png = _extract_png(exe_path)
        if png is None:
            print(f"[icon] No icon found: {os.path.basename(exe_path)}")
            with _lock:
                _exe_cache[exe_path] = None
            return

        from catbox_uploader import upload_png
        name = os.path.splitext(os.path.basename(exe_path))[0] + ".png"
        url  = upload_png(png, filename=name)
        with _lock:
            _exe_cache[exe_path] = url
        print(f"[icon] {'OK' if url else 'FAIL'}: {os.path.basename(exe_path)} → {url or 'upload failed'}")

    except Exception:
        traceback.print_exc()
        with _lock:
            _exe_cache[exe_path] = None
    finally:
        with _lock:
            _exe_pending.discard(exe_path)


def _worker_site(site_name: str, source_url: str) -> None:
    """Background thread: download site logo, convert to PNG, upload to catbox."""
    try:
        print(f"[icon] Fetching site logo: {site_name}")
        resp = requests.get(
            source_url, timeout=15, allow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
        )
        if resp.status_code != 200 or not resp.content:
            print(f"[icon] Site logo fetch failed ({resp.status_code}): {site_name}")
            with _lock:
                _site_cache[site_name] = None
            return

        img = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        buf = io.BytesIO()
        img.save(buf, format="PNG")

        from catbox_uploader import upload_png
        safe = site_name.lower().replace(" ", "_").replace("/", "").replace("+", "plus") + ".png"
        url  = upload_png(buf.getvalue(), filename=safe)
        with _lock:
            _site_cache[site_name] = url
        print(f"[icon] {'OK' if url else 'FAIL'}: {site_name} → {url or 'upload failed'}")

    except Exception:
        traceback.print_exc()
        with _lock:
            _site_cache[site_name] = None
    finally:
        with _lock:
            _site_pending.discard(site_name)


# ── Public API ────────────────────────────────────────────────────────────────

def get_icon_url(exe_path: str) -> Optional[str]:
    """
    Return catbox URL for the exe's icon, or None while upload is pending.
    Starts a background upload on the first call; returns cached URL thereafter.
    """
    with _lock:
        if exe_path in _exe_cache:
            return _exe_cache[exe_path]
        if exe_path in _exe_pending:
            return None
        _exe_pending.add(exe_path)

    threading.Thread(target=_worker_exe, args=(exe_path,), daemon=True).start()
    return None


def get_site_icon_url(site_name: str, source_url: str) -> Optional[str]:
    """
    Return catbox URL for a site logo, or None while upload is pending.
    Same non-blocking pattern as get_icon_url.
    """
    with _lock:
        if site_name in _site_cache:
            return _site_cache[site_name]
        if site_name in _site_pending:
            return None
        _site_pending.add(site_name)

    threading.Thread(target=_worker_site, args=(site_name, source_url), daemon=True).start()
    return None
