"""Theme palette, scaling helpers, and Windows DWM titlebar theming."""
from __future__ import annotations

import ctypes
import sys

from ..config import SPECIAL_LIGHT_THEMES, THEMES, hex_to_colorref
from ..i18n import CUR

def theme_color(key: str, fallback: str | None = None) -> str:
    t = THEMES.get(CUR.get("theme", "dark"), THEMES["dark"])
    return t.get(key, fallback if fallback is not None else t["bg"])


def media_bg_color() -> str:
    return theme_color("media_bg", THEMES["dark"]["media_bg"])


def set_theme_globals(name: str) -> str:
    if name not in THEMES:
        name = "dark"
    CUR["theme"] = name
    return name


def set_scale_global(pct) -> int:
    try:
        v = int(pct)
    except (TypeError, ValueError):
        v = 100
    v = max(75, min(175, v))
    CUR["scale"] = v / 100.0
    return v


def apply_titlebar_theme_hwnd(hwnd: int | None, theme_name: str | None = None, special_mode: str = "dark") -> None:
    """Apply Windows 10/11 DWM dark mode and titlebar caption colors to a native HWND."""
    if not sys.platform.startswith("win") or not hwnd:
        return
    try:
        from ctypes import wintypes

        tname = theme_name or CUR.get("theme", "dark")
        if special_mode == "light" and tname in SPECIAL_LIGHT_THEMES:
            t = SPECIAL_LIGHT_THEMES[tname]
        else:
            t = THEMES.get(tname, THEMES["dark"])
        dark_val = ctypes.c_int(1 if t.get("is_dark", True) else 0)
        h = wintypes.HWND(int(hwnd))
        dwm = ctypes.windll.dwmapi
        dwm.DwmSetWindowAttribute.argtypes = [
            wintypes.HWND,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
        ]
        dwm.DwmSetWindowAttribute.restype = ctypes.c_long
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
            try:
                dwm.DwmSetWindowAttribute(h, attr, ctypes.byref(dark_val), ctypes.sizeof(dark_val))
            except Exception:
                pass
        try:
            cap_col = ctypes.c_uint32(hex_to_colorref(t["panel"]))
            txt_col = ctypes.c_uint32(hex_to_colorref(t["fg"]))
            dwm.DwmSetWindowAttribute(h, 35, ctypes.byref(cap_col), ctypes.sizeof(cap_col))
            dwm.DwmSetWindowAttribute(h, 36, ctypes.byref(txt_col), ctypes.sizeof(txt_col))
        except Exception:
            pass
        try:
            u32 = ctypes.windll.user32
            u32.SetWindowPos.argtypes = [
                wintypes.HWND,
                wintypes.HWND,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                wintypes.UINT,
            ]
            u32.SetWindowPos.restype = wintypes.BOOL
            u32.SetWindowPos(h, wintypes.HWND(0), 0, 0, 0, 0, 0x0027)
        except Exception:
            pass
    except Exception:
        pass
