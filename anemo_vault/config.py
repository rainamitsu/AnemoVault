"""Platform detection, dependency probes, constants, and Settings management."""
from __future__ import annotations

import ctypes
import json
import os
import secrets
import shutil
import sys
import threading
from pathlib import Path

from .i18n import CUR, LANGS, detect_lang, norm_path_str

APP_VER = "AnemoVault v0.7"
GITHUB_RELEASES_URL = "https://github.com/rainamitsu/AnemoVault/releases"
DONATION_URL = ""         # Optional HTTPS sponsorship/donation URL
WEBVIEW2_DOWNLOAD_URL = "https://developer.microsoft.com/en-us/microsoft-edge/webview2/"
CREATE_NO_WINDOW = 0x08000000 if sys.platform.startswith("win") else 0


def _suppress_console_if_standalone():
    """Uygulama Windows'ta kendi basina bir konsol olusturduysa (or. cift tiklama) konsolu gizle ve serbest birak."""
    if not sys.platform.startswith("win"):
        return
    if any(a in sys.argv for a in ("--selftest", "--help", "-h")) or len(sys.argv) > 1:
        return
    try:
        k32 = ctypes.windll.kernel32
        u32 = ctypes.windll.user32
        k32.GetConsoleWindow.restype = ctypes.c_void_p
        k32.GetConsoleProcessList.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32]
        k32.GetConsoleProcessList.restype = ctypes.c_uint32
        u32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u32.ShowWindow.restype = ctypes.c_int
        hwnd = k32.GetConsoleWindow()
        if not hwnd:
            return
        pids = (ctypes.c_uint32 * 4)()
        cnt = k32.GetConsoleProcessList(pids, 4)
        if cnt == 1:
            u32.ShowWindow(hwnd, 0)
            k32.FreeConsole()
            for stream_name in ("stdout", "stderr", "stdin"):
                try:
                    mode = "r" if stream_name == "stdin" else "w"
                    setattr(sys, stream_name, open(os.devnull, mode, encoding="utf-8"))
                except Exception:
                    pass
    except Exception:
        pass


def hex_to_colorref(hex_str: str) -> int:
    """Convert '#RRGGBB' hex color to Windows 0x00BBGGRR COLORREF integer."""
    try:
        h = (hex_str or "#000000").lstrip("#")
        if len(h) == 6:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            return (b << 16) | (g << 8) | r
    except ValueError:
        pass
    return 0


# ---------------------------------------------------------------------------
# Harici arac bulma (konsol acmadan)
# ---------------------------------------------------------------------------
def locate_tool(exe_names, win_paths=()):
    # Check bundled bin/ directory first (PyInstaller --onefile / source tree)
    base_dirs = []
    if getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None):
        base_dirs.append(Path(sys._MEIPASS) / "bin")
    base_dirs.append(Path(__file__).resolve().parent / "bin")
    for bd in base_dirs:
        if bd.is_dir():
            for name in exe_names:
                p = bd / name
                if p.is_file():
                    return str(p)
    for name in exe_names:
        found = shutil.which(name)
        if found:
            return found
    if sys.platform.startswith("win"):
        for wp in win_paths:
            for var in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
                base = os.environ.get(var)
                if base:
                    p = Path(base) / wp
                    if p.is_file():
                        return str(p)
    return None


def is_bundled_tool(path: str | None) -> bool:
    if not path:
        return False
    try:
        rp = Path(path).resolve()
        if getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None):
            meipass_bin = (Path(sys._MEIPASS) / "bin").resolve()
            if meipass_bin in rp.parents:
                return True
        local_bin = (Path(__file__).resolve().parent / "bin").resolve()
        if local_bin in rp.parents:
            return True
    except OSError:
        pass
    return False


def locate_unrar():
    return locate_tool(("unrar", "UnRAR.exe", "rar"), ("WinRAR\\UnRAR.exe", "WinRAR\\Rar.exe"))


def locate_7z():
    return locate_tool(("7z", "7z.exe", "7za", "7zr", "7zr.exe"), ("7-Zip\\7z.exe",))


if sys.platform.startswith("win"):
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


try:
    from PIL import Image, ImageOps
    HAS_PIL = True
    _RS = getattr(Image, "Resampling", Image)
    RES_BEST = _RS.LANCZOS
except ImportError:
    Image = ImageOps = None
    HAS_PIL = False
    RES_BEST = None

try:
    import webview as _webview
    HAS_WEBVIEW = True
except ImportError:
    _webview = None
    HAS_WEBVIEW = False

try:
    import py7zr
    HAS_7Z = True
except ImportError:
    py7zr = None
    HAS_7Z = False

try:
    import pyzipper
    HAS_PYZIPPER = True
except ImportError:
    pyzipper = None
    HAS_PYZIPPER = False

try:
    import rarfile
    _unrar = locate_unrar()
    if _unrar:
        rarfile.UNRAR_TOOL = _unrar
    HAS_RARFILE = True
except ImportError:
    rarfile = None
    HAS_RARFILE = False

try:
    import pypdfium2 as pdfium
    HAS_PDF = True
except ImportError:
    pdfium = None
    HAS_PDF = False


SETTINGS_NAME = "anemo_vault_settings.json"
THEMES = {
    "dark": {
        "bg": "#09090b", "panel": "#111113", "card": "#17171a", "field": "#0d0d0f",
        "border": "#27272a", "hover": "#202024",
        "fg": "#f4f4f5", "dim": "#8f8f96", "sel": "#27272c",
        "accent": "#f4f4f5", "accent_fg": "#09090b", "accent_hover": "#ffffff", "accent_press": "#d4d4d8",
        "red": "#e05d5d", "yellow": "#d9a54c", "green": "#4eb883", "is_dark": True, "media_bg": "#050506",
    },
    "light": {
        "bg": "#f5f5f5", "panel": "#ffffff", "card": "#ffffff", "field": "#fafafa",
        "border": "#d4d4d8", "hover": "#ececef",
        "fg": "#111113", "dim": "#5c5c63", "sel": "#e4e4e7",
        "accent": "#18181b", "accent_fg": "#ffffff", "accent_hover": "#27272a", "accent_press": "#09090b",
        "red": "#c83737", "yellow": "#a66f19", "green": "#247a4d", "is_dark": False, "media_bg": "#ffffff",
    },
    "hacker": {
        "bg": "#050705", "panel": "#0b100c", "card": "#0f1611", "field": "#131c15",
        "border": "#1b3b24", "hover": "#163520",
        "fg": "#00ff66", "dim": "#28a75b", "sel": "#0f4d2a",
        "accent": "#0e4725", "accent_fg": "#00ff66", "accent_hover": "#176636", "accent_press": "#093019",
        "red": "#ff4040", "yellow": "#ffd633", "green": "#00ff66", "is_dark": True, "media_bg": "#050705",
    },
    "sakura": {
        "bg": "#211017", "panel": "#2d1620", "card": "#361b27", "field": "#422130",
        "border": "#613046", "hover": "#4d2638",
        "fg": "#ffe0ec", "dim": "#d99ab5", "sel": "#6e2c49",
        "accent": "#9e305f", "accent_fg": "#fff0f6", "accent_hover": "#bd3d74", "accent_press": "#782247",
        "red": "#ff6b8b", "yellow": "#ffe082", "green": "#80e8b6", "is_dark": True, "media_bg": "#211017",
    },
    "lunar": {
        "bg": "#0e0918", "panel": "#160f26", "card": "#1d1432", "field": "#120c20",
        "border": "#38265c", "hover": "#271b42",
        "fg": "#f2ebff", "dim": "#a996cc", "sel": "#3a2366",
        "accent": "#9d6bff", "accent_fg": "#ffffff", "accent_hover": "#b38aff", "accent_press": "#7b46e6",
        "red": "#ff6b8a", "yellow": "#f5d07a", "green": "#6be6b3", "is_dark": True, "media_bg": "#090512",
    },
    "bozkir": {
        "bg": "#120f0c", "panel": "#1b1611", "card": "#241d16", "field": "#16120e",
        "border": "#45382a", "hover": "#2f261d",
        "fg": "#f5ede0", "dim": "#b5a38d", "sel": "#223c42",
        "accent": "#2bb5a8", "accent_fg": "#0b1414", "accent_hover": "#3fd0c2", "accent_press": "#1e8f84",
        "red": "#e86a5e", "yellow": "#e6b450", "green": "#5cc98f", "is_dark": True, "media_bg": "#0c0a08",
    },
}

SPECIAL_LIGHT_THEMES = {
    "hacker": {
        "bg": "#eef5ef", "panel": "#f6fbf7", "card": "#ffffff", "field": "#f0f7f1",
        "border": "#b9d4bf", "hover": "#e0eee2",
        "fg": "#0b2e16", "dim": "#366945", "sel": "#cdebd3",
        "accent": "#0e7a34", "accent_fg": "#ffffff", "accent_hover": "#0a5e27", "accent_press": "#084a1f",
        "red": "#c82d2d", "yellow": "#9a6c0a", "green": "#0e7a34", "is_dark": False, "media_bg": "#f6fbf7",
    },
    "sakura": {
        "bg": "#fdf2f6", "panel": "#fff8fb", "card": "#ffffff", "field": "#fcf0f5",
        "border": "#e8c4d4", "hover": "#f8e2eb",
        "fg": "#381524", "dim": "#7d4a60", "sel": "#f7d6e4",
        "accent": "#b83268", "accent_fg": "#ffffff", "accent_hover": "#9c2656", "accent_press": "#801e46",
        "red": "#c93052", "yellow": "#9c6d14", "green": "#1d7a55", "is_dark": False, "media_bg": "#fff8fb",
    },
    "lunar": {
        "bg": "#f3effa", "panel": "#faf8ff", "card": "#ffffff", "field": "#f2edfa",
        "border": "#d2c3eb", "hover": "#e7ddf7",
        "fg": "#21123d", "dim": "#5f4b82", "sel": "#dfd2f7",
        "accent": "#6d3fd1", "accent_fg": "#ffffff", "accent_hover": "#592eb5", "accent_press": "#482296",
        "red": "#c93657", "yellow": "#9c7018", "green": "#1e7a58", "is_dark": False, "media_bg": "#faf8ff",
    },
    "bozkir": {
        "bg": "#f5efe6", "panel": "#fbf8f2", "card": "#ffffff", "field": "#f4ede2",
        "border": "#d8cbb8", "hover": "#eae0d1",
        "fg": "#261c12", "dim": "#6e5c48", "sel": "#d3eae7",
        "accent": "#167a72", "accent_fg": "#ffffff", "accent_hover": "#11615a", "accent_press": "#0d4a45",
        "red": "#b83b30", "yellow": "#9c6b12", "green": "#1f784c", "is_dark": False, "media_bg": "#fbf8f2",
    },
}


def _clamp_scale_pct(pct):
    try:
        v = int(pct)
    except (TypeError, ValueError):
        v = 100
    v = max(75, min(175, v))
    CUR["scale"] = v / 100.0

def _apply_theme_cur(name):
    CUR["theme"] = name if name in THEMES else "dark"

MIN_LOG_N, RECOMMENDED_MIN_LOG_N, LOG_N, MAX_LOG_N = 10, 17, 17, 18
CHUNK = 1 << 20
NONCE_LEN, TAG_LEN = 12, 16
REC = 4 + NONCE_LEN + CHUNK + TAG_LEN
IMAGE_EXT = {"png", "jpg", "jpeg", "jfif", "webp", "avif", "gif", "bmp", "tif", "tiff", "ico"}
AUDIO_EXT = {"mp3", "wav", "ogg", "oga", "opus", "flac", "aac", "m4a", "wma", "mid", "midi"}
VIDEO_EXT = {"mp4", "mkv", "mov", "webm", "avi", "wmv", "flv", "m4v", "mpg", "mpeg", "3gp", "ts", "ogv"}
PDF_EXT = {"pdf"}
TEXT_EXT = {"txt", "md", "log", "json", "csv", "xml", "yaml", "yml", "ini", "cfg", "py", "js", "html", "htm", "css",
            "c", "cpp", "h", "java", "rs", "go", "sh", "bat", "srt", "vtt", "tsv"}
ARCHIVE_EXT = {".zip", ".7z", ".rar"}
VAULT_EXT = ".avlt"
INCOMPRESSIBLE_EXT = {
    ".jpg", ".jpeg", ".jfif", ".png", ".webp", ".avif", ".gif", ".heic",
    ".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi",
    ".mp3", ".aac", ".m4a", ".ogg", ".oga", ".opus", ".flac",
    ".zip", ".7z", ".rar", ".gz", ".bz2", ".xz", ".zst", ".br",
    ".pdf", ".docx", ".xlsx", ".pptx", ".apk", ".woff2",
}
MAX_TEXT, MAX_PIXELS = 5 * 1024 * 1024, 60_000_000
_WIN_RESERVED = ({"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(10)} | {f"LPT{i}" for i in range(10)})
COMMON_PW = {
    "password", "123456", "12345678", "qwerty", "111111", "abc123", "123456789", "iloveyou", "admin", "1234", "12345",
    "1234567", "1234567890", "000000", "00000000", "11111111", "123123", "654321", "987654321",
    "password1", "password123", "passw0rd", "p@ssword", "p@ssw0rd", "pass123", "pass1234",
    "qwerty123", "qwertyuiop", "asdfgh", "asdfghjkl", "zxcvbnm", "1q2w3e4r", "1qaz2wsx", "qazwsx",
    "admin123", "administrator", "root", "toor", "test", "test123", "guest", "user", "default",
    "letmein", "welcome", "welcome1", "monkey", "dragon", "master", "football", "baseball", "shadow",
    "sunshine", "princess", "starwars", "superman", "batman", "trustno1", "lovely", "freedom",
    "whatever", "secret", "secret123", "changeme", "login", "access", "anemovault", "vault",
    "sifre", "sifre123", "parola", "parola123", "123456a", "a123456", "abcd1234", "abcdef",
}


class Settings:
    @staticmethod
    def _dir_writable(d: Path) -> bool:
        try:
            probe = d / f".av_wtest_{secrets.token_hex(4)}"
            probe.write_text("", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return True
        except OSError:
            return False

    @staticmethod
    def _dedup_paths(items, limit: int | None = None) -> list[str]:
        seen: set[str] = set()
        clean: list[str] = []
        if not isinstance(items, (list, tuple)):
            return clean
        for x in items:
            if not x:
                continue
            nx = norm_path_str(x)
            low = nx.lower()
            if low not in seen:
                seen.add(low)
                clean.append(nx)
                if limit is not None and len(clean) >= limit:
                    break
        return clean

    @staticmethod
    def _coerce_int(val, default: int, lo: int, hi: int) -> int:
        try:
            v = int(val)
        except (TypeError, ValueError):
            return default
        return max(lo, min(hi, v))

    def __init__(self, path: Path | str | None = None):
        self._lock = threading.RLock()
        self._fallback_path = Path.home() / ("." + SETTINGS_NAME)
        if path is not None:
            self.path = Path(path)
        else:
            is_frozen = getattr(sys, "frozen", False)
            here = Path(sys.executable).resolve().parent if is_frozen else Path(__file__).resolve().parent.parent
            cand = here / SETTINGS_NAME
            if is_frozen:
                self.path = cand if self._dir_writable(here) else self._fallback_path
            elif cand.exists():
                self.path = cand if self._dir_writable(here) else (self._fallback_path if self._fallback_path.exists() else cand)
            else:
                self.path = self._fallback_path
        self.data = {
            "language": None, "theme": "dark", "autolock": 15, "volume": 80,
            "repeat": 0, "recent": [], "track_recent": True, "sort_key": "name", "sort_rev": False, "dirs_first": True,
            "media_mode": "ram", "media_preload_enabled": True, "media_preload_count": 3,
            "bg_media_playback": True,
            "vault_thumb_cache": False, "compression_mode": "smart",
            "viewer_open_mode": "tab",
            "ui_scale": 100, "clipboard_clear_sec": 120,
            "view_mode": "list", "grid_size": "medium", "managed_vaults": [],
            "p2p_relay": "", "p2p_public_ep": "", "secure_delete_on_move": False,
            "panic_button_enabled": True, "panic_action": "lock_minimize",
            "main_accent": "", "special_theme_mode": "dark",
        }
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                self.data.update(loaded)
        except (OSError, ValueError):
            pass
        changed = False
        for legacy_k in ("license_key", "daemon_port"):
            if legacy_k in self.data:
                self.data.pop(legacy_k, None)
                changed = True
        if self.data.get("language") not in LANGS:
            self.data["language"] = detect_lang()
            changed = True
        if self.data.get("theme") not in THEMES:
            self.data["theme"] = "dark"
            changed = True
        if self.data.get("media_mode") not in ("ram", "disk"):
            self.data["media_mode"] = "ram"
            changed = True
        if self.data.get("viewer_open_mode") not in ("inline", "tab", "window"):
            self.data["viewer_open_mode"] = "tab"
            changed = True
        if self.data.get("compression_mode") not in ("off", "smart", "aggressive"):
            self.data["compression_mode"] = "smart"
            changed = True
        if self.data.get("view_mode") not in ("list", "grid"):
            self.data["view_mode"] = "list"
            changed = True
        if self.data.get("grid_size") not in ("small", "medium", "large", "xlarge"):
            self.data["grid_size"] = "medium"
            changed = True
        if self.data.get("panic_action") not in ("lock_minimize", "lock_exit", "lock_only"):
            self.data["panic_action"] = "lock_minimize"
            changed = True
        for k, d, lo, hi in (
            ("autolock", 15, 0, 1440),
            ("volume", 80, 0, 100),
            ("repeat", 0, 0, 2),
            ("media_preload_count", 3, 1, 12),
            ("ui_scale", 100, 75, 175),
            ("clipboard_clear_sec", 120, 0, 86400),
        ):
            coerced = self._coerce_int(self.data.get(k), d, lo, hi)
            if coerced != self.data.get(k):
                self.data[k] = coerced
                changed = True
        mp_flag = bool(self.data.get("media_preload_enabled", True))
        if mp_flag is not self.data.get("media_preload_enabled"):
            self.data["media_preload_enabled"] = mp_flag
            changed = True
        bg_flag = bool(self.data.get("bg_media_playback", True))
        if bg_flag is not self.data.get("bg_media_playback"):
            self.data["bg_media_playback"] = bg_flag
            changed = True
        vtc_flag = bool(self.data.get("vault_thumb_cache", False))
        if vtc_flag is not self.data.get("vault_thumb_cache"):
            self.data["vault_thumb_cache"] = vtc_flag
            changed = True
        tr_flag = bool(self.data.get("track_recent", True))
        if tr_flag is not self.data.get("track_recent"):
            self.data["track_recent"] = tr_flag
            changed = True
        pb_flag = bool(self.data.get("panic_button_enabled", True))
        if pb_flag is not self.data.get("panic_button_enabled"):
            self.data["panic_button_enabled"] = pb_flag
            changed = True
        if not tr_flag:
            if self.data.get("recent"):
                self.data["recent"] = []
                changed = True
        else:
            clean_r = self._dedup_paths(self.data.get("recent", []), limit=8)
            if clean_r != self.data.get("recent", []):
                self.data["recent"] = clean_r
                changed = True
        clean_m = self._dedup_paths(self.data.get("managed_vaults", []))
        if clean_m != self.data.get("managed_vaults", []):
            self.data["managed_vaults"] = clean_m
            changed = True
        if changed:
            self.save()
        CUR["lang"] = self.data["language"]
        _apply_theme_cur(self.data["theme"])
        _clamp_scale_pct(self.data.get("ui_scale", 100))

    def get(self, k, d=None):
        with self._lock:
            return self.data.get(k, d)

    def set(self, k, v):
        with self._lock:
            self.data[k] = v
            self.save()

    def save(self):
        with self._lock:
            payload = json.dumps(self.data, ensure_ascii=False, indent=2)
            for target in (self.path, getattr(self, "_fallback_path", None)):
                if target is None:
                    continue
                tmp = target.with_name(f".{target.name}.{secrets.token_hex(4)}.tmp")
                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if os.name == "posix":
                        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                        with os.fdopen(fd, "w", encoding="utf-8") as f:
                            f.write(payload)
                        try:
                            os.chmod(tmp, 0o600)
                        except OSError:
                            pass
                    else:
                        tmp.write_text(payload, encoding="utf-8")
                    os.replace(tmp, target)
                    if target != self.path:
                        self.path = target
                    return
                except OSError:
                    try:
                        tmp.unlink(missing_ok=True)
                    except OSError:
                        pass

    def add_recent(self, p):
        with self._lock:
            if not self.data.get("track_recent", True):
                return
            np = norm_path_str(p)
            r = [x for x in self.data.get("recent", []) if norm_path_str(x).lower() != np.lower()]
            self.set("recent", ([np] + r)[:8])

    def clear_recent(self):
        self.set("recent", [])

    def add_managed_vault(self, p):
        with self._lock:
            np = norm_path_str(p)
            lst = list(self.data.get("managed_vaults", []))
            if not any(norm_path_str(x).lower() == np.lower() for x in lst):
                lst.append(np)
                self.set("managed_vaults", lst)
                return True
            return False

    def remove_managed_vault(self, p):
        with self._lock:
            np = norm_path_str(p)
            lst = [x for x in self.data.get("managed_vaults", []) if norm_path_str(x).lower() != np.lower()]
            self.set("managed_vaults", lst)


def get_memory_status():
    """Returns (total_bytes, avail_bytes, load_pct) or (0, 0, 0) on failure."""
    if sys.platform.startswith("win"):
        try:
            class _MEM(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            m = _MEM()
            m.dwLength = ctypes.sizeof(m)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return int(m.ullTotalPhys), int(m.ullAvailPhys), int(m.dwMemoryLoad)
        except Exception:
            pass
    try:
        info = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1]) * 1024
        tot = info.get("MemTotal", 0)
        avail = info.get("MemAvailable", info.get("MemFree", 0))
        pct = int(round((tot - avail) * 100 / tot)) if tot else 0
        return tot, avail, pct
    except OSError:
        return 0, 0, 0


def read_license_texts() -> dict[str, str]:
    """Read bundled LICENSE, THIRD_PARTY_LICENSES.md, and THIRD_PARTY_NOTICES.txt."""
    roots: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.append(Path(meipass))
    roots.append(Path(__file__).resolve().parent.parent)
    roots.append(Path.cwd())

    def _find(name: str, fallback: str) -> str:
        for base in roots:
            p = base / name
            if p.is_file():
                try:
                    return p.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    pass
        return fallback

    return {
        "license": _find(
            "LICENSE",
            "PolyForm Noncommercial License 1.0.0\n"
            "https://polyformproject.org/licenses/noncommercial/1.0.0\n"
            "Required Notice: Copyright (c) 2026 rainamitsu (https://github.com/rainamitsu/AnemoVault)\n",
        ),
        "third_party": _find(
            "THIRD_PARTY_LICENSES.md",
            "Third-party license notices are available at https://github.com/rainamitsu/AnemoVault/blob/main/THIRD_PARTY_LICENSES.md\n",
        ),
        "third_party_notices": _find("THIRD_PARTY_NOTICES.txt", ""),
    }
