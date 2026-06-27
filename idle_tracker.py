"""
idle_tracker.py
Thin compatibility shim — delegates to platform_utils.get_idle_seconds().
Import platform_utils directly in new code.
"""
from platform_utils import get_idle_seconds   # noqa: F401

__all__ = ["get_idle_seconds"]
