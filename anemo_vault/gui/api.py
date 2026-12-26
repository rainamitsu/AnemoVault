"""Python backend bridge exposed to the pywebview HTML/CSS/JS frontend via js_api."""
from __future__ import annotations

import ctypes
import os
import queue
import re
import secrets
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

from ..config import (
    APP_VER, ARCHIVE_EXT, DONATION_URL, GITHUB_RELEASES_URL, HAS_7Z, HAS_PDF, HAS_PIL,
    HAS_PYZIPPER, HAS_RARFILE, HAS_WEBVIEW, IMAGE_EXT, AUDIO_EXT, VIDEO_EXT,
    PDF_EXT, TEXT_EXT, MAX_TEXT, SPECIAL_LIGHT_THEMES, THEMES, VAULT_EXT, WEBVIEW2_DOWNLOAD_URL, get_memory_status,
    is_bundled_tool, locate_7z, locate_unrar, read_license_texts,
)
from ..crypto import HAS_CRYPTO, CRYPTO_BACKEND, gen_password, pw_strength, sha256_file
from ..exceptions import Cancelled, PasswordRequired, VaultError, WrongPassword
from ..i18n import CUR, LANGS, S, T, _ORDER, norm_path_str
from ..os_integration import (
    is_context_menu_registered, register_context_menu, unregister_context_menu,
)
from ..p2p import LanDiscovery, P2PSenderSession, p2p_receive_files, stun_public_endpoint
from ..recovery import RecoveryEngine, restore_process_priority, set_process_priority
from ..vault_io import (
    Entry, Progress, Vault, VaultSession, VaultStream,
    auto_filter_vault_folder, embed_vault_into_file, extract_vault_from_carrier,
    fmt_date, fmt_size, kind_of, open_any_vault, open_with_system,
    repair_vault, safe_name, scan_auto_filter_files,
    secure_delete, secure_delete_tree, strip_vault_from_carrier,
    validate_no_self_inclusion,
)
from .theme import apply_titlebar_theme_hwnd, set_scale_global, set_theme_globals


_DANGEROUS_EXT_EXEC = frozenset({
    ".exe", ".bat", ".cmd", ".com", ".msi", ".ps1",
    ".vbs", ".vbe", ".scr", ".lnk", ".pif", ".sh", ".command",
})


def _path_conflicts_with_vault(item_path: Path, vault_path: Path) -> bool:
    """Return True if item_path is the vault itself, a parent dir of the vault, or a symlink to either."""
    v_res = vault_path.resolve()
    x_res = item_path.resolve()
    if x_res == v_res or x_res in v_res.parents:
        return True
    if vault_path.exists() and item_path.exists() and os.path.samefile(item_path, vault_path):
        return True
    if item_path.is_symlink() and vault_path.exists() and x_res.exists() and os.path.samefile(x_res, vault_path):
        return True
    return False


def _set_win_clipboard_text(text: str, sensitive: bool = True) -> bool:
    if not sys.platform.startswith("win"):
        return False
    try:
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        CF_UNICODETEXT = 13
        GMEM_MOVEABLE = 0x0002
        u32.OpenClipboard.argtypes = [ctypes.c_void_p]
        u32.OpenClipboard.restype = ctypes.c_int
        u32.EmptyClipboard.restype = ctypes.c_int
        u32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
        u32.SetClipboardData.restype = ctypes.c_void_p
        u32.RegisterClipboardFormatW.argtypes = [ctypes.c_wchar_p]
        u32.RegisterClipboardFormatW.restype = ctypes.c_uint
        u32.CloseClipboard.restype = ctypes.c_int
        k32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
        k32.GlobalAlloc.restype = ctypes.c_void_p
        k32.GlobalLock.argtypes = [ctypes.c_void_p]
        k32.GlobalLock.restype = ctypes.c_void_p
        k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        k32.GlobalFree.argtypes = [ctypes.c_void_p]

        def _put_format(fmt_id: int, payload: bytes) -> bool:
            if not fmt_id:
                return False
            hg = k32.GlobalAlloc(GMEM_MOVEABLE, len(payload))
            if not hg:
                return False
            ptr = k32.GlobalLock(hg)
            if not ptr:
                k32.GlobalFree(hg)
                return False
            ctypes.memmove(ptr, payload, len(payload))
            k32.GlobalUnlock(hg)
            if not u32.SetClipboardData(fmt_id, hg):
                k32.GlobalFree(hg)
                return False
            return True

        if not u32.OpenClipboard(None):
            return False
        try:
            u32.EmptyClipboard()
            if text:
                raw = (text + "\0").encode("utf-16-le")
                if not _put_format(CF_UNICODETEXT, raw):
                    return False
                if sensitive:
                    dword_zero = b"\x00\x00\x00\x00"
                    for fmt_name in (
                        "ExcludeClipboardContentFromMonitorProcessing",
                        "CanIncludeInClipboardHistory",
                    ):
                        fmt_id = u32.RegisterClipboardFormatW(fmt_name)
                        if fmt_id:
                            _put_format(fmt_id, dword_zero)
            return True
        finally:
            u32.CloseClipboard()
    except Exception:
        return False


def _get_win_clipboard_text() -> str:
    if not sys.platform.startswith("win"):
        return ""
    try:
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        CF_UNICODETEXT = 13
        u32.IsClipboardFormatAvailable.argtypes = [ctypes.c_uint]
        u32.IsClipboardFormatAvailable.restype = ctypes.c_int
        u32.OpenClipboard.argtypes = [ctypes.c_void_p]
        u32.OpenClipboard.restype = ctypes.c_int
        u32.GetClipboardData.argtypes = [ctypes.c_uint]
        u32.GetClipboardData.restype = ctypes.c_void_p
        u32.CloseClipboard.restype = ctypes.c_int
        k32.GlobalLock.argtypes = [ctypes.c_void_p]
        k32.GlobalLock.restype = ctypes.c_void_p
        k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        if not u32.IsClipboardFormatAvailable(CF_UNICODETEXT):
            return ""
        if not u32.OpenClipboard(None):
            return ""
        try:
            h = u32.GetClipboardData(CF_UNICODETEXT)
            if not h:
                return ""
            ptr = k32.GlobalLock(h)
            if not ptr:
                return ""
            try:
                return ctypes.wstring_at(ptr)
            finally:
                k32.GlobalUnlock(h)
        finally:
            u32.CloseClipboard()
    except Exception:
        return ""


if sys.platform.startswith("win"):
    from ctypes import wintypes as _win32_wt

    class _WIN32_WINDOWPLACEMENT(ctypes.Structure):
        _fields_ = [
            ("length", _win32_wt.UINT),
            ("flags", _win32_wt.UINT),
            ("showCmd", _win32_wt.UINT),
            ("ptMinPosition", _win32_wt.POINT),
            ("ptMaxPosition", _win32_wt.POINT),
            ("rcNormalPosition", _win32_wt.RECT),
        ]

    class _WIN32_MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", _win32_wt.DWORD),
            ("rcMonitor", _win32_wt.RECT),
            ("rcWork", _win32_wt.RECT),
            ("dwFlags", _win32_wt.DWORD),
        ]
else:
    _win32_wt = None
    _WIN32_WINDOWPLACEMENT = None
    _WIN32_MONITORINFO = None

_WIN32_U32_CONFIGURED = False


def _win32_setup_u32():
    global _WIN32_U32_CONFIGURED
    u32 = ctypes.windll.user32
    wintypes = _win32_wt
    if not _WIN32_U32_CONFIGURED:
        u32.IsWindow.argtypes = [wintypes.HWND]
        u32.IsWindow.restype = wintypes.BOOL
        u32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u32.GetWindowLongW.restype = ctypes.c_long
        u32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        u32.SetWindowLongW.restype = ctypes.c_long
        u32.GetWindowPlacement.argtypes = [wintypes.HWND, ctypes.POINTER(_WIN32_WINDOWPLACEMENT)]
        u32.GetWindowPlacement.restype = wintypes.BOOL
        u32.SetWindowPlacement.argtypes = [wintypes.HWND, ctypes.POINTER(_WIN32_WINDOWPLACEMENT)]
        u32.SetWindowPlacement.restype = wintypes.BOOL
        u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u32.GetWindowRect.restype = wintypes.BOOL
        u32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        u32.MonitorFromWindow.restype = wintypes.HMONITOR
        u32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_WIN32_MONITORINFO)]
        u32.GetMonitorInfoW.restype = wintypes.BOOL
        u32.SetWindowPos.argtypes = [
            wintypes.HWND, wintypes.HWND,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.UINT,
        ]
        u32.SetWindowPos.restype = wintypes.BOOL
        _WIN32_U32_CONFIGURED = True
    return u32, wintypes, _WIN32_WINDOWPLACEMENT, _WIN32_MONITORINFO


def _win32_enter_fullscreen(hwnd: int) -> dict:
    u32, wintypes, WINDOWPLACEMENT, MONITORINFO = _win32_setup_u32()
    GWL_STYLE = -16
    GWL_EXSTYLE = -20
    WS_OVERLAPPEDWINDOW = 0x00CF0000
    MONITOR_DEFAULTTONEAREST = 2
    HWND_TOPMOST = wintypes.HWND(-1)
    SWP_NOOWNERZORDER = 0x0200
    SWP_FRAMECHANGED = 0x0020

    h = wintypes.HWND(int(hwnd))
    style = u32.GetWindowLongW(h, GWL_STYLE)
    ex_style = u32.GetWindowLongW(h, GWL_EXSTYLE)
    wp = WINDOWPLACEMENT()
    wp.length = ctypes.sizeof(WINDOWPLACEMENT)
    u32.GetWindowPlacement(h, ctypes.byref(wp))
    rect = wintypes.RECT()
    u32.GetWindowRect(h, ctypes.byref(rect))

    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    hmon = u32.MonitorFromWindow(h, MONITOR_DEFAULTTONEAREST)
    if hmon and u32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        x = int(mi.rcMonitor.left)
        y = int(mi.rcMonitor.top)
        w = int(mi.rcMonitor.right - mi.rcMonitor.left)
        hgt = int(mi.rcMonitor.bottom - mi.rcMonitor.top)
    else:
        x, y, w, hgt = 0, 0, int(u32.GetSystemMetrics(0)), int(u32.GetSystemMetrics(1))

    u32.SetWindowLongW(h, GWL_STYLE, style & ~WS_OVERLAPPEDWINDOW)
    u32.SetWindowPos(h, HWND_TOPMOST, x, y, w, hgt, SWP_NOOWNERZORDER | SWP_FRAMECHANGED)
    return {
        "hwnd": int(hwnd),
        "style": int(style),
        "ex_style": int(ex_style),
        "placement": wp,
        "rect": rect,
    }


def _win32_exit_fullscreen(saved: dict) -> None:
    if not sys.platform.startswith("win") or not saved or saved.get("fallback"):
        return
    u32, wintypes, _WP, _MI = _win32_setup_u32()
    GWL_STYLE = -16
    GWL_EXSTYLE = -20
    HWND_NOTOPMOST = wintypes.HWND(-2)
    SWP_NOSIZE = 0x0001
    SWP_NOMOVE = 0x0002
    SWP_NOOWNERZORDER = 0x0200
    SWP_FRAMECHANGED = 0x0020

    h = wintypes.HWND(int(saved["hwnd"]))
    if not u32.IsWindow(h):
        return
    u32.SetWindowLongW(h, GWL_STYLE, int(saved["style"]))
    if "ex_style" in saved:
        u32.SetWindowLongW(h, GWL_EXSTYLE, int(saved["ex_style"]))
    wp = saved.get("placement")
    if wp is not None:
        u32.SetWindowPlacement(h, ctypes.byref(wp))
    rect = saved.get("rect")
    if (wp is None or getattr(wp, "showCmd", 0) != 3) and rect is not None:
        rw = max(200, int(rect.right - rect.left))
        rh = max(200, int(rect.bottom - rect.top))
        u32.SetWindowPos(
            h, HWND_NOTOPMOST,
            int(rect.left), int(rect.top), rw, rh,
            SWP_NOOWNERZORDER | SWP_FRAMECHANGED,
        )
    else:
        u32.SetWindowPos(
            h, HWND_NOTOPMOST,
            0, 0, 0, 0,
            SWP_NOSIZE | SWP_NOMOVE | SWP_NOOWNERZORDER | SWP_FRAMECHANGED,
        )


def _sanitize_file_types(file_types: list[str] | tuple[str, ...] | None) -> tuple[str, ...]:
    """Sanitize pywebview file filter descriptions to match pywebview.util.parse_file_type."""
    if not file_types:
        return ("All files (*.*)",)
    try:
        from webview.util import parse_file_type
    except Exception:
        parse_file_type = None
    cleaned: list[str] = []
    for raw in file_types:
        s = str(raw or "").strip()
        m = re.match(r"^(.+?)\s*(\(\*[^()]+\))$", s)
        if m:
            desc = re.sub(r"[^\w ]+", " ", m.group(1).replace("&", " and "))
            desc = " ".join(desc.split()) or "Files"
            cand = f"{desc} {m.group(2)}"
        else:
            cand = s
        if parse_file_type is not None:
            try:
                parse_file_type(cand)
                cleaned.append(cand)
            except Exception:
                continue
        elif cand:
            cleaned.append(cand)
    return tuple(cleaned) if cleaned else ("All files (*.*)",)


def _pywebview_filters_to_winforms(file_types: list[str] | None) -> str:
    ft = _sanitize_file_types(file_types)
    parts: list[str] = []
    for item in ft:
        m = re.match(r"^([\w ]+)\((\*(?:\.(?:\w+|\*))*(?:;\*(?:\.(?:\w+|\*))*)*)\)$", item)
        if m:
            desc = m.group(1).strip()
            pats = m.group(2).strip()
            parts.append(f"{desc} ({pats})|{pats}")
    return "|".join(parts) if parts else "All files (*.*)|*.*"


def _winforms_dialog_sta(mode: str, title: str = "", file_types: list[str] | None = None, multi: bool = False, default_name: str = ""):
    """Open native WinForms Open/Save/Folder dialog on a dedicated STA thread (browser fallback mode)."""
    try:
        import clr
    except Exception:
        os.environ["PYTHONNET_RUNTIME"] = "coreclr"
        import clr
    clr.AddReference("System.Windows.Forms")
    clr.AddReference("System.Threading")
    import System.Windows.Forms as WinForms
    from System.Threading import ApartmentState, Thread, ThreadStart

    result: dict = {"ok": True, "val": [] if mode == "open" else ""}

    def _run():
        owner = None
        dlg = None
        try:
            owner = WinForms.Form()
            owner.TopMost = True
            owner.ShowInTaskbar = False
            owner.FormBorderStyle = getattr(WinForms.FormBorderStyle, "None")
            owner.StartPosition = WinForms.FormStartPosition.CenterScreen
            owner.Opacity = 0.0
            owner.Width = 0
            owner.Height = 0
            owner.Show()
            owner.BringToFront()
            owner.Activate()
            if mode == "open":
                dlg = WinForms.OpenFileDialog()
                dlg.Multiselect = bool(multi)
                dlg.Filter = _pywebview_filters_to_winforms(file_types)
                if title:
                    dlg.Title = str(title)
                if dlg.ShowDialog(owner) == WinForms.DialogResult.OK:
                    result["val"] = [str(p) for p in dlg.FileNames]
            elif mode == "save":
                dlg = WinForms.SaveFileDialog()
                dlg.Filter = _pywebview_filters_to_winforms(file_types)
                if default_name:
                    dlg.FileName = str(default_name)
                if title:
                    dlg.Title = str(title)
                if dlg.ShowDialog(owner) == WinForms.DialogResult.OK:
                    result["val"] = str(dlg.FileName)
            elif mode == "folder":
                dlg = WinForms.FolderBrowserDialog()
                if title:
                    dlg.Description = str(title)
                if dlg.ShowDialog(owner) == WinForms.DialogResult.OK:
                    result["val"] = str(dlg.SelectedPath)
        except Exception as exc:
            result["ok"] = False
            result["error"] = str(exc)
        finally:
            if dlg is not None:
                try:
                    dlg.Dispose()
                except Exception:
                    pass
            if owner is not None:
                try:
                    owner.Close()
                    owner.Dispose()
                except Exception:
                    pass

    t = Thread(ThreadStart(_run))
    t.SetApartmentState(ApartmentState.STA)
    t.Start()
    t.Join()
    return result


class _TaskState:
    def __init__(self, tid: str, title: str):
        self.id = tid
        self.title = title
        self.lock = threading.Lock()
        self.status = "running"  # running | done | error | cancelled
        self.pct = 0.0
        self.label = ""
        self.done_bytes = 0
        self.total_bytes = 0
        self.result = None
        self.error = ""
        self.cancel = threading.Event()
        self.q: queue.Queue = queue.Queue()
        self.prog = Progress(self.q)


class _MediaWindowApi:
    """Restricted js_api facade exposed only to secondary media viewer windows."""

    def __init__(self, api: VaultApi, wid: str, sid: str):
        self._api = api
        self._wid = str(wid)
        self._sid = str(sid)

    def get_media_window_payload(self, wid: str) -> dict:
        if str(wid) != self._wid:
            return {"ok": False, "error": "Access denied"}
        return self._api.get_media_window_payload(self._wid)

    def close_media_window(self, wid: str) -> dict:
        if str(wid) != self._wid:
            return {"ok": False, "error": "Access denied"}
        return self._api.close_media_window(self._wid)

    def set_window_fullscreen(self, enable: bool, wid: str = "") -> dict:
        if wid and str(wid) != self._wid:
            return {"ok": False, "fullscreen": False, "error": "Access denied"}
        return self._api.set_window_fullscreen(enable, self._wid)

    def get_bootstrap(self) -> dict:
        res = dict(self._api.get_bootstrap())
        res["open_sessions"] = [
            s for s in res.get("open_sessions", [])
            if s.get("sid") == self._sid
        ]
        return res

    def copy_to_clipboard(self, text: str, sensitive: bool = True) -> dict:
        return self._api.copy_to_clipboard(text, sensitive=sensitive)

    def read_text_entry(self, sid: str, eid: int) -> dict:
        if str(sid) != self._sid:
            return {"ok": False, "error": "Access denied"}
        return self._api.read_text_entry(self._sid, eid)


class VaultApi:
    """Thread-safe js_api bridge for the AnemoVault HTML/CSS/JS desktop shell."""

    def __init__(self, app):
        self._app = app
        self._lock = threading.RLock()
        self._sessions: dict[str, VaultSession] = {}
        self._tasks: dict[str, _TaskState] = {}
        self._media_windows: dict[str, dict] = {}
        self._fs_windows: dict[str, dict] = {}
        self._clip_timer: threading.Timer | None = None
        self._clip_secret: str = ""
        self._ipc_events: list[dict] = []

        # P2P live state
        self._p2p_sender: P2PSenderSession | None = None
        self._p2p_send_logs: list[str] = []
        self._p2p_send_ticket: str = ""
        self._p2p_send_pin: str = ""
        self._p2p_send_err: str = ""
        self._p2p_send_gen: int = 0
        self._p2p_recv_gen: int = 0
        self._p2p_recv_state: dict = {"status": "idle", "logs": [], "pct": 0, "label": "", "saved": [], "sas": "", "error": ""}
        self._p2p_recv_cancel = threading.Event()
        self._lan_disc: LanDiscovery | None = None

        # Recovery live state
        self._rec_cancel = threading.Event()
        self._rec_pause = threading.Event()
        self._rec_state: dict = {
            "running": False, "paused": False, "done": 0, "total": 0,
            "rate": 0.0, "elapsed": 0.0, "eta": -1.0, "current": "",
            "found": None, "finished": False, "cancelled": False, "error": "", "path": "",
        }
        self._rec_prev_prio = None

        # Backend inactivity auto-lock watchdog
        self._last_activity: float = time.monotonic()
        self._autolock_stop = threading.Event()
        self._autolock_thread = threading.Thread(target=self._autolock_loop, daemon=True)
        self._autolock_thread.start()

    # ---- Helpers ------------------------------------------------------------
    def _touch_activity(self) -> None:
        self._last_activity = time.monotonic()

    def _autolock_loop(self) -> None:
        while not self._autolock_stop.wait(5.0):
            try:
                mins = int(self._app.settings.get("autolock", 0) or 0)
            except Exception:
                mins = 0
            if mins <= 0:
                continue
            with self._lock:
                has_open = any(not s.locked for s in self._sessions.values())
                any_mut = any(s.is_mutating for s in self._sessions.values())
                idle_sec = time.monotonic() - self._last_activity
            if has_open and not any_mut and idle_sec >= mins * 60.0:
                try:
                    self.close_all_sessions()
                except Exception:
                    pass

    def _get_session(self, sid: str) -> VaultSession | None:
        self._touch_activity()
        with self._lock:
            return self._sessions.get(str(sid))

    def _i18n_dict(self) -> dict[str, str]:
        return {k: T(k) for k in S}

    def _entry_kind(self, ent: Entry) -> str:
        if ent.is_dir:
            return "dir"
        ext = ent.ext.lower()
        if ext in IMAGE_EXT:
            return "image"
        if ext in VIDEO_EXT:
            return "video"
        if ext in AUDIO_EXT:
            return "audio"
        if ext in PDF_EXT:
            return "pdf"
        if ext in TEXT_EXT:
            return "text"
        if f".{ext}" in ARCHIVE_EXT:
            return "archive"
        return "other"

    def _has_thumb(self, ent: Entry) -> bool:
        if ent.is_dir:
            return False
        ext = ent.ext.lower()
        if ext in IMAGE_EXT and HAS_PIL:
            return True
        if ext in PDF_EXT and HAS_PDF and HAS_PIL:
            return True
        return False

    def _session_payload(self, sid: str, sess: VaultSession) -> dict:
        v = sess.vault
        fmt_attr = getattr(v, "format_label", "Vault")
        fmt_label = fmt_attr() if callable(fmt_attr) else str(fmt_attr or "Vault")
        return {
            "sid": sid,
            "path": str(v.path),
            "name": getattr(sess, "display_name", None) or v.path.name,
            "kind": kind_of(v.path) if hasattr(v, "path") else "avlt4",
            "format_label": fmt_label,
            "read_only": bool(getattr(v, "read_only", False)),
            "is_archive": bool(getattr(v, "is_archive", False)),
            "is_nested": bool(getattr(sess, "is_nested", False)),
            "parent_sid": getattr(sess, "parent_sid", None),
            "hint": getattr(v, "hint", "") or "",
            "locked": bool(sess.locked),
            "entry_count": self._count_vault_files(v) if not sess.locked else 0,
        }

    @staticmethod
    def _count_vault_files(v) -> int:
        with v._io_lock:
            return sum(1 for e in v.entries if not e.is_dir)

    def _deps_payload(self) -> list[dict]:
        sevenz = locate_7z()
        unrar = locate_unrar()
        return [
            {
                "name": "Cryptography / OpenSSL",
                "status": f"{T('dep_ok')} (cryptography)" if HAS_CRYPTO else T("dep_openssl_fb"),
                "ok": True,
            },
            {
                "name": "pywebview (Desktop HTML UI)",
                "status": T("dep_ok") if HAS_WEBVIEW else T("dep_missing_hint", hint="pip install pywebview"),
                "ok": HAS_WEBVIEW,
            },
            {
                "name": "Pillow (Images / Thumbnails / PNG LSB)",
                "status": T("dep_ok") if HAS_PIL else T("dep_missing_hint", hint="pip install pillow"),
                "ok": HAS_PIL,
            },
            {
                "name": "pypdfium2 (PDF Zero-Extraction)",
                "status": T("dep_ok") if HAS_PDF else T("dep_missing_hint", hint="pip install pypdfium2"),
                "ok": HAS_PDF,
            },
            {
                "name": "Built-in Media (WebView2 + RAM Stream)",
                "status": T("dep_ok") if HAS_WEBVIEW else T("dep_missing"),
                "ok": HAS_WEBVIEW,
            },
            {
                "name": "pyzipper (.zip AES)",
                "status": T("dep_ok") if HAS_PYZIPPER else T("dep_zip_fb"),
                "ok": True,
            },
            {
                "name": "7-Zip / py7zr (.7z)",
                "status": (
                    T("dep_ok") if HAS_7Z else (
                        f"{T('dep_ok')} ({T('dep_bundled')}: {Path(sevenz).name})"
                        if (sevenz and is_bundled_tool(sevenz))
                        else (
                            f"{T('dep_ok')} ({Path(sevenz).name})"
                            if sevenz
                            else T("dep_missing_hint", hint="7-Zip" if getattr(sys, "frozen", False) else "pip install py7zr")
                        )
                    )
                ),
                "ok": bool(HAS_7Z or sevenz),
            },
            {
                "name": "rarfile / UnRAR (.rar)",
                "status": (
                    f"{T('dep_ok')} ({T('dep_bundled')})"
                    if (unrar and is_bundled_tool(unrar))
                    else (T("dep_ok") if (HAS_RARFILE or unrar) else T("dep_missing"))
                ),
                "ok": bool(HAS_RARFILE or unrar),
            },
        ]

    # ---- Bootstrap & Settings ----------------------------------------------
    def get_bootstrap(self) -> dict:
        self._touch_activity()
        s = self._app.settings
        tot, avail, pct = get_memory_status()
        with self._lock:
            open_sess = [
                self._session_payload(sid, sess)
                for sid, sess in self._sessions.items()
                if not sess.locked
            ]
        return {
            "app_ver": APP_VER,
            "lang": CUR.get("lang", "en"),
            "langs": [{"code": c, "name": LANGS[c]} for c in _ORDER],
            "i18n": self._i18n_dict(),
            "theme": s.get("theme", "dark"),
            "themes": THEMES,
            "themes_light": SPECIAL_LIGHT_THEMES,
            "ui_scale": int(s.get("ui_scale", 100)),
            "settings": dict(s.data),
            "deps": self._deps_payload(),
            "has_pil": HAS_PIL,
            "has_pdf": HAS_PDF,
            "has_media": HAS_WEBVIEW,
            "media_state": {"status": "ready" if HAS_WEBVIEW else "missing", "backend": "HTML5 WebView2 + LocalWebServer"},
            "recent": [
                {"path": p, "name": Path(p).name, "exists": Path(p).is_file()}
                for p in s.get("recent", [])
            ] if s.get("track_recent", True) else [],
            "managed_vaults": self.managed_vaults_list()["items"],
            "ctx_menu_registered": is_context_menu_registered(),
            "ram": {"total": tot, "avail": avail, "pct": pct},
            "media_base": self._app.server.base_url if self._app.server else "",
            "open_sessions": open_sess,
            "webview2_fallback": bool(getattr(self._app, "_browser_fallback_reason", "") == "webview2_missing"),
            "links": {
                "github_update": GITHUB_RELEASES_URL,
                "donation": DONATION_URL,
                "webview2_download": WEBVIEW2_DOWNLOAD_URL,
            },
            "platform": sys.platform,
        }

    def get_licenses(self) -> dict:
        self._touch_activity()
        texts = read_license_texts()
        return {
            "ok": True,
            "license": texts["license"],
            "third_party": texts["third_party"],
            "third_party_notices": texts["third_party_notices"],
        }

    def open_external_url(self, target: str) -> dict:
        self._touch_activity()
        allowed = {
            "github_update": GITHUB_RELEASES_URL,
            "donation": DONATION_URL,
            "webview2_download": WEBVIEW2_DOWNLOAD_URL,
        }
        url = allowed.get(str(target or "").strip())
        if not url:
            return {"ok": False, "error": "Unsupported external link target"}
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https" or not parsed.netloc:
            return {"ok": False, "error": "Invalid external URL"}
        try:
            opened = bool(webbrowser.open(url, new=2))
            return {"ok": opened, "url": url}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def set_language(self, lang: str) -> dict:
        if lang not in LANGS:
            return {"ok": False, "error": "Unsupported language"}
        CUR["lang"] = lang
        self._app.settings.set("language", lang)
        return {"ok": True, "lang": lang, "i18n": self._i18n_dict(), "deps": self._deps_payload()}

    def set_theme(self, theme_key: str) -> dict:
        if theme_key not in THEMES:
            theme_key = "dark"
        set_theme_globals(theme_key)
        self._app.settings.set("theme", theme_key)
        sm = self._app.settings.get("special_theme_mode", "dark")
        hwnd = self._app.get_hwnd()
        if hwnd:
            apply_titlebar_theme_hwnd(hwnd, theme_key, special_mode=sm)
        with self._lock:
            mwins = [rec.get("win") for rec in self._media_windows.values() if rec.get("win") is not None]
        for mw in mwins:
            try:
                nh = getattr(getattr(mw, "native", None), "Handle", None)
                if nh is not None:
                    apply_titlebar_theme_hwnd(int(nh.ToInt64()), theme_key, special_mode=sm)
            except Exception:
                pass
        return {"ok": True, "theme": theme_key, "palette": THEMES[theme_key]}

    def set_ui_scale(self, pct: int) -> dict:
        val = set_scale_global(pct)
        self._app.settings.set("ui_scale", val)
        return {"ok": True, "ui_scale": val}

    def set_setting(self, key: str, value) -> dict:
        self._touch_activity()
        allowed = {
            "media_mode", "media_preload_enabled", "media_preload_count", "bg_media_playback", "vault_thumb_cache", "compression_mode",
            "viewer_open_mode", "volume", "repeat",
            "clipboard_clear_sec", "view_mode", "grid_size",
            "sort_key", "sort_rev", "dirs_first", "secure_delete_on_move",
            "p2p_relay", "p2p_public_ep", "autolock", "track_recent",
            "panic_button_enabled", "panic_action",
            "main_accent", "special_theme_mode",
        }
        if key not in allowed:
            return {"ok": False, "error": "Unknown setting"}
        if key == "viewer_open_mode":
            if value not in ("inline", "tab", "window"):
                return {"ok": False, "error": "Invalid viewer_open_mode"}
        elif key == "media_mode":
            if value not in ("ram", "disk"):
                return {"ok": False, "error": "Invalid media_mode"}
        elif key == "view_mode":
            if value not in ("list", "grid"):
                return {"ok": False, "error": "Invalid view_mode"}
        elif key == "grid_size":
            if value not in ("small", "medium", "large", "xlarge"):
                return {"ok": False, "error": "Invalid grid_size"}
        elif key == "sort_key":
            if value not in ("name", "size", "date", "type"):
                return {"ok": False, "error": "Invalid sort_key"}
        elif key in ("sort_rev", "dirs_first", "secure_delete_on_move"):
            value = bool(value)
        elif key == "clipboard_clear_sec":
            try:
                value = max(0, min(86400, int(value)))
            except (TypeError, ValueError):
                return {"ok": False, "error": "Invalid integer"}
        elif key == "autolock":
            try:
                value = max(0, min(1440, int(value)))
            except (TypeError, ValueError):
                return {"ok": False, "error": "Invalid integer"}
        elif key == "media_preload_count":
            try:
                value = max(1, min(12, int(value)))
            except (TypeError, ValueError):
                return {"ok": False, "error": "Invalid integer"}
        elif key == "volume":
            try:
                value = max(0, min(100, int(value)))
            except (TypeError, ValueError):
                return {"ok": False, "error": "Invalid integer"}
        elif key == "repeat":
            try:
                value = max(0, min(2, int(value)))
            except (TypeError, ValueError):
                return {"ok": False, "error": "Invalid integer"}
        elif key == "media_preload_enabled":
            value = bool(value)
        elif key == "bg_media_playback":
            value = bool(value)
        elif key == "vault_thumb_cache":
            value = bool(value)
        elif key == "compression_mode":
            if value not in ("off", "smart", "aggressive"):
                return {"ok": False, "error": "Invalid compression_mode"}
            with self._lock:
                for s_obj in self._sessions.values():
                    if not s_obj.locked and not getattr(s_obj.vault, "is_archive", False):
                        s_obj.vault.compression_mode = value
        elif key == "track_recent":
            value = bool(value)
            if not value:
                self._app.settings.clear_recent()
        elif key == "panic_button_enabled":
            value = bool(value)
        elif key == "panic_action":
            if value not in ("lock_minimize", "lock_exit", "lock_only"):
                return {"ok": False, "error": "Invalid panic_action"}
        elif key == "main_accent":
            val_s = str(value or "").strip()
            if val_s and not re.fullmatch(r"#[0-9a-fA-F]{6}", val_s):
                return {"ok": False, "error": "Invalid main_accent"}
            value = val_s.lower()
        elif key == "special_theme_mode":
            if value not in ("dark", "light"):
                return {"ok": False, "error": "Invalid special_theme_mode"}
            tkey = self._app.settings.get("theme", "dark")
            hwnd = self._app.get_hwnd()
            if hwnd:
                apply_titlebar_theme_hwnd(hwnd, tkey, special_mode=value)
            with self._lock:
                mwins = [rec.get("win") for rec in self._media_windows.values() if rec.get("win") is not None]
            for mw in mwins:
                try:
                    nh = getattr(getattr(mw, "native", None), "Handle", None)
                    if nh is not None:
                        apply_titlebar_theme_hwnd(int(nh.ToInt64()), tkey, special_mode=value)
                except Exception:
                    pass
        self._app.settings.set(key, value)
        return {"ok": True, "key": key, "value": self._app.settings.get(key)}

    def clear_recent_vaults(self) -> dict:
        self._app.settings.clear_recent()
        return {"ok": True, "recent": []}

    def get_ram_status(self) -> dict:
        tot, avail, pct = get_memory_status()
        return {"total": tot, "avail": avail, "pct": pct}

    def get_diagnostics(self) -> dict:
        lines = [
            f"App Version: {APP_VER}",
            f"Platform: {sys.platform}",
            f"Crypto Backend: {CRYPTO_BACKEND}",
            f"Desktop Shell: pywebview ({'OK' if HAS_WEBVIEW else 'Missing'})",
            f"Media Streamer: LocalWebServer RAM/Encrypted-Disk ({'Active' if self._app.server else 'Idle'})",
            f"PDF Engine: pypdfium2 ({'OK' if HAS_PDF else 'Missing'})",
            f"Image/Stego Engine: Pillow ({'OK' if HAS_PIL else 'Missing'})",
            "Video Thumbnails: Built-in HTML5 <video> + <canvas>",
        ]
        return {
            "ok": True,
            "text": "\n".join(lines),
            "deps": self._deps_payload(),
            "media_state": {"status": "ready" if HAS_WEBVIEW else "missing", "backend": "HTML5 WebView2 + LocalWebServer"},
        }

    def register_context_menu(self, enable: bool) -> dict:
        try:
            if enable:
                register_context_menu()
            else:
                unregister_context_menu()
            return {"ok": True, "registered": is_context_menu_registered()}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def copy_to_clipboard(self, text: str, sensitive: bool = True) -> dict:
        self._touch_activity()
        ok = _set_win_clipboard_text(str(text), sensitive=bool(sensitive))
        with self._lock:
            if self._clip_timer is not None:
                self._clip_timer.cancel()
                self._clip_timer = None
            self._clip_secret = ""
            if ok and sensitive:
                sec = int(self._app.settings.get("clipboard_clear_sec", 120))
                if sec > 0:
                    self._clip_secret = str(text)

                    def _clear():
                        with self._lock:
                            secret = self._clip_secret
                            if not secret:
                                return
                        if _get_win_clipboard_text() == secret:
                            _set_win_clipboard_text("", sensitive=False)
                        with self._lock:
                            if self._clip_secret == secret:
                                self._clip_secret = ""

                    t = threading.Timer(sec, _clear)
                    t.daemon = True
                    t.start()
                    self._clip_timer = t
        return {"ok": ok}

    def _flush_clipboard_clear(self) -> None:
        with self._lock:
            if self._clip_timer is not None:
                self._clip_timer.cancel()
                self._clip_timer = None
            secret = self._clip_secret
            self._clip_secret = ""
        if secret and _get_win_clipboard_text() == secret:
            _set_win_clipboard_text("")

    # ---- Native File Dialogs ------------------------------------------------
    def pick_files(self, title: str = "", file_types: list[str] | None = None, multi: bool = True) -> dict:
        win = self._app.window
        if win is None:
            if sys.platform.startswith("win"):
                r = _winforms_dialog_sta("open", title=title, file_types=file_types, multi=multi)
                if not r.get("ok"):
                    return {"ok": False, "paths": [], "error": r.get("error", "Dialog error")}
                return {"ok": True, "paths": r.get("val") or []}
            return {"ok": False, "paths": [], "error": "Window not ready"}
        try:
            import webview
            ft = _sanitize_file_types(file_types)
            res = win.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=bool(multi), file_types=ft)
            paths = [str(p) for p in res] if res else []
            return {"ok": True, "paths": paths}
        except Exception as exc:
            return {"ok": False, "paths": [], "error": str(exc)}

    def pick_folder(self, title: str = "") -> dict:
        win = self._app.window
        if win is None:
            if sys.platform.startswith("win"):
                r = _winforms_dialog_sta("folder", title=title)
                if not r.get("ok"):
                    return {"ok": False, "path": "", "error": r.get("error", "Dialog error")}
                return {"ok": True, "path": r.get("val") or ""}
            return {"ok": False, "path": "", "error": "Window not ready"}
        try:
            import webview
            res = win.create_file_dialog(webview.FileDialog.FOLDER, allow_multiple=False)
            path = str(res[0]) if res else ""
            return {"ok": True, "path": path}
        except Exception as exc:
            return {"ok": False, "path": "", "error": str(exc)}

    def pick_save_file(self, default_name: str = "", file_types: list[str] | None = None) -> dict:
        win = self._app.window
        if win is None:
            if sys.platform.startswith("win"):
                r = _winforms_dialog_sta("save", file_types=file_types, default_name=default_name)
                if not r.get("ok"):
                    return {"ok": False, "path": "", "error": r.get("error", "Dialog error")}
                return {"ok": True, "path": r.get("val") or ""}
            return {"ok": False, "path": "", "error": "Window not ready"}
        try:
            import webview
            ft = _sanitize_file_types(file_types)
            res = win.create_file_dialog(
                webview.FileDialog.SAVE,
                save_filename=str(default_name or ""),
                file_types=ft,
            )
            if isinstance(res, (list, tuple)):
                path = str(res[0]) if res else ""
            else:
                path = str(res) if res else ""
            return {"ok": True, "path": path}
        except Exception as exc:
            return {"ok": False, "path": "", "error": str(exc)}

    # ---- Background Task Runner ---------------------------------------------
    def _spawn_task(self, title: str, worker) -> str:
        tid = secrets.token_hex(8)
        ts = _TaskState(tid, title)
        with self._lock:
            # Prune old completed tasks
            if len(self._tasks) > 40:
                old = []
                for k, v in self._tasks.items():
                    with v.lock:
                        if v.status != "running":
                            old.append(k)
                for k in old[:len(old) - 10]:
                    self._tasks.pop(k, None)
            self._tasks[tid] = ts

        def _run():
            try:
                res = worker(ts.prog, ts.cancel)
                with ts.lock:
                    if ts.cancel.is_set():
                        ts.status = "cancelled"
                    else:
                        ts.result = res
                        ts.pct = 100.0
                        ts.status = "done"
            except Cancelled:
                with ts.lock:
                    ts.status = "cancelled"
            except Exception as exc:
                with ts.lock:
                    ts.error = str(exc) or type(exc).__name__
                    ts.status = "error"

        threading.Thread(target=_run, daemon=True).start()
        return tid

    def poll_task(self, tid: str) -> dict:
        with self._lock:
            ts = self._tasks.get(str(tid))
        if ts is None:
            return {"ok": False, "status": "error", "error": "Task not found"}
        with ts.lock:
            while True:
                try:
                    msg = ts.q.get_nowait()
                except queue.Empty:
                    break
                if isinstance(msg, tuple) and msg[0] == "p":
                    _, lbl, done, tot = msg
                    ts.label = str(lbl or "")
                    ts.done_bytes = int(done or 0)
                    ts.total_bytes = int(tot or 0)
                    if ts.total_bytes > 0:
                        ts.pct = max(0.0, min(100.0, (ts.done_bytes * 100.0) / ts.total_bytes))
            return {
                "ok": True,
                "id": ts.id,
                "title": ts.title,
                "status": ts.status,
                "pct": round(ts.pct, 1),
                "label": ts.label,
                "done_bytes": ts.done_bytes,
                "total_bytes": ts.total_bytes,
                "result": ts.result,
                "error": ts.error,
            }

    def cancel_task(self, tid: str) -> dict:
        with self._lock:
            ts = self._tasks.get(str(tid))
        if ts is not None:
            ts.cancel.set()
            return {"ok": True}
        return {"ok": False}

    # ---- Password & Vault Lifecycle -----------------------------------------
    def check_password_strength(self, pw: str) -> dict:
        bits, lvl = pw_strength(pw or "")
        return {"bits": round(bits, 1), "level": lvl, "label": T(f"lvl{lvl}")}

    def generate_password(self, length: int = 20) -> dict:
        self._touch_activity()
        try:
            n = max(8, min(128, int(length)))
        except (TypeError, ValueError):
            n = 20
        pw = gen_password(n)
        bits, lvl = pw_strength(pw)
        return {
            "ok": True,
            "password": pw,
            "length": n,
            "bits": round(bits, 1),
            "level": lvl,
            "label": T(f"lvl{lvl}"),
        }

    def peek_vault(self, path: str) -> dict:
        p = Path(path)
        info = Vault.peek_info(p)
        return {
            "ok": bool(info.get("kind")),
            "path": str(p),
            "name": p.name,
            "kind": info.get("kind"),
            "hint": info.get("hint", ""),
            "encrypted": bool(info.get("encrypted", True)),
            "carrier_mode": info.get("carrier_mode"),
            "size": int(info.get("size", 0)),
        }

    def open_vault(self, path: str, password: str | None = None) -> dict:
        self._touch_activity()
        p = Path(path)
        if not p.is_file():
            return {"ok": False, "error": T("not_vault")}

        def _open_sync():
            v = open_any_vault(p, password if password else None)
            if not getattr(v, "is_archive", False):
                v.compression_mode = self._app.settings.get("compression_mode", "smart")
            sid = secrets.token_hex(6)
            sess = VaultSession(self._app, v)
            payload = self._session_payload(sid, sess)
            with self._lock:
                self._sessions[sid] = sess
            self._app.settings.add_recent(str(p))
            return payload

        try:
            np = norm_path_str(p)
            with self._lock:
                for sid, sess in self._sessions.items():
                    if not sess.locked and norm_path_str(sess.vault.path).lower() == np.lower():
                        return {"ok": True, "already_open": True, "session": self._session_payload(sid, sess)}
            # Check quickly if password is required without spinning task
            info = Vault.peek_info(p)
            if not info.get("kind"):
                return {"ok": False, "error": T("open_bad_file", name=p.name)}
            if info.get("encrypted", True) and not password:
                return {"ok": False, "need_password": True, "hint": info.get("hint", ""), "name": p.name}
            res = _open_sync()
            return {"ok": True, "session": res}
        except PasswordRequired:
            return {"ok": False, "need_password": True, "hint": Vault.peek_info(p).get("hint", ""), "name": p.name}
        except WrongPassword:
            return {"ok": False, "wrong_password": True, "error": T("wrong_pw")}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def create_vault(
        self,
        path: str,
        password: str,
        hint: str = "",
        items: list[str] | None = None,
        secure_del: bool = False,
        confirm_secure_del: bool = False,
    ) -> dict:
        self._touch_activity()
        p = Path(path)
        if not password:
            return {"ok": False, "error": T("pw_empty")}
        if secure_del and not confirm_secure_del:
            return {"ok": False, "error": T("confirm_shred_req")}
        if not p.name.lower().endswith(VAULT_EXT):
            p = p.with_name(p.name + VAULT_EXT)
        if items:
            try:
                for x in items:
                    if _path_conflicts_with_vault(Path(x), p):
                        return {"ok": False, "error": T("vault_in_src")}
            except (OSError, RuntimeError) as exc:
                return {"ok": False, "error": str(exc)}

        def _work(prog, cancel):
            v = Vault.create(p, password, hint=hint or "")
            v.compression_mode = self._app.settings.get("compression_mode", "smart")
            try:
                if items:
                    new_ents = v.plan_add([Path(x) for x in items], "")
                    if new_ents:
                        v._commit(v.entries + new_ents, prog, cancel)
                    if secure_del and not cancel.is_set():
                        p_res = p.resolve()
                        for x in items:
                            xp = Path(x)
                            try:
                                if xp.resolve() == p_res or (p.exists() and xp.exists() and os.path.samefile(xp, p)):
                                    continue
                            except OSError:
                                continue
                            if xp.is_dir() and not xp.is_symlink():
                                secure_delete_tree(xp, prog, cancel, exclude=p)
                            elif xp.is_file() or xp.is_symlink():
                                secure_delete(xp, prog, cancel)
                sid = secrets.token_hex(6)
                sess = VaultSession(self._app, v)
                payload = self._session_payload(sid, sess)
                with self._lock:
                    self._sessions[sid] = sess
                self._app.settings.add_recent(str(p))
                return {"session": payload}
            except BaseException:
                v.wipe()
                raise

        tid = self._spawn_task(T("new_vault"), _work)
        return {"ok": True, "task_id": tid}

    def _close_media_windows(self, sid: str | None = None) -> int:
        with self._lock:
            keys = [
                wid for wid, rec in self._media_windows.items()
                if sid is None or rec.get("sid") == str(sid)
            ]
            removed = [(wid, self._media_windows.pop(wid), self._fs_windows.pop(wid, None)) for wid in keys]
        for _wid, rec, fs_saved in removed:
            win = rec.get("win")
            if win is not None:
                if fs_saved is not None:
                    try:
                        if fs_saved.get("fallback"):
                            win.toggle_fullscreen()
                        else:
                            _win32_exit_fullscreen(fs_saved)
                    except Exception:
                        pass
                try:
                    win.destroy()
                except Exception:
                    pass
        return len(removed)

    def open_media_window(self, sid: str, items: list[dict], idx: int, title: str = "") -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if not self._app.server:
            return {"ok": False, "error": "Server not running"}
        if self._app.window is None:
            wid = secrets.token_hex(6)
            payload = {"wid": wid, "sid": str(sid), "items": list(items or []), "idx": int(idx or 0)}
            url = f"{self._app.server.base_url}/?viewer_win={wid}"
            with self._lock:
                self._media_windows[wid] = {"sid": str(sid), "win": None, "payload": payload}
            return {"ok": True, "wid": wid, "url": url, "browser_popup": True}
        try:
            import webview
            wid = secrets.token_hex(6)
            payload = {"wid": wid, "sid": str(sid), "items": list(items or []), "idx": int(idx or 0)}
            theme_key = self._app.settings.get("theme", "dark")
            bg = THEMES.get(theme_key, THEMES["dark"])["bg"]
            url = f"{self._app.server.base_url}/?viewer_win={wid}"
            win = webview.create_window(
                str(title or "AnemoVault Viewer"),
                url=url,
                js_api=_MediaWindowApi(self, wid, str(sid)),
                width=1080,
                height=720,
                min_size=(540, 380),
                background_color=bg,
                text_select=True,
            )
            with self._lock:
                self._media_windows[wid] = {"sid": str(sid), "win": win, "payload": payload}

            def _on_loaded():
                try:
                    nh = getattr(getattr(win, "native", None), "Handle", None)
                    if nh is not None:
                        apply_titlebar_theme_hwnd(int(nh.ToInt64()), self._app.settings.get("theme", "dark"))
                except Exception:
                    pass

            def _on_closed():
                with self._lock:
                    self._media_windows.pop(wid, None)
                    self._fs_windows.pop(wid, None)

            win.events.loaded += _on_loaded
            win.events.closed += _on_closed
            return {"ok": True, "wid": wid}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def get_media_window_payload(self, wid: str) -> dict:
        with self._lock:
            rec = self._media_windows.get(str(wid))
            payload = dict(rec["payload"]) if rec else None
        if not payload:
            return {"ok": False, "error": "Window closed"}
        sess = self._get_session(payload["sid"])
        if sess is None or sess.locked:
            self._close_media_windows(payload["sid"])
            return {"ok": False, "error": "Session locked"}
        return {"ok": True, "payload": payload}

    def close_media_window(self, wid: str) -> dict:
        wkey = str(wid or "")
        with self._lock:
            rec = self._media_windows.pop(wkey, None)
            fs_saved = self._fs_windows.pop(wkey, None)
        win = rec.get("win") if rec else None
        if win is not None:
            if fs_saved is not None:
                try:
                    if fs_saved.get("fallback"):
                        win.toggle_fullscreen()
                    else:
                        _win32_exit_fullscreen(fs_saved)
                except Exception:
                    pass
            try:
                win.destroy()
            except Exception:
                pass
        return {"ok": True}

    def set_window_fullscreen(self, enable: bool, wid: str = "") -> dict:
        wkey = str(wid or "") or "main"
        if wkey == "main":
            win = self._app.window
        else:
            with self._lock:
                rec = self._media_windows.get(wkey)
                win = rec.get("win") if rec else None
        if win is None:
            if wkey == "main" and self._app.window is None:
                return {"ok": False, "fullscreen": False, "browser_fallback": True}
            return {"ok": False, "fullscreen": False, "error": "Window not found"}
        want = bool(enable)
        with self._lock:
            cur_fs = wkey in self._fs_windows
        try:
            if want and not cur_fs:
                hwnd = None
                if sys.platform == "win32":
                    try:
                        nh = getattr(getattr(win, "native", None), "Handle", None)
                        if nh is not None:
                            hwnd = int(nh.ToInt64())
                    except Exception:
                        hwnd = None
                    if not hwnd and wkey == "main":
                        hwnd = self._app.get_hwnd()
                if hwnd:
                    saved = _win32_enter_fullscreen(hwnd)
                else:
                    win.toggle_fullscreen()
                    saved = {"fallback": True}
                with self._lock:
                    self._fs_windows[wkey] = saved
            elif not want and cur_fs:
                with self._lock:
                    saved = self._fs_windows.pop(wkey, None)
                if saved is not None:
                    if saved.get("fallback"):
                        win.toggle_fullscreen()
                    else:
                        _win32_exit_fullscreen(saved)
            return {"ok": True, "fullscreen": want}
        except Exception as exc:
            return {"ok": False, "fullscreen": cur_fs, "error": str(exc)}

    def open_nested_archive(self, sid: str, eid: int, password: str | None = None) -> dict:
        self._touch_activity()
        parent_sid = str(sid)
        parent = self._get_session(parent_sid)
        if parent is None or parent.locked:
            return {"ok": False, "error": "Session locked"}
        with parent.vault._io_lock:
            ent = next((e for e in parent.vault.entries if e.id == int(eid) and not e.is_dir), None)
        if ent is None:
            return {"ok": False, "error": "Entry not found"}
        if f".{ent.ext.lower()}" not in ARCHIVE_EXT:
            return {"ok": False, "error": "Not a supported archive"}
        # Reuse existing nested session if already open
        with self._lock:
            for csid, csess in self._sessions.items():
                if (
                    not csess.locked
                    and getattr(csess, "parent_sid", None) == parent_sid
                    and getattr(csess, "parent_eid", None) == ent.id
                ):
                    return {"ok": True, "already_open": True, "session": self._session_payload(csid, csess)}
        if parent.stash is None:
            return {"ok": False, "error": "Session stash unavailable"}
        rev = getattr(parent.vault, "_rev", 0)
        cache_key = (ent.id, rev)
        nested_cache = getattr(parent, "_nested_stash_cache", None)
        if nested_cache is None:
            nested_cache = {}
            parent._nested_stash_cache = nested_cache
        stashed_p = nested_cache.get(cache_key)
        try:
            if not stashed_p or not Path(stashed_p).is_file():
                stashed_p = parent.stash.extract(parent.vault, ent)
                nested_cache[cache_key] = stashed_p
            stashed_p = Path(stashed_p)
            info = Vault.peek_info(stashed_p)
            if not info.get("kind"):
                return {"ok": False, "error": T("open_bad_file", name=ent.name)}
            if info.get("encrypted", True) and not password:
                return {"ok": False, "need_password": True, "hint": info.get("hint", ""), "name": ent.name}
            v = open_any_vault(stashed_p, password if password else None)
            v.read_only = True
            child_sid = secrets.token_hex(6)
            child_sess = VaultSession(self._app, v)
            child_sess.parent_sid = parent_sid
            child_sess.parent_eid = ent.id
            child_sess.display_name = ent.name
            child_sess.is_nested = True
            payload = self._session_payload(child_sid, child_sess)
            with self._lock:
                self._sessions[child_sid] = child_sess
            return {"ok": True, "session": payload}
        except PasswordRequired:
            hint = ""
            try:
                if stashed_p and Path(stashed_p).is_file():
                    hint = Vault.peek_info(Path(stashed_p)).get("hint", "")
            except Exception:
                pass
            return {"ok": False, "need_password": True, "hint": hint, "name": ent.name}
        except WrongPassword:
            return {"ok": False, "wrong_password": True, "error": T("wrong_pw")}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def convert_archive_to_vault(
        self,
        sid: str,
        dest_path: str,
        password: str,
        hint: str = "",
        secure_del_source: bool = False,
        confirm_secure_del: bool = False,
    ) -> dict:
        self._touch_activity()
        sid_s = str(sid)
        sess = self._get_session(sid_s)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if not getattr(sess.vault, "is_archive", False):
            return {"ok": False, "error": "Source is not an archive"}
        if not password:
            return {"ok": False, "error": T("pw_empty")}
        dest_p = Path(dest_path)
        if not dest_p.name.lower().endswith(VAULT_EXT):
            dest_p = dest_p.with_name(dest_p.name + VAULT_EXT)
        try:
            if _path_conflicts_with_vault(Path(sess.vault.path), dest_p):
                return {"ok": False, "error": T("vault_in_src")}
        except (OSError, RuntimeError) as exc:
            return {"ok": False, "error": str(exc)}
        is_nested = bool(getattr(sess, "is_nested", False))
        if secure_del_source:
            if is_nested:
                return {"ok": False, "error": "Cannot securely delete nested archive copy"}
            if not confirm_secure_del:
                return {"ok": False, "error": T("confirm_shred_req")}

        def _work(prog, cancel):
            stage_dir = Path(tempfile.mkdtemp(prefix="anemovault_conv_"))
            dst_v = None
            try:
                with sess.vault._io_lock:
                    entries = list(sess.vault.entries)
                pairs = [(e, e.path) for e in entries]
                sess.vault.extract(pairs, stage_dir, prog, cancel)
                if cancel.is_set():
                    raise Cancelled()
                dst_v = Vault.create(dest_p, password, hint=hint or "")
                dst_v.compression_mode = self._app.settings.get("compression_mode", "smart")
                stage_items = list(stage_dir.iterdir())
                new_ents = dst_v.plan_add(stage_items, "") if stage_items else []
                if new_ents:
                    dst_v._commit(dst_v.entries + new_ents, prog, cancel)
                elif not stage_items:
                    dst_v._commit([], prog, cancel)
                if cancel.is_set():
                    raise Cancelled()
                file_count = sum(1 for e in new_ents if not e.is_dir)
                dst_v.wipe()
                dst_v = None
                deleted_src = False
                if secure_del_source and not is_nested and not cancel.is_set():
                    src_p = Path(sess.vault.path)
                    self._close_session_internal(sid_s, force=True)
                    if src_p.is_file():
                        secure_delete(src_p)
                        deleted_src = True
                return {
                    "path": str(dest_p),
                    "count": file_count,
                    "deleted_source": deleted_src,
                }
            finally:
                if dst_v is not None:
                    try:
                        dst_v.wipe()
                    except Exception:
                        pass
                try:
                    secure_delete_tree(stage_dir)
                except Exception:
                    shutil.rmtree(stage_dir, ignore_errors=True)

        tid = self._spawn_task(T("convert_to_vault"), _work)
        return {"ok": True, "task_id": tid}

    def _close_session_internal(self, sid: str, force: bool = False) -> dict:
        sid_s = str(sid)
        with self._lock:
            sess = self._sessions.get(sid_s)
            child_sids = [
                csid for csid, csess in self._sessions.items()
                if csid != sid_s and getattr(csess, "parent_sid", None) == sid_s
            ]
            if sess is None:
                self._close_media_windows(sid_s)
                if self._app.server:
                    self._app.server.invalidate_session(sid_s)
                return {"ok": True}
            if not force and sess.is_mutating:
                return {"ok": False, "error": "Vault busy"}
            self._sessions.pop(sid_s, None)
        # Cascade close nested archive sessions before purging parent stash
        for csid in child_sids:
            self._close_session_internal(csid, force=True)
        self._close_media_windows(sid_s)
        if self._app.server:
            self._app.server.invalidate_session(sid_s)
        try:
            sess.lock_all()
        except Exception:
            pass
        return {"ok": True}

    def close_session(self, sid: str) -> dict:
        return self._close_session_internal(sid, force=False)

    def close_all_sessions(self) -> dict:
        with self._lock:
            if any(sess.is_mutating for sess in self._sessions.values()):
                return {"ok": False, "error": "Vault busy"}
            items = list(self._sessions.items())
            self._sessions.clear()
        self._close_media_windows(None)
        for sid, sess in items:
            if self._app.server:
                self._app.server.invalidate_session(str(sid))
            try:
                sess.lock_all()
            except Exception:
                pass
        self._flush_clipboard_clear()
        return {"ok": True, "closed": len(items)}

    def panic_lock(self, action: str = "") -> dict:
        act = action if action in ("lock_minimize", "lock_exit", "lock_only") else self._app.settings.get("panic_action", "lock_minimize")
        self._rec_cancel.set()
        self._rec_pause.clear()
        self.p2p_stop_send()
        self.p2p_lan_stop()
        with self._lock:
            self._p2p_recv_cancel.set()
            self._rec_state["found"] = ""
            items = list(self._sessions.items())
            self._sessions.clear()
        self._close_media_windows(None)
        for sid, sess in items:
            if self._app.server:
                self._app.server.invalidate_session(str(sid))
            try:
                sess.lock_all()
            except Exception:
                pass
        self._flush_clipboard_clear()
        _set_win_clipboard_text("")
        win = self._app.window
        if win is not None:
            if act == "lock_minimize":
                try:
                    win.minimize()
                except Exception:
                    pass
            elif act == "lock_exit":
                def _exit_win():
                    time.sleep(0.08)
                    try:
                        win.destroy()
                    except Exception:
                        pass
                threading.Thread(target=_exit_win, daemon=True).start()
        elif act == "lock_exit" and self._app.server is not None:
            self._app.server.client_closed.set()
            self._app.server.force_exit.set()
        return {"ok": True, "action": act, "closed": len(items)}

    def decrypt_vault_to_dir(self, path: str, password: str | None, dest_dir: str) -> dict:
        p = Path(path)
        dest = Path(dest_dir)
        info = Vault.peek_info(p)
        if not info.get("kind"):
            return {"ok": False, "error": T("not_vault")}
        if info.get("encrypted", True) and not password:
            return {"ok": False, "need_password": True, "hint": info.get("hint", "")}

        def _work(prog, cancel):
            v = open_any_vault(p, password if password else None)
            try:
                pairs = [(e, e.path) for e in v.entries]
                ok_cnt, bad = v.extract(pairs, dest, prog, cancel)
                return {"ok_cnt": ok_cnt, "bad": bad, "dest": str(dest)}
            finally:
                v.wipe()

        tid = self._spawn_task(T("dec_vault"), _work)
        return {"ok": True, "task_id": tid}

    # ---- Explorer Operations ------------------------------------------------
    def list_entries(self, sid: str, cwd: str = "", search: str = "", sort_key: str = "name", sort_rev: bool = False, dirs_first: bool = True) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked or closed"}
        v = sess.vault
        cwd_clean = str(cwd or "").strip("/")
        q = str(search or "").strip().lower()

        with v._io_lock:
            entries = list(v.entries)

        dirs_set: set[str] = {""}
        for e in entries:
            if e.is_dir:
                dirs_set.add(e.path.strip("/"))
            else:
                par = e.parent
                while par:
                    dirs_set.add(par)
                    par = par.rpartition("/")[0]
        tree_dirs = sorted(dirs_set, key=lambda d: (d.count("/"), d.lower()))

        # Calculate direct children or search matches
        items = []
        if q:
            for e in entries:
                if q in e.name.lower() or q in e.path.lower():
                    items.append({
                        "id": e.id,
                        "path": e.path,
                        "name": e.name,
                        "is_dir": e.is_dir,
                        "size": 0 if e.is_dir else e.size,
                        "size_fmt": "" if e.is_dir else fmt_size(e.size),
                        "mtime": e.mtime,
                        "date_fmt": fmt_date(e.mtime),
                        "ext": e.ext.lower(),
                        "kind": self._entry_kind(e),
                        "has_thumb": self._has_thumb(e),
                    })
        else:
            seen_virtual_dirs: dict[str, int] = {}
            dir_sizes: dict[str, int] = {}
            prefix = (cwd_clean + "/") if cwd_clean else ""
            for e in entries:
                ep = e.path.strip("/")
                if not ep:
                    continue
                if prefix and not ep.startswith(prefix):
                    continue
                rel = ep[len(prefix):] if prefix else ep
                if "/" not in rel:
                    row = {
                        "id": e.id,
                        "path": ep,
                        "name": e.name,
                        "is_dir": e.is_dir,
                        "size": 0 if e.is_dir else e.size,
                        "size_fmt": "" if e.is_dir else fmt_size(e.size),
                        "mtime": e.mtime,
                        "date_fmt": fmt_date(e.mtime),
                        "ext": e.ext.lower(),
                        "kind": self._entry_kind(e),
                        "has_thumb": self._has_thumb(e),
                    }
                    if e.is_dir:
                        prev_idx = seen_virtual_dirs.get(ep)
                        if prev_idx is not None:
                            items[prev_idx] = row
                        else:
                            seen_virtual_dirs[ep] = len(items)
                            items.append(row)
                    else:
                        items.append(row)
                else:
                    sub_dir = rel.split("/", 1)[0]
                    full_sub = f"{cwd_clean}/{sub_dir}" if cwd_clean else sub_dir
                    if not e.is_dir:
                        dir_sizes[full_sub] = dir_sizes.get(full_sub, 0) + e.size
                    if full_sub not in seen_virtual_dirs:
                        seen_virtual_dirs[full_sub] = len(items)
                        items.append({
                            "id": -1,
                            "path": full_sub,
                            "name": sub_dir,
                            "is_dir": True,
                            "size": 0,
                            "size_fmt": "",
                            "mtime": e.mtime,
                            "date_fmt": fmt_date(e.mtime),
                            "ext": "",
                            "kind": "dir",
                            "has_thumb": False,
                        })
            for it in items:
                if it["is_dir"] and it["path"] in dir_sizes:
                    it["size"] = dir_sizes[it["path"]]
                    it["size_fmt"] = fmt_size(it["size"])

        def _skey(it: dict):
            if sort_key == "size":
                k = it["size"]
            elif sort_key == "date":
                k = it["mtime"]
            elif sort_key == "type":
                k = (it["ext"], it["name"].lower())
            else:
                k = it["name"].lower()
            return k

        if dirs_first:
            d_list = sorted([x for x in items if x["is_dir"]], key=_skey, reverse=bool(sort_rev))
            f_list = sorted([x for x in items if not x["is_dir"]], key=_skey, reverse=bool(sort_rev))
            items = d_list + f_list
        else:
            items = sorted(items, key=_skey, reverse=bool(sort_rev))

        return {
            "ok": True,
            "cwd": cwd_clean,
            "tree": tree_dirs,
            "items": items,
            "session": self._session_payload(sid, sess),
        }

    def add_items_to_vault(
        self,
        sid: str,
        cwd: str,
        paths: list[str],
        secure_del: bool = False,
        confirm_secure_del: bool = False,
    ) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if getattr(sess.vault, "read_only", False):
            return {"ok": False, "error": T("read_only_arch")}
        if secure_del and not confirm_secure_del:
            return {"ok": False, "error": T("confirm_shred_req")}
        src_paths = [Path(x) for x in (paths or [])]
        try:
            validate_no_self_inclusion(sess.vault, src_paths)
        except VaultError as exc:
            return {"ok": False, "error": str(exc)}

        def _work(prog, cancel):
            if not sess.begin_mutation():
                raise VaultError("Vault busy")
            try:
                v = sess.vault
                new_ents = v.plan_add(src_paths, cwd or "")
                if not new_ents:
                    return {"added": 0}
                v._commit(v.entries + new_ents, prog, cancel)
                if secure_del and not cancel.is_set():
                    v_path = Path(v.path)
                    v_res = v_path.resolve()
                    for xp in src_paths:
                        try:
                            if xp.resolve() == v_res or (v_path.exists() and xp.exists() and os.path.samefile(xp, v_path)):
                                continue
                        except OSError:
                            continue
                        if xp.is_dir() and not xp.is_symlink():
                            secure_delete_tree(xp, prog, cancel, exclude=v.path)
                        elif xp.is_file() or xp.is_symlink():
                            secure_delete(xp, prog, cancel)
                if self._app.server:
                    self._app.server.invalidate_session(sid)
                return {"added": len(new_ents)}
            finally:
                sess.end_mutation()

        tid = self._spawn_task(T("add_files"), _work)
        return {"ok": True, "task_id": tid}

    @staticmethod
    def _clean_single_name(raw: str) -> str:
        s = str(raw or "").strip().strip("/\\")
        if not s or "/" in s or "\\" in s or "\x00" in s or s in (".", ".."):
            return ""
        return safe_name(s)

    def create_folder(self, sid: str, cwd: str, name: str) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        v = sess.vault
        if getattr(v, "read_only", False):
            return {"ok": False, "error": T("read_only_arch")}
        clean = self._clean_single_name(name)
        if not clean:
            return {"ok": False, "error": T("folder_name")}
        rel = f"{cwd.strip('/')}/{clean}" if cwd and cwd.strip("/") else clean
        with v._io_lock:
            if any(e.path.lower() == rel.lower() for e in v.entries):
                return {"ok": False, "error": T("exists", name=clean)}

        def _work(prog, cancel):
            if not sess.begin_mutation():
                raise VaultError("Vault busy")
            try:
                ent = Entry(v.next_id, rel, True, 0, time.time())
                v.next_id += 1
                v._commit(v.entries + [ent], prog, cancel)
                return {"path": rel}
            finally:
                sess.end_mutation()

        tid = self._spawn_task(T("new_folder"), _work)
        return {"ok": True, "task_id": tid}

    def rename_entry(self, sid: str, path: str, new_name: str) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        v = sess.vault
        if getattr(v, "read_only", False):
            return {"ok": False, "error": T("read_only_arch")}
        clean = self._clean_single_name(new_name)
        if not clean:
            return {"ok": False, "error": T("new_name")}
        old_p = str(path).strip("/")
        par = old_p.rpartition("/")[0]
        new_p = f"{par}/{clean}" if par else clean
        if new_p.lower() == old_p.lower():
            return {"ok": True, "noop": True}
        with v._io_lock:
            if any(e.path.lower() == new_p.lower() for e in v.entries):
                return {"ok": False, "error": T("exists", name=clean)}

        def _work(prog, cancel):
            if not sess.begin_mutation():
                raise VaultError("Vault busy")
            try:
                updated = []
                for e in v.entries:
                    cp = Entry(
                        e.id, e.path, e.is_dir, e.size, e.mtime, e.sha, e.off, e.length, e.nchunks,
                        comp=e.comp, chunk_lens=(list(e.chunk_lens) if e.chunk_lens else None),
                    )
                    if cp.path.lower() == old_p.lower():
                        cp.path = new_p
                    elif cp.path.lower().startswith(old_p.lower() + "/"):
                        cp.path = new_p + cp.path[len(old_p):]
                    updated.append(cp)
                v._commit(updated, prog, cancel)
                if self._app.server:
                    self._app.server.invalidate_session(sid)
                return {"new_path": new_p}
            finally:
                sess.end_mutation()

        tid = self._spawn_task(T("rename"), _work)
        return {"ok": True, "task_id": tid}

    def optimize_vault(self, sid: str) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if getattr(sess.vault, "read_only", False) or getattr(sess.vault, "is_archive", False):
            return {"ok": False, "error": T("read_only_arch")}
        if getattr(sess.vault, "version", 0) != 4:
            return {"ok": False, "error": "Compression optimization requires AVLT4"}
        mode = self._app.settings.get("compression_mode", "smart")

        def _work(prog, cancel):
            if not sess.begin_mutation():
                raise VaultError("Vault busy")
            try:
                res = sess.vault.optimize_compression(mode=mode, prog=prog, cancel=cancel)
                if self._app.server:
                    self._app.server.invalidate_session(sid)
                return res
            finally:
                sess.end_mutation()

        tid = self._spawn_task(T("optimize_vault"), _work)
        return {"ok": True, "task_id": tid}

    def move_entries(self, sid: str, paths: list[str], dest_dir: str) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if getattr(sess.vault, "read_only", False):
            return {"ok": False, "error": T("read_only_arch")}

        def _work(prog, cancel):
            if not sess.begin_mutation():
                raise VaultError("Vault busy")
            try:
                ok = sess.vault.move_entries(paths, dest_dir or "", prog, cancel)
                if self._app.server:
                    self._app.server.invalidate_session(sid)
                return {"moved": bool(ok)}
            finally:
                sess.end_mutation()

        tid = self._spawn_task("Move", _work)
        return {"ok": True, "task_id": tid}

    def delete_entries(self, sid: str, paths: list[str]) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if getattr(sess.vault, "read_only", False):
            return {"ok": False, "error": T("read_only_arch")}
        targets = [str(p).strip("/").lower() for p in paths if str(p).strip("/")]

        def _work(prog, cancel):
            if not sess.begin_mutation():
                raise VaultError("Vault busy")
            try:
                kept = []
                for e in sess.vault.entries:
                    ep = e.path.strip("/").lower()
                    if any(ep == t or ep.startswith(t + "/") for t in targets):
                        continue
                    kept.append(e)
                deleted_cnt = len(sess.vault.entries) - len(kept)
                sess.vault._commit(kept, prog, cancel)
                if self._app.server:
                    self._app.server.invalidate_session(sid)
                return {"deleted": deleted_cnt}
            finally:
                sess.end_mutation()

        tid = self._spawn_task(T("delete"), _work)
        return {"ok": True, "task_id": tid}

    def extract_entries(self, sid: str, paths: list[str], dest_dir: str, extract_all: bool = False) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        v = sess.vault
        dest = Path(dest_dir)
        with v._io_lock:
            entries = list(v.entries)
        if extract_all or not paths:
            pairs = [(e, e.path) for e in entries]
        else:
            sel = [str(p).strip("/") for p in paths if str(p).strip("/")]
            pairs = []
            seen_rels: set[str] = set()
            for e in entries:
                ep = e.path.strip("/")
                for sp in sel:
                    if ep == sp:
                        rel_out = e.name
                        if rel_out.lower() in seen_rels:
                            rel_out = e.path
                        seen_rels.add(rel_out.lower())
                        pairs.append((e, rel_out))
                        break
                    elif ep.startswith(sp + "/"):
                        base_name = sp.rsplit("/", 1)[-1]
                        rel = f"{base_name}/{ep[len(sp) + 1:]}"
                        if rel.lower() in seen_rels:
                            rel = e.path
                        seen_rels.add(rel.lower())
                        pairs.append((e, rel))
                        break

        def _work(prog, cancel):
            ok_cnt, bad = v.extract(pairs, dest, prog, cancel)
            return {"ok_cnt": ok_cnt, "bad": bad, "dest": str(dest)}

        tid = self._spawn_task(T("extract"), _work)
        return {"ok": True, "task_id": tid}

    def verify_vault(self, sid: str, paths: list[str] | None = None) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        pset = {str(p).strip("/") for p in (paths or []) if str(p or "").strip("/")}

        def _work(prog, cancel):
            with sess.vault._io_lock:
                if pset:
                    entries = [
                        e for e in sess.vault.entries
                        if not e.is_dir and (
                            e.path in pset or any(e.path.startswith(p + "/") for p in pset)
                        )
                    ]
                else:
                    entries = list(sess.vault.entries)
            results = sess.vault.verify(entries, prog, cancel)
            return {"results": results}

        tid = self._spawn_task(T("verify"), _work)
        return {"ok": True, "task_id": tid}

    def change_password(self, sid: str, old_pw: str, new_pw: str, new_hint: str = "") -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if getattr(sess.vault, "read_only", False):
            return {"ok": False, "error": T("read_only_arch")}
        if not new_pw:
            return {"ok": False, "error": T("pw_empty")}

        def _work(prog, cancel):
            if not sess.begin_mutation():
                raise VaultError("Vault busy")
            try:
                sess.vault.change_password(old_pw, new_pw, new_hint=new_hint, prog=prog, cancel=cancel)
                if self._app.server:
                    self._app.server.invalidate_session(sid)
                return {"session": self._session_payload(sid, sess)}
            finally:
                sess.end_mutation()

        tid = self._spawn_task(T("change_pw"), _work)
        return {"ok": True, "task_id": tid}

    # ---- Built-in Viewer (Text / PDF / System) ------------------------------
    def read_text_entry(self, sid: str, eid: int) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        with sess.vault._io_lock:
            ent = next((e for e in sess.vault.entries if e.id == int(eid) and not e.is_dir), None)
        if ent is None:
            return {"ok": False, "error": "Entry not found"}
        if ent.size > MAX_TEXT:
            return {"ok": False, "error": T("no_preview")}
        try:
            with VaultStream(sess.vault, ent) as st:
                raw = st.readall()
            text = raw.decode("utf-8", errors="replace")
            return {
                "ok": True,
                "text": text,
                "read_only": bool(getattr(sess.vault, "read_only", False)),
                "name": ent.name,
                "path": ent.path,
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def save_text_entry(self, sid: str, eid: int, content: str) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        if getattr(sess.vault, "read_only", False):
            return {"ok": False, "error": T("read_only_arch")}
        with sess.vault._io_lock:
            ent = next((e for e in sess.vault.entries if e.id == int(eid) and not e.is_dir), None)
        if ent is None:
            return {"ok": False, "error": "Entry not found"}
        if not sess.begin_mutation():
            return {"ok": False, "error": "Vault busy"}
        try:
            new_ent = sess.vault.add_bytes(ent.path, content.encode("utf-8"), overwrite=True)
            if self._app.server:
                self._app.server.invalidate_session(sid)
            return {"ok": True, "id": new_ent.id, "size": new_ent.size, "size_fmt": fmt_size(new_ent.size)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        finally:
            sess.end_mutation()

    def open_external_entry(self, sid: str, eid: int) -> dict:
        sess = self._get_session(sid)
        if sess is None or sess.locked:
            return {"ok": False, "error": "Session locked"}
        with sess.vault._io_lock:
            ent = next((e for e in sess.vault.entries if e.id == int(eid) and not e.is_dir), None)
        if ent is None:
            return {"ok": False, "error": "Entry not found"}
        ext = Path(ent.name).suffix.lower()
        if ext in _DANGEROUS_EXT_EXEC:
            return {
                "ok": False,
                "error": f"Direct OS execution of executable/script file '{ext}' is blocked for security. Extract the file manually if you trust it.",
            }
        if sess.stash is None:
            return {"ok": False, "error": "Session stash unavailable"}
        try:
            out_p = sess.stash.extract(sess.vault, ent)
            open_with_system(out_p)
            return {"ok": True, "path": str(out_p)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    # ---- Tools: SHA-256 Hash ------------------------------------------------
    def hash_files(self, paths: list[str]) -> dict:
        files = [Path(p) for p in paths if Path(p).is_file()]
        if not files:
            return {"ok": False, "error": "No valid files selected"}

        def _work(prog, cancel):
            prog.set_total(sum(p.stat().st_size for p in files))
            out = []
            for p in files:
                if cancel.is_set():
                    raise Cancelled()
                prog.set_label(p.name)
                digest = sha256_file(p, prog=prog, cancel=cancel)
                out.append({"path": str(p), "name": p.name, "size": p.stat().st_size, "size_fmt": fmt_size(p.stat().st_size), "sha256": digest})
            return {"items": out}

        tid = self._spawn_task(T("hash_tool"), _work)
        return {"ok": True, "task_id": tid}

    # ---- Tools: Steganography -----------------------------------------------
    def stego_inspect(self, carrier_path: str) -> dict:
        p = Path(carrier_path)
        if not p.is_file():
            return {"ok": False, "error": "File not found"}
        info = Vault.peek_info(p)
        cap = None
        if p.suffix.lower() == ".png" and HAS_PIL:
            try:
                from ..vault_io import png_lsb_capacity
                cap = int(png_lsb_capacity(p, bpc=1))
            except Exception:
                cap = None
        return {
            "ok": True,
            "path": str(p),
            "size": p.stat().st_size,
            "size_fmt": fmt_size(p.stat().st_size),
            "detected": bool(info.get("carrier_mode")),
            "kind": info.get("kind"),
            "carrier_mode": info.get("carrier_mode"),
            "hint": info.get("hint", ""),
            "png_capacity": cap,
            "png_capacity_fmt": fmt_size(cap) if cap is not None else "",
        }

    def stego_embed(self, vault_path: str, carrier_path: str, out_path: str, method: str = "polyglot") -> dict:
        def _work(_prog, cancel):
            out = embed_vault_into_file(vault_path, carrier_path, out_path, method=method, cancel=cancel)
            return {"output": str(out), "method": method}

        tid = self._spawn_task(T("stego_btn"), _work)
        return {"ok": True, "task_id": tid}

    def stego_extract(self, carrier_path: str, out_path: str, strip_clean_path: str = "") -> dict:
        def _work(_prog, cancel):
            mode = extract_vault_from_carrier(carrier_path, out_path, cancel=cancel)
            clean_out = ""
            if strip_clean_path and mode == "polyglot":
                strip_vault_from_carrier(carrier_path, strip_clean_path)
                clean_out = str(Path(strip_clean_path))
            return {"mode": mode, "output": str(Path(out_path)), "clean_carrier": clean_out}

        tid = self._spawn_task(T("stego_btn"), _work)
        return {"ok": True, "task_id": tid}

    # ---- Vault Manager & AutoFilter -----------------------------------------
    def managed_vaults_list(self) -> dict:
        items = []
        for raw in self._app.settings.get("managed_vaults", []):
            p = Path(raw)
            exists = p.is_file()
            info = Vault.peek_info(p) if exists else {}
            items.append({
                "path": str(p),
                "name": p.name,
                "exists": exists,
                "size": p.stat().st_size if exists else 0,
                "size_fmt": fmt_size(p.stat().st_size) if exists else "-",
                "kind": info.get("kind") or "-",
                "hint": info.get("hint", ""),
            })
        return {"ok": True, "items": items}

    def managed_vaults_add(self, path: str) -> dict:
        self._app.settings.add_managed_vault(path)
        return self.managed_vaults_list()

    def managed_vaults_remove(self, path: str) -> dict:
        self._app.settings.remove_managed_vault(path)
        return self.managed_vaults_list()

    def autofilter_preview(self, src_dir: str, exts: str, recursive: bool = True, exclude_vault: str = "") -> dict:
        try:
            matches, untouched = scan_auto_filter_files(
                src_dir, exts, include_sub=bool(recursive),
                exclude_path=exclude_vault or None,
            )
            total_sz = 0
            for p in matches:
                try:
                    if p.is_file():
                        total_sz += p.stat().st_size
                except OSError:
                    pass
            return {
                "ok": True,
                "match_count": len(matches),
                "untouched_count": len(untouched),
                "total_size": total_sz,
                "total_size_fmt": fmt_size(total_sz),
                "matches": [str(p) for p in matches[:500]],
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def autofilter_run(
        self,
        src_dir: str,
        vault_path: str,
        password: str,
        exts: str,
        recursive: bool = True,
        create_new: bool = False,
        hint: str = "",
        confirm_secure_del: bool = False,
    ) -> dict:
        if not confirm_secure_del:
            return {"ok": False, "error": T("confirm_shred_req")}
        vp = Path(vault_path)
        if create_new and not vp.name.lower().endswith(VAULT_EXT):
            vp = vp.with_name(vp.name + VAULT_EXT)
        try:
            if _path_conflicts_with_vault(Path(src_dir), vp):
                return {"ok": False, "error": T("vault_in_src")}
        except (OSError, RuntimeError) as exc:
            return {"ok": False, "error": str(exc)}
        np = norm_path_str(vp)
        with self._lock:
            if any(not sess.locked and norm_path_str(sess.vault.path).lower() == np.lower() for sess in self._sessions.values()):
                return {"ok": False, "error": "Vault is currently open; close it before running Auto-Filter."}

        def _work(prog, cancel):
            matches, _untouched = scan_auto_filter_files(
                src_dir, exts, include_sub=bool(recursive), exclude_path=vp,
            )
            if create_new:
                v = Vault.create(vp, password, hint=hint or "")
            else:
                v = Vault.open(vp, password)
            try:
                deleted, skipped = auto_filter_vault_folder(src_dir, v, matches, prog=prog, cancel=cancel)
                self._app.settings.add_managed_vault(str(vp))
                self._app.settings.add_recent(str(vp))
                return {"deleted": deleted, "skipped": skipped, "untouched": len(_untouched)}
            finally:
                v.wipe()

        tid = self._spawn_task(T("auto_filter"), _work)
        return {"ok": True, "task_id": tid}

    # ---- P2P Transfer -------------------------------------------------------
    def p2p_stun_check(self) -> dict:
        try:
            res = stun_public_endpoint()
            if res and isinstance(res, dict):
                return {"ok": True, "ip": res["ip"], "port": res["port"], "server": res.get("server", "")}
            return {"ok": False, "error": "STUN endpoint unreachable"}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def p2p_lan_start(self) -> dict:
        try:
            with self._lock:
                if self._lan_disc is None:
                    ld = LanDiscovery()
                    ld.start()
                    self._lan_disc = ld
                else:
                    ld = self._lan_disc
                if self._p2p_sender is not None and self._p2p_send_ticket:
                    ld.set_share(self._p2p_sender.lan_beacon())
                sender_id = self._p2p_sender.share_id if self._p2p_sender else ""
                peers = [p for p in ld.get_peers() if p.get("id") != sender_id]
            return {"ok": True, "peers": peers}
        except Exception as exc:
            return {"ok": False, "peers": [], "error": str(exc)}

    def p2p_lan_stop(self) -> dict:
        with self._lock:
            ld = self._lan_disc
            self._lan_disc = None
        if ld is not None:
            try:
                ld.stop()
            except Exception:
                pass
        return {"ok": True}

    def p2p_lan_peers(self) -> dict:
        with self._lock:
            ld = self._lan_disc
            sender_id = self._p2p_sender.share_id if self._p2p_sender else ""
        if ld is None:
            return {"ok": True, "peers": []}
        peers = [p for p in ld.get_peers() if p.get("id") != sender_id]
        return {"ok": True, "peers": peers}

    def p2p_start_send(
        self,
        paths: list[str],
        pin: str,
        relay_addr: str = "",
        public_ep: str = "",
        use_upnp: bool = True,
        relay_auth: str = "",
        tls_ca: str = "",
    ) -> dict:
        self.p2p_stop_send()
        if not paths:
            return {"ok": False, "error": "No files selected"}
        if not pin:
            pin = str(secrets.randbelow(900000) + 100000)

        with self._lock:
            self._p2p_send_gen += 1
            gen = self._p2p_send_gen
            self._p2p_send_logs = ["Starting P2P listener..."]
            self._p2p_send_ticket = ""
            self._p2p_send_pin = pin
            self._p2p_send_err = ""
        self._app.settings.set("p2p_relay", relay_addr or "")
        self._app.settings.set("p2p_public_ep", public_ep or "")

        def _log(msg: str):
            with self._lock:
                if self._p2p_send_gen != gen:
                    return
                self._p2p_send_logs.append(str(msg))
                if len(self._p2p_send_logs) > 200:
                    self._p2p_send_logs = self._p2p_send_logs[-200:]

        sess = P2PSenderSession(
            [Path(x) for x in paths],
            pin,
            relay_addr=relay_addr or "",
            log_cb=_log,
            public_ep=public_ep or "",
            relay_auth=relay_auth or "",
            tls_ca=tls_ca or "",
        )
        with self._lock:
            self._p2p_sender = sess

        def _start():
            try:
                ticket = sess.start(try_upnp=bool(use_upnp))
                with self._lock:
                    if self._p2p_send_gen != gen or self._p2p_sender is not sess:
                        try:
                            sess.stop()
                        except Exception:
                            pass
                        return
                    self._p2p_send_ticket = ticket
                    if self._lan_disc is not None:
                        self._lan_disc.set_share(sess.lan_beacon())
                _log(T("p2p_share_ready", pin="******"))
            except Exception as exc:
                with self._lock:
                    if self._p2p_send_gen != gen or self._p2p_sender is not sess:
                        return
                    self._p2p_send_err = str(exc)
                    self._p2p_sender = None
                try:
                    sess.stop()
                except Exception:
                    pass
                _log(f"Error: {exc}")

        threading.Thread(target=_start, daemon=True).start()
        return {"ok": True, "pin": pin}

    def p2p_poll_send(self) -> dict:
        with self._lock:
            return {
                "active": self._p2p_sender is not None,
                "ticket": self._p2p_send_ticket,
                "pin": self._p2p_send_pin,
                "error": self._p2p_send_err,
                "logs": list(self._p2p_send_logs),
            }

    def p2p_stop_send(self) -> dict:
        with self._lock:
            self._p2p_send_gen += 1
            sess = self._p2p_sender
            self._p2p_sender = None
            self._p2p_send_ticket = ""
            self._p2p_send_pin = ""
            if self._lan_disc is not None:
                self._lan_disc.set_share(None)
            if sess is not None:
                self._p2p_send_logs.append("Stopped sharing.")
        if sess is not None:
            try:
                sess.stop()
            except Exception:
                pass
        return {"ok": True}

    def p2p_start_recv(self, ticket: str, pin: str, dest_dir: str, relay_auth: str = "", tls_ca: str = "") -> dict:
        with self._lock:
            self._p2p_recv_cancel.set()
            self._p2p_recv_gen += 1
            gen = self._p2p_recv_gen
            self._p2p_recv_cancel = threading.Event()
            cancel_ev = self._p2p_recv_cancel
            q: queue.Queue = queue.Queue()
            prog = Progress(q)
            self._p2p_recv_state = {
                "status": "running", "logs": [T("p2p_connecting")], "pct": 0.0,
                "label": "", "saved": [], "sas": "", "error": "",
            }

        def _append_locked(msg: str):
            logs = self._p2p_recv_state["logs"]
            logs.append(str(msg))
            if len(logs) > 200:
                del logs[:-200]

        def _append(msg: str):
            with self._lock:
                if self._p2p_recv_gen == gen:
                    _append_locked(msg)

        def _run():
            try:
                saved, sas = p2p_receive_files(
                    ticket, pin, Path(dest_dir), prog=prog, cancel=cancel_ev,
                    sas_cb=lambda s: _append(T("p2p_sas_ok", sas=s)),
                    relay_auth=relay_auth or "",
                    tls_ca=tls_ca or "",
                )
                with self._lock:
                    if self._p2p_recv_gen != gen:
                        return
                    self._p2p_recv_state["saved"] = [str(x) for x in saved]
                    self._p2p_recv_state["sas"] = sas
                    self._p2p_recv_state["pct"] = 100.0
                    self._p2p_recv_state["status"] = "done"
                    _append_locked(T("p2p_received", n=len(saved), sas=sas))
            except Cancelled:
                with self._lock:
                    if self._p2p_recv_gen != gen:
                        return
                    self._p2p_recv_state["status"] = "cancelled"
                    _append_locked("Cancelled.")
            except Exception as exc:
                with self._lock:
                    if self._p2p_recv_gen != gen:
                        return
                    self._p2p_recv_state["status"] = "error"
                    self._p2p_recv_state["error"] = str(exc)
                    _append_locked(f"Error: {exc}")

        def _pump_q():
            while True:
                with self._lock:
                    if self._p2p_recv_gen != gen or self._p2p_recv_state.get("status") != "running":
                        break
                try:
                    msg = q.get(timeout=0.1)
                    if isinstance(msg, tuple) and msg[0] == "p":
                        _, lbl, done, tot = msg
                        with self._lock:
                            if self._p2p_recv_gen == gen:
                                self._p2p_recv_state["label"] = str(lbl or "")
                                if tot and tot > 0:
                                    self._p2p_recv_state["pct"] = round(min(100.0, done * 100.0 / tot), 1)
                except queue.Empty:
                    pass

        threading.Thread(target=_run, daemon=True).start()
        threading.Thread(target=_pump_q, daemon=True).start()
        return {"ok": True}

    def p2p_poll_recv(self) -> dict:
        with self._lock:
            st = dict(self._p2p_recv_state)
            st["logs"] = list(st.get("logs", []))
            st["saved"] = list(st.get("saved", []))
            return st

    def p2p_cancel_recv(self) -> dict:
        with self._lock:
            self._p2p_recv_cancel.set()
        return {"ok": True}

    # ---- Recovery Engine ----------------------------------------------------
    def recovery_analyze(self, path: str) -> dict:
        res = RecoveryEngine.inspect_target(path)
        res.pop("verifier", None)
        return res

    def recovery_estimate(self, cfg: dict) -> dict:
        mode = cfg.get("mode", "smart")
        if mode == "mask":
            mask = cfg.get("mask", "")
            if not str(mask or "").strip():
                return {"total": 0}
            mask_wl = cfg.get("mask_wordlist") if "mask_wordlist" in cfg else cfg.get("wordlist")
            _it, total = RecoveryEngine.iter_mask_with_clues(
                mask,
                clues_text=cfg.get("clues", ""),
                hint_text=cfg.get("hint", ""),
                wordlist_path=mask_wl or None,
            )
            return {"total": int(total)}
        if mode == "brute":
            charset = "".join(dict.fromkeys(cfg.get("charset", "")))
            try:
                lo = max(1, int(cfg.get("min_len", 1)))
                hi = max(lo, int(cfg.get("max_len", lo)))
            except (TypeError, ValueError):
                return {"total": 0}
            tot = sum(len(charset) ** L for L in range(lo, hi + 1)) if charset else 0
            return {"total": int(tot)}
        return {"total": 0}

    def recovery_start(self, cfg: dict) -> dict:
        with self._lock:
            if self._rec_state.get("running"):
                return {"ok": False, "error": "Recovery already running"}
        path = cfg.get("path", "")
        if not path:
            return {"ok": False, "error": T("rec_pick_target")}
        info = RecoveryEngine.inspect_target(path)
        if not info.get("ok"):
            return {"ok": False, "error": info.get("error") or T("rec_unsupported")}
        if not info.get("encrypted") or info.get("verifier") is None:
            return {"ok": False, "error": T("rec_not_encrypted")}
        verifier = info["verifier"]
        mode = cfg.get("mode", "smart")
        try:
            workers = max(1, min(32, int(cfg.get("workers", info.get("recommended_workers", 2)))))
        except (TypeError, ValueError):
            workers = max(1, int(info.get("recommended_workers", 2)))
        total_est = 0

        if mode == "smart":
            cands = RecoveryEngine.iter_smart_clues(
                clues_text=cfg.get("clues", ""),
                hint_text=info.get("hint", ""),
                use_leet=bool(cfg.get("use_leet", True)),
                include_common=bool(cfg.get("include_common", True)),
            )
        elif mode == "dict":
            wl = cfg.get("wordlist", "")
            if not wl or not Path(wl).is_file():
                return {"ok": False, "error": T("rec_wordlist_err")}
            cands = RecoveryEngine.iter_wordlist(wl, mutate=bool(cfg.get("mutate_dict", False)))
        elif mode == "mask":
            mask = str(cfg.get("mask", "") or "").strip()
            if not mask:
                return {"ok": False, "error": T("rec_mask_err")}
            mask_wl = cfg.get("mask_wordlist") if "mask_wordlist" in cfg else cfg.get("wordlist")
            cands, total_est = RecoveryEngine.iter_mask_with_clues(
                mask,
                clues_text=cfg.get("clues", ""),
                hint_text=info.get("hint", ""),
                wordlist_path=mask_wl or None,
            )
        else:
            charset = "".join(dict.fromkeys(cfg.get("charset", "0123456789")))
            if not charset:
                return {"ok": False, "error": T("rec_charset_err")}
            try:
                lo = max(1, min(16, int(cfg.get("min_len", 1))))
                hi = max(lo, min(16, int(cfg.get("max_len", lo))))
            except (TypeError, ValueError):
                return {"ok": False, "error": T("rec_len_err")}
            total_est = sum(len(charset) ** L for L in range(lo, hi + 1))
            cands = RecoveryEngine.iter_bruteforce(charset, lo, hi)

        with self._lock:
            self._rec_cancel.clear()
            self._rec_pause.clear()
            self._rec_state = {
                "running": True, "paused": False, "done": 0, "total": int(total_est),
                "rate": 0.0, "elapsed": 0.0, "eta": -1.0, "current": "",
                "found": None, "finished": False, "cancelled": False, "error": "", "path": path,
            }
            if cfg.get("bg_prio", True) and self._rec_prev_prio is None:
                self._rec_prev_prio = set_process_priority("below_normal")

        def _prog_cb(done, total, rate, elapsed, cur_pw):
            eta_val = ((total - done) / rate) if (total and rate and rate > 0 and total > done) else -1.0
            with self._lock:
                self._rec_state.update({
                    "done": int(done), "total": int(total),
                    "rate": round(float(rate), 1), "elapsed": round(float(elapsed), 1),
                    "eta": round(float(eta_val), 1) if eta_val >= 0 else -1.0,
                    "current": str(cur_pw or ""),
                })

        def _run():
            try:
                found, done = RecoveryEngine.run_recovery(
                    verifier, cands, workers=workers, total_est=total_est,
                    cancel_event=self._rec_cancel, pause_event=self._rec_pause,
                    progress_cb=_prog_cb,
                )
                with self._lock:
                    self._rec_state["done"] = int(done)
                    self._rec_state["found"] = found
                    self._rec_state["cancelled"] = bool(found is None and self._rec_cancel.is_set())
                    self._rec_state["finished"] = True
                    self._rec_state["running"] = False
            except Exception as exc:
                with self._lock:
                    self._rec_state["error"] = str(exc) or type(exc).__name__
                    self._rec_state["finished"] = True
                    self._rec_state["running"] = False
            finally:
                with self._lock:
                    prev_prio = self._rec_prev_prio
                    self._rec_prev_prio = None
                if prev_prio is not None:
                    restore_process_priority(prev_prio)

        threading.Thread(target=_run, daemon=True).start()
        return {"ok": True}

    def recovery_pause(self) -> dict:
        if self._rec_pause.is_set():
            self._rec_pause.clear()
            paused = False
        else:
            self._rec_pause.set()
            paused = True
        with self._lock:
            self._rec_state["paused"] = paused
        return {"ok": True, "paused": paused}

    def recovery_stop(self) -> dict:
        self._rec_cancel.set()
        self._rec_pause.clear()
        return {"ok": True}

    def recovery_poll(self) -> dict:
        with self._lock:
            return dict(self._rec_state)

    def recovery_salvage(self, path: str, dest_dir: str) -> dict:
        if not path or not Path(path).is_file():
            return {"ok": False, "error": "Target file not found"}

        def _work(_prog, _cancel):
            cnt, recs = RecoveryEngine.salvage_file(path, dest_dir)
            return {"count": cnt, "items": recs, "dest": str(dest_dir)}

        tid = self._spawn_task(T("rec_salvage_btn"), _work)
        return {"ok": True, "task_id": tid}

    def recovery_repair(self, path: str, password: str, out_path: str = "") -> dict:
        if not path or not Path(path).is_file():
            return {"ok": False, "error": "Target file not found"}
        if not password:
            return {"ok": False, "error": T("pw_empty")}

        def _work(prog, cancel):
            return repair_vault(path, password, out_path=out_path or None, prog=prog, cancel=cancel)

        tid = self._spawn_task(T("rec_repair_btn"), _work)
        return {"ok": True, "task_id": tid}

    # ---- IPC Events ---------------------------------------------------------
    def _queue_ipc_event(self, action: str, paths: list[str]) -> None:
        with self._lock:
            self._ipc_events.append({"action": action, "paths": [str(p) for p in paths]})

    def poll_ipc_events(self) -> dict:
        with self._lock:
            evts = list(self._ipc_events)
            self._ipc_events.clear()
        return {"events": evts}

    def _shutdown(self) -> None:
        self._autolock_stop.set()
        self._rec_cancel.set()
        self.p2p_stop_send()
        self.p2p_lan_stop()
        with self._lock:
            self._p2p_recv_cancel.set()
            tasks = list(self._tasks.values())
            self._rec_state["found"] = ""
            fs_saved = self._fs_windows.pop("main", None)
        for ts in tasks:
            ts.cancel.set()
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            with self._lock:
                busy = any(sess.is_mutating for sess in self._sessions.values())
            if not busy:
                break
            time.sleep(0.05)
        with self._lock:
            sids = list(self._sessions.keys())
        self._close_media_windows(None)
        if fs_saved is not None and self._app.window is not None:
            try:
                if fs_saved.get("fallback"):
                    self._app.window.toggle_fullscreen()
                else:
                    _win32_exit_fullscreen(fs_saved)
            except Exception:
                pass
        for sid in sids:
            self._close_session_internal(sid, force=True)
        self._flush_clipboard_clear()
