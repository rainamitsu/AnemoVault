"""Windows Explorer context menu integration, single-instance IPC & OLE drag."""
from __future__ import annotations

import ctypes
import hmac
import json
import os
import secrets
import socket
import struct
import sys
import threading
from pathlib import Path

from .exceptions import VaultError
from .i18n import T

def _recv_exact(sock, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Connection closed")
        buf.extend(chunk)
    return bytes(buf)

# ============================================================================
def _pythonw_executable():
    exe = Path(sys.executable)
    if sys.platform.startswith("win") and exe.name.lower() == "python.exe":
        pw = exe.with_name("pythonw.exe")
        if pw.is_file():
            return str(pw)
    return str(exe)


def is_context_menu_registered():
    if not sys.platform.startswith("win"):
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\*\shell\AnemoVault"):
            return True
    except OSError:
        return False


def register_context_menu():
    if not sys.platform.startswith("win"):
        raise VaultError("Windows Context Menu is only supported on Windows.")
    import winreg
    is_frozen = getattr(sys, "frozen", False)
    if is_frozen:
        exe = str(Path(sys.executable).resolve())
        icon_val = f'"{exe}",0'
        cmd_prefix = f'"{exe}"'
    else:
        pyw = _pythonw_executable()
        pkg_root = Path(__file__).resolve().parent.parent
        runner = pkg_root / "run.py"
        icon_val = f'"{pyw}",0'
        cmd_prefix = f'"{pyw}" "{runner}"' if runner.is_file() else f'"{pyw}" -m anemo_vault'
    targets = [r"Software\Classes\*\shell\AnemoVault", r"Software\Classes\Directory\shell\AnemoVault"]
    cmds = [
        ("00_Open", T("open"), "--ctx-open"),
        ("01_AddToVault", T("ctx_add_title"), "--ctx-add"),
        ("02_NewVault", T("ctx_new_title"), "--ctx-new"),
        ("03_Sha256", T("ctx_hash_title"), "--ctx-hash"),
    ]
    for base in targets:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base) as k:
            winreg.SetValueEx(k, "MUIVerb", 0, winreg.REG_SZ, "AnemoVault")
            winreg.SetValueEx(k, "SubCommands", 0, winreg.REG_SZ, "")
            winreg.SetValueEx(k, "Icon", 0, winreg.REG_SZ, icon_val)
        for sub_id, label, flag in cmds:
            if "Directory" in base and flag in ("--ctx-hash", "--ctx-open"):
                continue
            sub_path = f"{base}\\shell\\{sub_id}"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, sub_path) as sk:
                winreg.SetValueEx(sk, "", 0, winreg.REG_SZ, label)
                winreg.SetValueEx(sk, "MUIVerb", 0, winreg.REG_SZ, label)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{sub_path}\\command") as ck:
                winreg.SetValueEx(ck, "", 0, winreg.REG_SZ, f'{cmd_prefix} {flag} -- "%1"')


def unregister_context_menu():
    if not sys.platform.startswith("win"):
        return
    import winreg

    def _del_tree(root, sub):
        try:
            with winreg.OpenKey(root, sub, 0, winreg.KEY_ALL_ACCESS) as k:
                while True:
                    try:
                        child = winreg.EnumKey(k, 0)
                        _del_tree(root, f"{sub}\\{child}")
                    except OSError:
                        break
            winreg.DeleteKey(root, sub)
        except OSError:
            pass

    _del_tree(winreg.HKEY_CURRENT_USER, r"Software\Classes\*\shell\AnemoVault")
    _del_tree(winreg.HKEY_CURRENT_USER, r"Software\Classes\Directory\shell\AnemoVault")


def _win32_ipc_k32():
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    k32.WaitForSingleObject.restype = ctypes.c_uint32
    k32.ReleaseMutex.argtypes = [ctypes.c_void_p]
    k32.ReleaseMutex.restype = ctypes.c_int
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.CloseHandle.restype = ctypes.c_int
    return k32


class IPCManager:
    """Sag tik ile birden fazla dosya secildiginde tum argumanlari tek pencerede birlestiren yerel IPC."""
    INFO_PATH = Path.home() / ".anemo_vault_ipc.json"

    def __init__(self, on_message=None):
        self.on_message = on_message
        self.token = secrets.token_hex(16)
        self.srv = None
        self.port = 0
        self._stop = threading.Event()

    @classmethod
    def _acquire_mutex(cls):
        if sys.platform.startswith("win"):
            try:
                k32 = _win32_ipc_k32()
                m = k32.CreateMutexW(None, False, "Local\\AnemoVault_CTX_IPC_Mutex")
                if not m:
                    return None
                rc = k32.WaitForSingleObject(m, 3000)
                if rc not in (0, 0x00000080):  # WAIT_OBJECT_0 / WAIT_ABANDONED
                    k32.CloseHandle(m)
                    return None
                return m
            except Exception:
                return None
        try:
            import fcntl
            lock_p = cls.INFO_PATH.with_suffix(".lock")
            lock_p.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(lock_p, os.O_CREAT | os.O_RDWR, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
            except Exception:
                os.close(fd)
                return None
            return fd
        except Exception:
            return None

    @staticmethod
    def _release_mutex(m):
        if m is None:
            return
        if sys.platform.startswith("win"):
            try:
                k32 = _win32_ipc_k32()
                k32.ReleaseMutex(m)
                k32.CloseHandle(m)
            except Exception:
                pass
            return
        try:
            import fcntl
            try:
                fcntl.flock(m, fcntl.LOCK_UN)
            finally:
                os.close(m)
        except Exception:
            pass

    @classmethod
    def try_send_to_existing(cls, action: str, paths: list[str]) -> bool:
        m = cls._acquire_mutex()
        try:
            if not cls.INFO_PATH.is_file():
                return False
            data = json.loads(cls.INFO_PATH.read_text(encoding="utf-8"))
            port = int(data.get("port", 0))
            tok = str(data.get("token", ""))
            if not port or not tok:
                return False
            with socket.create_connection(("127.0.0.1", port), timeout=1.0) as s:
                msg = json.dumps({"token": tok, "action": action, "paths": paths}, ensure_ascii=False).encode("utf-8")
                s.sendall(struct.pack(">I", len(msg)) + msg)
                ack = s.recv(2)
                return ack == b"OK"
        except Exception:
            return False
        finally:
            cls._release_mutex(m)

    def start_server(self):
        m = self._acquire_mutex()
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("127.0.0.1", 0))
            srv.listen(16)
            srv.settimeout(0.4)
            self.srv = srv
            self.port = srv.getsockname()[1]
            payload = json.dumps({"port": self.port, "token": self.token, "pid": os.getpid()})
            tmp_p = self.INFO_PATH.with_name(f"{self.INFO_PATH.name}.{secrets.token_hex(4)}.tmp")
            if not sys.platform.startswith("win"):
                fd = os.open(tmp_p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                try:
                    os.fchmod(fd, 0o600)
                except (AttributeError, OSError):
                    pass
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(payload)
            else:
                tmp_p.write_text(payload, encoding="utf-8")
            os.replace(tmp_p, self.INFO_PATH)
            threading.Thread(target=self._loop, daemon=True).start()
        finally:
            self._release_mutex(m)

    def _loop(self):
        while not self._stop.is_set() and self.srv is not None:
            try:
                conn, _ = self.srv.accept()
                threading.Thread(target=self._handle, args=(conn,), daemon=True).start()
            except socket.timeout:
                continue
            except OSError:
                break

    def _handle(self, conn: socket.socket):
        try:
            conn.settimeout(2.0)
            (n,) = struct.unpack(">I", _recv_exact(conn, 4))
            if n > 1024 * 1024:
                return
            obj = json.loads(_recv_exact(conn, n).decode("utf-8"))
            if not hmac.compare_digest(str(obj.get("token", "")), self.token):
                return
            conn.sendall(b"OK")
            if self.on_message:
                self.on_message(obj.get("action"), obj.get("paths", []))
        except Exception:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def stop(self):
        self._stop.set()
        if self.srv is not None:
            try:
                self.srv.close()
            except OSError:
                pass
            self.srv = None
        try:
            if self.INFO_PATH.is_file():
                d = json.loads(self.INFO_PATH.read_text(encoding="utf-8"))
                if d.get("token") == self.token:
                    self.INFO_PATH.unlink(missing_ok=True)
        except Exception:
            pass
