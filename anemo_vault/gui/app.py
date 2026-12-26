"""Main AnemoVault desktop application powered by embedded WebView (pywebview)."""
from __future__ import annotations

import ctypes
import inspect
import json
import logging
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

from ..config import APP_VER, SPECIAL_LIGHT_THEMES, THEMES, WEBVIEW2_DOWNLOAD_URL, Settings
from ..i18n import CUR
from ..os_integration import IPCManager
from .api import VaultApi
from .server import LocalWebServer
from .theme import apply_titlebar_theme_hwnd, set_scale_global, set_theme_globals


def _shred_dir(path_str: str | Path) -> None:
    """Fast, non-stalling wipe for ephemeral browser/WebView2 profile directories."""
    p = Path(path_str)
    if not p.exists():
        return
    zero_buf = memoryview(b"\x00" * (256 * 1024))
    max_wipe = 16 * 1024 * 1024
    try:
        for dp, _dn, fn in os.walk(p, topdown=False):
            for name in fn:
                fp = Path(dp) / name
                try:
                    if fp.is_symlink():
                        fp.unlink(missing_ok=True)
                        continue
                    st = fp.stat()
                    if 0 < st.st_size <= max_wipe:
                        try:
                            with open(fp, "r+b", buffering=0) as f:
                                left = st.st_size
                                while left > 0:
                                    n = min(left, len(zero_buf))
                                    f.write(zero_buf[:n])
                                    left -= n
                                f.truncate(0)
                        except OSError:
                            pass
                    fp.unlink(missing_ok=True)
                except OSError:
                    pass
            try:
                Path(dp).rmdir()
            except OSError:
                pass
    except OSError:
        pass
    if p.exists():
        shutil.rmtree(p, ignore_errors=True)


def _appdata_base_dir() -> Path | None:
    if sys.platform.startswith("win"):
        local = os.environ.get("LOCALAPPDATA")
        if local:
            return Path(local) / "AnemoVault"
        return None
    return Path.home() / ".anemovault"


def _startup_log_path() -> Path:
    base = _appdata_base_dir()
    if base is not None:
        try:
            base.mkdir(parents=True, exist_ok=True)
            return base / "startup.log"
        except OSError:
            pass
    return Path(tempfile.gettempdir()) / "anemovault_startup.log"


def _write_startup_log(line: str) -> None:
    try:
        lp = _startup_log_path()
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        with lp.open("a", encoding="utf-8", errors="replace") as f:
            f.write(f"[{ts}] {line}\n")
    except Exception:
        pass


def _win32_message_box(title: str, text: str, flags: int = 0x30) -> int:
    if not sys.platform.startswith("win"):
        return 0
    try:
        u32 = ctypes.windll.user32
        u32.MessageBoxW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
        u32.MessageBoxW.restype = ctypes.c_int
        return int(u32.MessageBoxW(None, text, title, flags))
    except Exception:
        return 0


def _detect_webview2_info() -> tuple[str | None, bool]:
    """Return (runtime_version_or_None, inprivate_allowed)."""
    if not sys.platform.startswith("win"):
        return None, True
    import winreg

    guids = (
        "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",  # Stable
        "{2CD8A007-E189-409D-A2C8-9AF4EF3C72AA}",  # Beta
        "{0D50BFEC-CD6A-4F9A-964C-C7416E3ACB10}",  # Dev
        "{65C35B14-6C1D-4122-AC46-7148CC9D6497}",  # Canary
    )
    ver: str | None = None
    for guid in guids:
        for hive, sub in (
            (winreg.HKEY_CURRENT_USER, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{guid}"),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{guid}"),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{guid}"),
        ):
            try:
                with winreg.OpenKey(hive, sub) as k:
                    pv, _ = winreg.QueryValueEx(k, "pv")
                    pv_s = str(pv).strip()
                    if pv_s and pv_s != "0.0.0.0":
                        ver = pv_s
                        break
            except OSError:
                continue
        if ver:
            break

    inprivate_disabled = False
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, r"SOFTWARE\Policies\Microsoft\Edge") as k:
                val, _ = winreg.QueryValueEx(k, "InPrivateModeAvailability")
                if int(val) == 1:
                    inprivate_disabled = True
                    break
        except (OSError, ValueError, TypeError):
            continue

    major = 0
    if ver:
        try:
            major = int(ver.split(".", 1)[0])
        except ValueError:
            major = 0
    inprivate_allowed = (not inprivate_disabled) and (major >= 114)
    return ver, inprivate_allowed


def _find_webview2_exe(ver_hint: str | None = None) -> Path | None:
    """Locate an actual msedgewebview2.exe on disk (guards against ghost registry keys)."""
    if not sys.platform.startswith("win"):
        return None
    roots: list[Path] = []
    for var in ("ProgramFiles(x86)", "ProgramW6432", "ProgramFiles", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            p = Path(base) / "Microsoft" / "EdgeWebView" / "Application"
            if p.is_dir():
                roots.append(p)
    if ver_hint:
        for root in roots:
            cand = root / ver_hint / "msedgewebview2.exe"
            if cand.is_file():
                return cand
    best: tuple[tuple[int, ...], Path] | None = None
    for root in roots:
        try:
            for child in root.iterdir():
                if not child.is_dir() or not re.match(r"^\d+\.\d+", child.name):
                    continue
                exe = child / "msedgewebview2.exe"
                if not exe.is_file():
                    continue
                ver_t = tuple(int(x) for x in re.findall(r"\d+", child.name)[:4])
                if best is None or ver_t > best[0]:
                    best = (ver_t, exe)
        except OSError:
            continue
    return best[1] if best is not None else None


def _locate_app_browser() -> tuple[str, str] | None:
    """Locate an installed Chromium-family browser (preferred for --app mode) or Firefox."""
    chromium_bins: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
        (("chrome", "chrome.exe"), (r"Google\Chrome\Application\chrome.exe",)),
        (("brave", "brave.exe"), (r"BraveSoftware\Brave-Browser\Application\brave.exe",)),
        (("msedge", "msedge.exe"), (r"Microsoft\Edge\Application\msedge.exe",)),
        (("vivaldi", "vivaldi.exe"), (r"Vivaldi\Application\vivaldi.exe",)),
        (("opera", "opera.exe"), (r"Programs\Opera\opera.exe", r"Opera\opera.exe", r"Programs\Opera GX\opera.exe")),
        (("chromium", "chromium.exe"), (r"Chromium\Application\chrome.exe",)),
    ]
    for names, rels in chromium_bins:
        for n in names:
            found = shutil.which(n)
            if found:
                return ("chromium", found)
        if sys.platform.startswith("win"):
            for rel in rels:
                for var in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
                    base = os.environ.get(var)
                    if base:
                        p = Path(base) / rel
                        if p.is_file():
                            return ("chromium", str(p))
    for n in ("firefox", "firefox.exe"):
        found = shutil.which(n)
        if found:
            return ("firefox", found)
    if sys.platform.startswith("win"):
        for var in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if base:
                p = Path(base) / r"Mozilla Firefox\firefox.exe"
                if p.is_file():
                    return ("firefox", str(p))
    return None


def _write_firefox_ephemeral_prefs(profile_dir: str | Path) -> None:
    """Write minimal ephemeral Firefox preferences to skip first-run prompts, disk cache, and proxy interference."""
    prefs = [
        'user_pref("browser.shell.checkDefaultBrowser", false);',
        'user_pref("browser.startup.homepage_override.mstone", "ignore");',
        'user_pref("datareporting.policy.dataSubmissionEnabled", false);',
        'user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);',
        'user_pref("browser.aboutwelcome.enabled", false);',
        'user_pref("trailhead.firstrun.didSeeAboutWelcome", true);',
        'user_pref("browser.cache.disk.enable", false);',
        'user_pref("browser.cache.memory.enable", true);',
        'user_pref("browser.sessionstore.resume_from_crash", false);',
        'user_pref("network.proxy.type", 0);',
    ]
    p = Path(profile_dir)
    p.mkdir(parents=True, exist_ok=True)
    (p / "user.js").write_text("\n".join(prefs) + "\n", encoding="utf-8")


def _build_browser_args(existing: str, software_render: bool) -> str:
    tokens = existing.split() if existing else []
    needed = ["--no-proxy-server"]
    if software_render:
        needed += ["--disable-gpu", "--disable-gpu-compositing"]
    for flag in needed:
        if flag not in tokens:
            tokens.append(flag)
    return " ".join(tokens)


class App:
    """Main pywebview desktop shell controller."""

    def __init__(
        self,
        initial_action=None,
        initial_paths=None,
        software_render: bool = False,
        debug_gui: bool = False,
        browser_mode: bool = False,
    ):
        self.settings = Settings()
        CUR["lang"] = self.settings.get("language", "en")
        set_scale_global(self.settings.get("ui_scale", 100))
        init_th = self.settings.get("theme", "dark")
        if init_th not in THEMES:
            init_th = "dark"
            self.settings.set("theme", "dark")
        set_theme_globals(init_th)

        self._software_render = bool(
            software_render or os.environ.get("ANEMOVAULT_SOFTWARE_RENDER") == "1"
        )
        self._debug_gui = bool(
            debug_gui or os.environ.get("ANEMOVAULT_DEBUG_GUI") == "1"
        )
        self._browser_mode = bool(
            browser_mode or os.environ.get("ANEMOVAULT_BROWSER_MODE") == "1"
        )
        self._browser_fallback_reason: str = ""
        self.window = None
        self._closing = False
        self._closed = False
        self._page_loaded = False
        self._wv_init_error = False
        self._fallback_to_browser = False
        self._wv_storage_dir: str | None = None
        self._wv_log_handler: logging.Handler | None = None
        self.api = VaultApi(self)
        self.server = LocalWebServer(lambda: self.api)
        self.ipc = IPCManager(on_message=self._on_ipc_message)

        if initial_action and initial_paths:
            self.api._queue_ipc_event(initial_action, initial_paths)

    def _on_ipc_message(self, action, paths):
        if action and paths:
            self.api._queue_ipc_event(action, paths)
            if self.window is not None:
                try:
                    self.window.restore()
                except Exception:
                    pass

    def get_hwnd(self) -> int | None:
        if not sys.platform.startswith("win") or self.window is None:
            return None
        try:
            native = getattr(self.window, "native", None)
            if native is not None and hasattr(native, "Handle"):
                return int(native.Handle.ToInt64())
        except Exception:
            pass
        try:
            from ctypes import wintypes

            u32 = ctypes.windll.user32
            u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
            u32.FindWindowW.restype = wintypes.HWND
            hwnd = u32.FindWindowW(None, APP_VER)
            return int(hwnd) if hwnd else None
        except Exception:
            return None

    @staticmethod
    def _cleanup_stale_wv_dirs(max_age_sec: float = 3600.0, exclude: str | Path | None = None) -> None:
        roots = [Path(tempfile.gettempdir())]
        app_base = _appdata_base_dir()
        if app_base is not None:
            roots.append(app_base)
        excl_res: Path | None = None
        if exclude is not None:
            try:
                excl_res = Path(exclude).resolve()
            except OSError:
                excl_res = Path(exclude)
        now = time.time()
        for root in roots:
            try:
                if not root.is_dir():
                    continue
                for pat in ("anemovault_wv2_*", "anemovault_brw_*"):
                    for entry in root.glob(pat):
                        if not entry.is_dir():
                            continue
                        try:
                            if excl_res is not None and entry.resolve() == excl_res:
                                continue
                            if now - entry.stat().st_mtime > max_age_sec:
                                _shred_dir(entry)
                        except OSError:
                            pass
            except Exception:
                pass

    def _create_ephemeral_dir(self, prefix: str) -> str:
        app_base = _appdata_base_dir()
        if app_base is not None:
            try:
                app_base.mkdir(parents=True, exist_ok=True)
                return tempfile.mkdtemp(prefix=prefix, dir=str(app_base))
            except OSError:
                pass
        return tempfile.mkdtemp(prefix=prefix)

    def _create_wv_storage_dir(self) -> str:
        return self._create_ephemeral_dir("anemovault_wv2_")

    def _show_error_dialog(self, title: str, message: str) -> None:
        _win32_message_box(title, message, 0x10)

    def _on_loaded(self):
        self._page_loaded = True
        _write_startup_log(f"page_loaded requests={self.server.request_count}")
        hwnd = self.get_hwnd()
        if hwnd:
            sm = self.settings.get("special_theme_mode", "dark")
            apply_titlebar_theme_hwnd(hwnd, self.settings.get("theme", "dark"), special_mode=sm)
        # Hook pywebview DOM drop events to capture real host file paths (pywebviewFullPath)
        try:
            from webview.dom import DOMEventHandler
            doc = self.window.dom.document

            def _on_drop(ev):
                try:
                    dt = ev.get("dataTransfer") or {}
                    files = dt.get("files") or []
                    paths = [f.get("pywebviewFullPath") for f in files if f.get("pywebviewFullPath")]
                    if paths and self.window is not None:
                        payload = json.dumps(paths, ensure_ascii=True)
                        self.window.evaluate_js(f"window.__avOnDrop && window.__avOnDrop({payload});")
                except Exception:
                    pass

            doc.events.drop += DOMEventHandler(_on_drop, True, True)
        except Exception:
            pass

    def _on_window_closing(self) -> None:
        """Strictly non-blocking handler for WinForms FormClosing (runs on UI thread)."""
        self._closing = True
        try:
            self.api._autolock_stop.set()
            self.api._rec_cancel.set()
            with self.api._lock:
                self.api._p2p_recv_cancel.set()
                tasks = list(self.api._tasks.values())
                has_media_wins = bool(self.api._media_windows)
            for ts in tasks:
                ts.cancel.set()
            if has_media_wins:
                threading.Thread(
                    target=self.api._close_media_windows, args=(None,), daemon=True
                ).start()
        except Exception:
            pass

    def _on_closing(self):
        if self._closed:
            return
        self._closed = True
        self._closing = True
        if self._wv_log_handler is not None:
            try:
                logging.getLogger("pywebview").removeHandler(self._wv_log_handler)
            except Exception:
                pass
            self._wv_log_handler = None
        try:
            self.api._shutdown()
        except Exception:
            pass
        try:
            self.server.stop()
        except Exception:
            pass
        try:
            self.ipc.stop()
        except Exception:
            pass
        wv_dir = self._wv_storage_dir
        self._wv_storage_dir = None
        if wv_dir:
            _shred_dir(wv_dir)

    def _run_browser_app_mode(self, url: str, reason: str = "webview2_missing") -> None:
        """Launch isolated, zero-trace Chromium --app (or Firefox private) fallback window."""
        self._browser_fallback_reason = reason
        self.window = None
        self.server.enable_http_api = True
        self.server.client_closed.clear()
        self.server.force_exit.clear()
        self.server.last_heartbeat = time.monotonic()
        self.server._has_seen_client = False
        self.server._sse_ever_connected = False
        self.server.last_sse_disconnect = 0.0
        profile_dir = self._create_ephemeral_dir("anemovault_brw_")
        threading.Thread(
            target=self._cleanup_stale_wv_dirs,
            kwargs={"exclude": profile_dir},
            daemon=True,
        ).start()
        proc: subprocess.Popen | None = None
        found = _locate_app_browser()
        try:
            if found is not None:
                kind, exe = found
                _write_startup_log(f"browser_fallback kind={kind} exe={Path(exe).name}")
                popen_env = None
                if kind == "chromium":
                    cmd = [
                        exe,
                        f"--app={url}",
                        f"--user-data-dir={profile_dir}",
                        "--no-first-run",
                        "--no-default-browser-check",
                        "--incognito",
                        "--disk-cache-size=1",
                        "--media-cache-size=1",
                        "--disable-sync",
                        "--disable-extensions",
                        "--no-proxy-server",
                        "--disable-background-networking",
                        "--disable-component-update",
                        "--window-size=1280,820",
                    ]
                    if self._software_render:
                        cmd += ["--disable-gpu", "--disable-gpu-compositing"]
                else:
                    _write_firefox_ephemeral_prefs(profile_dir)
                    cmd = [exe]
                    if sys.platform.startswith("win"):
                        cmd.append("-wait-for-browser")
                    cmd += [
                        "-no-remote",
                        "-profile",
                        profile_dir,
                        "-private-window",
                        url,
                    ]
                    popen_env = dict(os.environ, MOZ_NO_REMOTE="1")
                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=popen_env,
                )
            else:
                _write_startup_log("browser_fallback kind=system_default")
                if not webbrowser.open(url):
                    is_tr = CUR.get("lang") == "tr"
                    title = "AnemoVault — Tarayıcı Bulunamadı" if is_tr else "AnemoVault — No Browser Found"
                    msg = (
                        "Bu bilgisayarda WebView2 Runtime bozuk/eksik ve uyumlu bir tarayıcı (Chrome, Edge, Brave, Firefox) bulunamadı.\n\n"
                        f"Resmi WebView2 Runtime indirme sayfası:\n{WEBVIEW2_DOWNLOAD_URL}"
                        if is_tr
                        else
                        "WebView2 Runtime is missing/broken on this PC and no compatible browser (Chrome, Edge, Brave, Firefox) was found.\n\n"
                        f"Official WebView2 Runtime download:\n{WEBVIEW2_DOWNLOAD_URL}"
                    )
                    self._show_error_dialog(title, msg)
                    return

            started = time.monotonic()
            proc_seen_alive_after_client = False
            close_seen_at: float | None = None
            while not self._closed:
                time.sleep(0.35)
                now = time.monotonic()
                if self.server.force_exit.is_set():
                    _write_startup_log("browser_fallback_exit reason=force_exit")
                    break
                active_sse = self.server.active_sse_count
                has_client = self.server._has_seen_client
                last_hb = self.server.last_heartbeat

                if proc is not None:
                    rc = proc.poll()
                    if rc is None:
                        if has_client and (now - started) >= 3.0:
                            proc_seen_alive_after_client = True
                    else:
                        if not proc_seen_alive_after_client:
                            _write_startup_log(
                                f"browser_proc_detached_as_launcher rc={rc} elapsed={now - started:.2f}s seen={has_client}"
                            )
                            proc = None
                        elif active_sse == 0:
                            _write_startup_log("browser_fallback_exit reason=proc_exit")
                            break

                if self.server.client_closed.is_set() and active_sse == 0:
                    if close_seen_at is None:
                        close_seen_at = now
                    elif now - close_seen_at >= 2.5:
                        _write_startup_log("browser_fallback_exit reason=client_closed")
                        break
                else:
                    close_seen_at = None

                if has_client and active_sse == 0:
                    if self.server._sse_ever_connected:
                        if (now - self.server.last_sse_disconnect) > 8.0 and (now - last_hb) > 10.0:
                            _write_startup_log("browser_fallback_exit reason=sse_disconnect_timeout")
                            break
                    else:
                        if (now - last_hb) > 45.0:
                            _write_startup_log("browser_fallback_exit reason=heartbeat_timeout")
                            break

                if (not has_client) and (now - started) > 60.0:
                    _write_startup_log("browser_fallback_exit reason=no_initial_client")
                    break
        finally:
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=3.0)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
            self._on_closing()
            # Clean ephemeral browser profile (retry briefly for Windows file locks)
            for _ in range(6):
                _shred_dir(profile_dir)
                if not Path(profile_dir).exists():
                    break
                time.sleep(0.25)

    def run(self):
        is_tr = CUR.get("lang") == "tr"
        wv2_ver, inprivate_allowed = _detect_webview2_info()
        wv2_exe = _find_webview2_exe(wv2_ver) if sys.platform.startswith("win") else None
        os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = _build_browser_args(
            os.environ.get("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", ""),
            self._software_render,
        )

        url = self.server.start()
        _write_startup_log(f"local_server port={self.server.port}")
        try:
            try:
                self.ipc.start_server()
            except Exception:
                pass

            if self._browser_mode:
                _write_startup_log("start mode=browser_forced")
                self._run_browser_app_mode(url, reason="forced")
                return

            if sys.platform.startswith("win") and wv2_exe is None:
                _write_startup_log(
                    f"start wv2_reg={wv2_ver or 'none'} wv2_exe=missing -> auto browser fallback"
                )
                self._run_browser_app_mode(url, reason="webview2_missing")
                return

            import webview

            renderer = "unknown"
            if sys.platform.startswith("win"):
                try:
                    from webview.platforms import winforms as _wv_winforms
                    renderer = str(getattr(_wv_winforms, "renderer", "unknown"))
                except Exception:
                    renderer = "unknown"
                if wv2_exe is not None and wv2_ver and wv2_exe.parent.name != wv2_ver:
                    try:
                        webview.settings["WEBVIEW2_RUNTIME_PATH"] = str(wv2_exe.parent)
                    except Exception:
                        pass

            _write_startup_log(
                f"start ver={APP_VER} os={platform.platform()} py={sys.version.split()[0]} "
                f"frozen={bool(getattr(sys, 'frozen', False))} wv2={wv2_ver or 'none'} "
                f"wv2_exe={str(wv2_exe) if wv2_exe else 'n/a'} renderer={renderer} "
                f"inprivate_allowed={inprivate_allowed} software_render={self._software_render}"
            )

            if sys.platform.startswith("win") and renderer == "mshtml":
                _write_startup_log("renderer=mshtml -> auto browser fallback")
                self._run_browser_app_mode(url, reason="webview2_missing")
                return

            outer = self

            class _WebViewErrHandler(logging.Handler):
                def emit(self, record):
                    if record.levelno < logging.ERROR:
                        return
                    txt = self.format(record)
                    _write_startup_log(f"pywebview[{record.levelname}]: {txt}")
                    if "WebView2 initialization failed" in txt and not outer._wv_init_error:
                        outer._wv_init_error = True
                        outer._fallback_to_browser = True
                        _write_startup_log("runtime WebView2 init failed -> scheduling browser fallback")
                        win_ref = outer.window
                        if win_ref is not None:
                            def _destroy_dead():
                                try:
                                    win_ref.destroy()
                                except Exception:
                                    pass
                            threading.Thread(target=_destroy_dead, daemon=True).start()

            wv_logger = logging.getLogger("pywebview")
            self._wv_log_handler = _WebViewErrHandler()
            wv_logger.addHandler(self._wv_log_handler)

            theme_key = self.settings.get("theme", "dark")
            sm = self.settings.get("special_theme_mode", "dark")
            pal = SPECIAL_LIGHT_THEMES[theme_key] if (sm == "light" and theme_key in SPECIAL_LIGHT_THEMES) else THEMES.get(theme_key, THEMES["dark"])
            bg = pal["bg"]

            self.window = webview.create_window(
                APP_VER,
                url=url,
                js_api=self.api,
                width=1280,
                height=820,
                min_size=(900, 600),
                background_color=bg,
                text_select=True,
            )
            self.window.events.loaded += self._on_loaded
            self.window.events.closing += self._on_window_closing
            start_kwargs = {"debug": self._debug_gui}
            try:
                sig_params = inspect.signature(webview.start).parameters
                if "storage_path" in sig_params:
                    self._wv_storage_dir = self._create_wv_storage_dir()
                    start_kwargs["storage_path"] = self._wv_storage_dir
                    threading.Thread(
                        target=self._cleanup_stale_wv_dirs,
                        kwargs={"exclude": self._wv_storage_dir},
                        daemon=True,
                    ).start()
                if "private_mode" in sig_params:
                    # Only enable InPrivate when WebView2 >= 114 and not blocked by policy;
                    # otherwise rely on our isolated per-launch storage_path wiped on exit.
                    start_kwargs["private_mode"] = bool(inprivate_allowed)
            except (TypeError, ValueError, OSError) as exc:
                _write_startup_log(f"storage_setup_err: {exc}")

            _write_startup_log(
                f"webview_start private_mode={start_kwargs.get('private_mode')} "
                f"has_storage_path={'storage_path' in start_kwargs}"
            )

            def _load_watchdog():
                time.sleep(3.5)
                if self._closed or self._closing or self._page_loaded or self._wv_init_error:
                    return
                _write_startup_log(
                    f"watchdog_retry requests={self.server.request_count}"
                )
                if self.window is not None:
                    try:
                        self.window.load_url(url)
                    except Exception as exc:
                        _write_startup_log(f"watchdog_retry_err: {exc}")
                time.sleep(6.5)
                if self._closed or self._closing or self._page_loaded or self._wv_init_error:
                    return
                lp = _startup_log_path()
                _write_startup_log(
                    f"watchdog_timeout requests={self.server.request_count}"
                )
                title = "AnemoVault — Arayüz Yüklenemedi" if is_tr else "AnemoVault — UI Failed to Load"
                msg = (
                    f"Arayüz 10 saniye içinde yüklenemedi (yerel istek sayısı: {self.server.request_count}).\n\n"
                    f"Olası çözümler:\n"
                    f"• Antivirüs/güvenlik duvarının 127.0.0.1 yerel bağlantısını engellemediğinden emin olun.\n"
                    f"• --browser-mode veya --software-render parametresi ile başlatmayı deneyin.\n"
                    f"• Kayıt dosyası: {lp}"
                    if is_tr
                    else
                    f"The UI failed to load within 10 seconds (local requests: {self.server.request_count}).\n\n"
                    f"Troubleshooting:\n"
                    f"• Check if antivirus/firewall blocks local 127.0.0.1 connections.\n"
                    f"• Try launching with --browser-mode or --software-render.\n"
                    f"• Log file: {lp}"
                )
                self._show_error_dialog(title, msg)

            threading.Thread(target=_load_watchdog, daemon=True).start()
            webview.start(**start_kwargs)
            self.window = None

            if self._fallback_to_browser:
                # Re-open fresh state for isolated browser app mode on same launch
                try:
                    self.server.stop()
                except Exception:
                    pass
                prev_wv_dir = self._wv_storage_dir
                self._wv_storage_dir = None
                if prev_wv_dir:
                    _shred_dir(prev_wv_dir)
                self._closing = False
                self._closed = False
                self._fallback_to_browser = False
                if self._wv_log_handler is not None:
                    try:
                        wv_logger.removeHandler(self._wv_log_handler)
                    except Exception:
                        pass
                    self._wv_log_handler = None
                self.api = VaultApi(self)
                self.server = LocalWebServer(lambda: self.api, enable_http_api=True)
                url = self.server.start()
                self._run_browser_app_mode(url, reason="webview2_missing")
        finally:
            self._on_closing()
