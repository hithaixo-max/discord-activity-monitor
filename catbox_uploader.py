"""
catbox_uploader.py
Uploads image files to catbox.moe anonymously — no account or API key needed.

Why catbox instead of linking Clearbit URLs directly:
Discord's CDN cannot reliably load Clearbit logo URLs as Rich Presence assets
(they appear as a "?" placeholder). Uploading to catbox gives a stable URL
that Discord's CDN always loads correctly.
"""

from __future__ import annotations
import traceback
from typing import Optional

import requests


def upload_png(png_bytes: bytes, filename: str = "icon.png") -> Optional[str]:
    """
    Upload PNG bytes to catbox.moe anonymously.
    Returns the direct URL (https://files.catbox.moe/xxxxx.png) or None on failure.
    """
    return _upload(png_bytes, filename=filename, mime="image/png")


def _upload(data: bytes, filename: str, mime: str) -> Optional[str]:
    try:
        resp = requests.post(
            "https://catbox.moe/user/api.php",
            data={"reqtype": "fileupload", "userhash": ""},
            files={"fileToUpload": (filename, data, mime)},
            timeout=20,
        )
        resp.raise_for_status()
        url = resp.text.strip()
        if url.startswith("https://"):
            return url
        print(f"[catbox] Unexpected response: {url!r}")
        return None
    except Exception:
        traceback.print_exc()
        return None
