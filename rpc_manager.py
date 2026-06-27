"""
rpc_manager.py
Manages the Discord RPC connection and converts Activity objects into
Rich Presence updates visible to all vanilla Discord users.

Key trick: instead of pypresence's update() — which locks the displayed
name to the registered Discord Application name — we call send_data()
directly to set the `name` field dynamically (e.g. "Google Chrome", "Steam").

Important: Discord caches the `name` from the VERY FIRST SET_ACTIVITY of each
connection. The only way to change it is to disconnect and reconnect.
_force_reconnect() handles this automatically on every app switch.
"""

from __future__ import annotations
import os
import time
import traceback
from typing import Optional
from uuid import uuid4

from pypresence import Presence, InvalidPipe, PipeClosed

import config
from activity_detector import Activity


class RPCManager:
    RECONNECT_DELAY = 15  # seconds between reconnect attempts on failure

    def __init__(self) -> None:
        self._rpc: Optional[Presence] = None
        self._connected: bool = False
        self._last_connect_attempt: float = 0.0
        self._activity_start: float = time.time()
        self._last_app: str = ""

    # ── Connection ────────────────────────────────────────────────────────────

    def connect(self) -> bool:
        now = time.time()
        if now - self._last_connect_attempt < self.RECONNECT_DELAY:
            return False
        self._last_connect_attempt = now

        if not config.DISCORD_CLIENT_ID or config.DISCORD_CLIENT_ID == "YOUR_DISCORD_CLIENT_ID":
            print("[rpc] DISCORD_CLIENT_ID not set in config.py — please add your Application ID.")
            return False

        try:
            self._rpc = Presence(config.DISCORD_CLIENT_ID)
            self._rpc.connect()
            self._connected = True
            print("[rpc] Connected to Discord!")
            return True
        except Exception as exc:
            print(f"[rpc] Could not connect: {exc}")
            self._rpc = None
            self._connected = False
            return False

    def disconnect(self) -> None:
        if self._rpc:
            try:
                self._rpc.close()
            except Exception:
                pass
        self._connected = False
        self._rpc = None

    @property
    def connected(self) -> bool:
        return self._connected

    def _force_reconnect(self) -> bool:
        """
        Disconnect and reconnect immediately.
        Bypasses the reconnect delay so app switches feel instant.
        Required because Discord caches `name` per connection.
        """
        self.disconnect()
        time.sleep(0.8)
        self._last_connect_attempt = 0.0  # reset throttle
        return self.connect()

    # ── Presence update ───────────────────────────────────────────────────────

    def update(self, activity: Activity) -> bool:
        """
        Push activity to Discord Rich Presence.
        Reconnects automatically whenever the app name changes.
        """
        if not self._connected or not self._rpc:
            return False

        # App changed → reconnect so Discord shows the new name
        if activity.app_name != self._last_app and self._last_app != "":
            print(f"[rpc] App changed → {activity.app_name!r} — reconnecting…")
            if not self._force_reconnect():
                return False

        if activity.app_name != self._last_app:
            self._activity_start = time.time()
            self._last_app = activity.app_name

        # ── Resolve large image (non-blocking) ────────────────────────────────
        # Priority: pre-set large_image_url (platform/site) → exe icon → nothing
        large_image: Optional[str] = None

        if activity.large_image_url:
            try:
                from icon_extractor import get_site_icon_url
                large_image = get_site_icon_url(
                    activity.image_text or activity.app_name,
                    activity.large_image_url,
                )
            except Exception:
                traceback.print_exc()

        if not large_image and activity.exe_path:
            try:
                from icon_extractor import get_icon_url
                large_image = get_icon_url(activity.exe_path)
            except Exception:
                traceback.print_exc()

        # ── Build raw SET_ACTIVITY payload ────────────────────────────────────
        # Discord enforces: name/details/state must be 2–128 chars.
        def _s(text: str) -> str:
            text = text.strip()
            if len(text) < 2:
                text = (text + "  ")[:2]
            return text[:128]

        act: dict = {
            "name":       _s(activity.app_name),
            "type":       0,   # 0 = "Playing"
            "details":    _s(activity.details),
            "timestamps": {"start": int(self._activity_start)},
        }

        if activity.state:
            act["state"] = _s(activity.state)

        assets: dict = {}
        if large_image:
            assets["large_image"] = large_image
        if activity.image_text:
            assets["large_text"] = activity.image_text[:128]

        # Small corner badge — re-host from Clearbit to catbox before sending
        if activity.small_image_url:
            try:
                from icon_extractor import get_site_icon_url
                site_name  = activity.state or activity.app_name
                cached_url = get_site_icon_url(site_name, activity.small_image_url)
                if cached_url:
                    assets["small_image"] = cached_url
                    assets["small_text"]  = site_name[:128]
            except Exception:
                traceback.print_exc()

        if assets:
            act["assets"] = assets

        payload = {
            "cmd":   "SET_ACTIVITY",
            "args":  {"pid": os.getpid(), "activity": act},
            "nonce": str(uuid4()),
        }

        try:
            self._rpc.send_data(1, payload)
            print(f"[rpc] ✓ {activity.app_name!r} | {activity.details!r} | {activity.state!r}")
            return True
        except (InvalidPipe, PipeClosed):
            print("[rpc] Lost connection to Discord — will reconnect.")
            self._connected = False
            self._rpc = None
            return False
        except Exception:
            traceback.print_exc()
            return False

    def clear(self) -> None:
        """Clear the Rich Presence status."""
        if self._connected and self._rpc:
            try:
                self._rpc.clear()
            except Exception:
                pass
