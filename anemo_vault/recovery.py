"""Forgotten password & corrupted file recovery engine (.avlt, Polyglot, PNG LSB, ZIP, 7z, RAR)."""
from __future__ import annotations

import concurrent.futures
import ctypes
import hashlib
import hmac
import io
import itertools
import os
import re
import string
import struct
import subprocess
import sys
import threading
import time
import zipfile
import zlib
from pathlib import Path

from .config import (COMMON_PW, CREATE_NO_WINDOW, HAS_7Z, HAS_PIL,
                     HAS_RARFILE, NONCE_LEN, TAG_LEN,
                     get_memory_status, locate_7z, locate_unrar, py7zr, rarfile)
from .crypto import AESGCM, derive_key
from .exceptions import VaultError
from .i18n import T
from .vault_io import (HDR4_TOTAL, MAGIC_V4, TRAILER4_MAGIC,
                       TRAILER_FMT, TRAILER_SIZE, VAULT_KINDS, Vault,
                       _atomic_copy_slice, _detect_polyglot_footer, _extract_png_lsb_bytes,
                       _scan_needle_offsets, _unpack_v4_header_meta,
                       extract_vault_from_carrier, safe_name, safe_rel, unique_path)

# ---------------------------------------------------------------------------
MAX_SALVAGE_ENTRY = 64 * 1024 * 1024
_ZIP_CRC_TABLE = None


def set_process_priority(level: str = "below_normal"):
    """Lower OS scheduling priority so Alt-Tab and foreground apps stay responsive.

    Returns the previous Windows priority class (int) when changed, or None.
    """
    lvl = str(level or "below_normal").strip().lower()
    if lvl not in ("idle", "below_normal", "normal"):
        lvl = "below_normal"
    if sys.platform.startswith("win"):
        cls_map = {
            "idle": 0x00000040,          # IDLE_PRIORITY_CLASS
            "below_normal": 0x00004000,  # BELOW_NORMAL_PRIORITY_CLASS
            "normal": 0x00000020,        # NORMAL_PRIORITY_CLASS
        }
        try:
            k32 = ctypes.windll.kernel32
            hproc = k32.GetCurrentProcess()
            prev = int(k32.GetPriorityClass(hproc))
            target = cls_map[lvl]
            if prev and prev != target:
                k32.SetPriorityClass(hproc, target)
            return prev or None
        except Exception:
            return None
    elif lvl != "normal":
        try:
            os.nice(19 if lvl == "idle" else 10)
        except OSError:
            pass
    return None


def restore_process_priority(prev) -> None:
    """Restore a previously saved Windows process priority class."""
    if sys.platform.startswith("win") and isinstance(prev, int) and prev > 0:
        try:
            k32 = ctypes.windll.kernel32
            k32.SetPriorityClass(k32.GetCurrentProcess(), prev)
        except Exception:
            pass


def disable_win_console_quickedit():
    """Clear Windows QuickEdit mode on stdin console so clicking the window doesn't pause output."""
    if not sys.platform.startswith("win"):
        return None
    try:
        if not bool(getattr(sys.stdin, "isatty", lambda: False)()):
            return None
        k32 = ctypes.windll.kernel32
        hin = k32.GetStdHandle(-10)  # STD_INPUT_HANDLE
        if not hin or hin == -1:
            return None
        mode = ctypes.c_uint32()
        if not k32.GetConsoleMode(hin, ctypes.byref(mode)):
            return None
        prev_mode = int(mode.value)
        new_mode = (prev_mode & ~0x0040) | 0x0080  # ~ENABLE_QUICK_EDIT_MODE | ENABLE_EXTENDED_FLAGS
        if new_mode != prev_mode:
            k32.SetConsoleMode(hin, new_mode)
        return prev_mode
    except Exception:
        return None


def restore_win_console_mode(prev_mode) -> None:
    """Restore a previously saved Windows console input mode."""
    if sys.platform.startswith("win") and isinstance(prev_mode, int):
        try:
            k32 = ctypes.windll.kernel32
            hin = k32.GetStdHandle(-10)
            if hin and hin != -1:
                k32.SetConsoleMode(hin, prev_mode)
        except Exception:
            pass


def _get_zip_crc_table():
    global _ZIP_CRC_TABLE
    if _ZIP_CRC_TABLE is None:
        poly = 0xEDB88320
        tbl = []
        for i in range(256):
            c = i
            for _ in range(8):
                c = ((c >> 1) ^ poly) if (c & 1) else (c >> 1)
            tbl.append(c)
        _ZIP_CRC_TABLE = tuple(tbl)
    return _ZIP_CRC_TABLE


def _zipcrypto_decrypt_bytes(pw_bytes: bytes, enc_bytes: bytes, check_byte: int):
    """Saf Python ZipCrypto cozucu: once 12 baytlik baslik check-byte kontrolu yapar."""
    tbl = _get_zip_crc_table()
    k0, k1, k2 = 0x12345678, 0x23456789, 0x34567890

    def upd(ch: int):
        nonlocal k0, k1, k2
        k0 = tbl[(k0 ^ ch) & 0xFF] ^ (k0 >> 8)
        k1 = (k1 + (k0 & 0xFF)) & 0xFFFFFFFF
        k1 = (k1 * 134775813 + 1) & 0xFFFFFFFF
        k2 = tbl[(k2 ^ (k1 >> 24)) & 0xFF] ^ (k2 >> 8)

    for b in pw_bytes:
        upd(b)

    last_plain = 0
    for b in enc_bytes[:12]:
        t = (k2 | 2) & 0xFFFF
        c = b ^ (((t * (t ^ 1)) >> 8) & 0xFF)
        upd(c)
        last_plain = c
    if last_plain != check_byte:
        return None

    out = bytearray(len(enc_bytes) - 12)
    for i, b in enumerate(enc_bytes[12:]):
        t = (k2 | 2) & 0xFFFF
        c = b ^ (((t * (t ^ 1)) >> 8) & 0xFF)
        upd(c)
        out[i] = c
    return bytes(out)


class RecoveryEngine:
    """Kasa (.avlt, Polyglot, PNG LSB) ve arsiv (.zip, .7z, .rar) icin coklu strateji kurtarma motoru."""

    MASK_TOKENS = {
        "l": string.ascii_lowercase,
        "u": string.ascii_uppercase,
        "d": string.digits,
        "s": "!@#$%^&*()-_=+[]{}:;,.?~",
        "a": string.ascii_lowercase + string.ascii_uppercase + string.digits + "!@#$%^&*()-_=+[]{}:;,.?~",
    }

    COMMON_EXTRA = [
        "123456", "password", "12345678", "qwerty", "123456789", "12345", "1234", "111111",
        "1234567", "dragon", "123123", "baseball", "abc123", "football", "monkey", "letmein",
        "shadow", "master", "666666", "qwertyuiop", "123321", "mustang", "1234567890",
        "michael", "654321", "superman", "1qaz2wsx", "7777777", "121212", "000000",
        "qazwsx", "123qwe", "killer", "trustno1", "jordan", "jennifer", "zxcvbnm",
        "asdfgh", "hunter", "buster", "soccer", "harley", "batman", "andrew", "tigger",
        "sunshine", "iloveyou", "2000", "charlie", "robert", "thomas", "hockey", "ranger",
        "daniel", "starwars", "klaster", "112233", "george", "computer", "michelle",
        "jessica", "pepper", "1111", "zxcvbn", "555555", "11111111", "131313", "freedom",
        "777777", "pass", "admin", "root", "test", "secret", "vault", "anemo", "anemovault",
    ]

    @staticmethod
    def recommended_workers(log_n: int = 0) -> int:
        cpus = os.cpu_count() or 2
        if log_n >= 10:
            per_worker_mb = max(4, (128 * 8 * (1 << log_n)) // (1024 * 1024) + 24)
            _tot, avail, _pct = get_memory_status()
            avail_mb = (avail // (1024 * 1024)) if avail > 0 else 2048
            ram_cap = max(1, int(avail_mb * 0.65) // per_worker_mb)
            return max(1, min(cpus, ram_cap, 8))
        return max(1, min(cpus, 8))

    @classmethod
    def inspect_target(cls, path) -> dict:
        p = Path(path)
        res = {
            "ok": False, "path": str(p), "kind": None, "carrier_mode": None,
            "encrypted": False, "hint": "", "kdf_info": "", "log_n": 0,
            "recommended_workers": cls.recommended_workers(0), "verifier": None,
            "error": "",
        }
        if not p.is_file():
            res["error"] = T("file_not_found", path=p)
            return res

        info = Vault.peek_info(p)
        kind = info.get("kind")
        res["kind"] = kind
        res["carrier_mode"] = info.get("carrier_mode")
        res["hint"] = info.get("hint", "")
        res["encrypted"] = bool(info.get("encrypted", False))

        try:
            if kind in VAULT_KINDS:
                res["encrypted"] = True
                ctx = cls._prepare_vault_verifier(p, info)
                res.update(ctx)
                res["ok"] = True
                return res
            if kind == "zip":
                ctx = cls._prepare_zip_verifier(p)
                res.update(ctx)
                res["ok"] = True
                return res
            if kind == "7z":
                ctx = cls._prepare_7z_verifier(p)
                res.update(ctx)
                res["ok"] = True
                return res
            if kind == "rar":
                ctx = cls._prepare_rar_verifier(p)
                res.update(ctx)
                res["ok"] = True
                return res
            res["error"] = T("rec_unsupported")
        except Exception as exc:
            res["error"] = str(exc)
        return res

    @classmethod
    def _prepare_vault_verifier(cls, p: Path, info: dict) -> dict:
        cm = info.get("carrier_mode")
        if cm == "png_lsb":
            blob = _extract_png_lsb_bytes(p)
            if not blob:
                raise VaultError(T("not_vault"))
            base_off, vault_len = 0, len(blob)
            raw_src = blob
            def _read_slice(off, n):
                return raw_src[off:off + n]
        else:
            sz = p.stat().st_size
            poly = _detect_polyglot_footer(p) if cm == "polyglot" else None
            base_off, vault_len = poly if poly is not None else (0, sz)
            def _read_slice(off, n):
                with open(p, "rb") as f:
                    f.seek(base_off + off)
                    return f.read(n)

        m8 = _read_slice(0, 8)
        if m8 == MAGIC_V4:
            raw_hdr = _read_slice(0, HDR4_TOTAL)
            meta = _unpack_v4_header_meta(raw_hdr)
            log_n = int(meta["log_n"])
            kdf_salt, vsalt = meta["kdf_salt"], meta["vsalt"]
            slot_nonce, slot_ct = meta["slot_nonce"], meta["slot_ct"]
            meta_tail = vsalt + struct.pack(">H", len(meta["meta_bytes"])) + meta["meta_bytes"]

            def verify(pw: str) -> bool:
                try:
                    kek = derive_key(pw, kdf_salt, log_n, vsalt, info=b"anemovault-v4-kek")
                    mk = AESGCM(kek).decrypt(slot_nonce, slot_ct, b"AVLT4-MK" + meta_tail)
                    return len(mk) == 32
                except Exception:
                    return False

            return {
                "log_n": log_n,
                "kdf_info": f"AVLT4  •  AES-256-GCM + scrypt (N=2^{log_n})",
                "recommended_workers": cls.recommended_workers(log_n),
                "verifier": verify,
            }

        raise VaultError(T("not_vault"))

    @classmethod
    def _prepare_zip_verifier(cls, p: Path) -> dict:
        with zipfile.ZipFile(p, "r") as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            enc_infos = [i for i in infos if bool(i.flag_bits & 0x1)]
            if not enc_infos:
                return {
                    "encrypted": False,
                    "kdf_info": "ZIP (Unencrypted)",
                    "recommended_workers": 1,
                    "verifier": None,
                }
            # En kucuk sifreli dosyayi sec (en hizli dogrulama)
            target_zi = min(enc_infos, key=lambda x: x.compress_size)

        with open(p, "rb") as f:
            f.seek(target_zi.header_offset)
            lfh = f.read(30)
            if len(lfh) < 30 or lfh[:4] != b"PK\x03\x04":
                raise VaultError(T("corrupt"))
            fn_len, ex_len = struct.unpack("<HH", lfh[26:30])
            f.seek(fn_len, io.SEEK_CUR)
            extra = f.read(ex_len)
            too_large = target_zi.compress_size > 64 * 1024 * 1024
            comp_bytes = b"" if too_large else f.read(target_zi.compress_size)

        # WinZip AES kontrolu (compress_type == 99)
        if target_zi.compress_type == 99:
            if too_large:
                raise VaultError("Encrypted ZIP member exceeds 64 MB in-memory recovery limit.")
            pos = 0
            aes_mode = 3
            while pos + 4 <= len(extra):
                eid, esz = struct.unpack("<HH", extra[pos:pos + 4])
                if eid == 0x9901 and esz >= 7 and pos + 4 + esz <= len(extra):
                    aes_mode = extra[pos + 8]
                    break
                pos += 4 + esz
            salt_len = {1: 8, 2: 12, 3: 16}.get(aes_mode, 16)
            key_len = salt_len * 2
            if len(comp_bytes) < salt_len + 2 + 10:
                raise VaultError(T("corrupt"))
            salt = comp_bytes[:salt_len]
            pvv = comp_bytes[salt_len:salt_len + 2]
            enc_payload = comp_bytes[salt_len + 2:-10]
            auth_tag = comp_bytes[-10:]

            def verify(pw: str) -> bool:
                try:
                    dk = hashlib.pbkdf2_hmac("sha1", pw.encode("utf-8"), salt, 1000, key_len * 2 + 2)
                    if not hmac.compare_digest(dk[-2:], pvv):
                        return False
                    tag = hmac.new(dk[key_len:key_len * 2], enc_payload, hashlib.sha1).digest()[:10]
                    return hmac.compare_digest(tag, auth_tag)
                except Exception:
                    return False

            return {
                "encrypted": True,
                "kdf_info": f"ZIP WinZip AES-{key_len * 8} (PBKDF2-SHA1)",
                "recommended_workers": cls.recommended_workers(0),
                "verifier": verify,
            }

        # Standart ZipCrypto
        if not too_large and len(comp_bytes) < 12:
            raise VaultError(T("corrupt"))
        if target_zi.flag_bits & 0x8:
            dos_time = (target_zi.date_time[3] << 11) | (target_zi.date_time[4] << 5) | (target_zi.date_time[5] // 2)
            check_byte = (dos_time >> 8) & 0xFF
        else:
            check_byte = (target_zi.CRC >> 24) & 0xFF
        expected_crc = target_zi.CRC
        expected_size = target_zi.file_size
        comp_type = target_zi.compress_type
        use_streaming = too_large or expected_size > 64 * 1024 * 1024

        def verify(pw: str) -> bool:
            try:
                if not use_streaming:
                    dec = _zipcrypto_decrypt_bytes(pw.encode("utf-8"), comp_bytes, check_byte)
                    if dec is None:
                        return False
                    if comp_type == zipfile.ZIP_STORED:
                        plain = dec
                    elif comp_type == zipfile.ZIP_DEFLATED:
                        dobj = zlib.decompressobj(-15)
                        plain = dobj.decompress(dec, expected_size + 1)
                        if len(plain) > expected_size or dobj.unconsumed_tail:
                            return False
                        plain += dobj.flush()
                        if len(plain) != expected_size or not dobj.eof:
                            return False
                    else:
                        with zipfile.ZipFile(p, "r") as zf2:
                            zf2.setpassword(pw.encode("utf-8"))
                            plain = zf2.read(target_zi.filename)
                    return len(plain) == expected_size and (zlib.crc32(plain) & 0xFFFFFFFF) == expected_crc
                with zipfile.ZipFile(p, "r") as zf2:
                    zf2.setpassword(pw.encode("utf-8"))
                    with zf2.open(target_zi.filename, "r") as zf_mem:
                        crc_acc = 0
                        total_read = 0
                        while True:
                            chunk = zf_mem.read(65536)
                            if not chunk:
                                break
                            crc_acc = zlib.crc32(chunk, crc_acc)
                            total_read += len(chunk)
                return total_read == expected_size and (crc_acc & 0xFFFFFFFF) == expected_crc
            except Exception:
                return False

        return {
            "encrypted": True,
            "kdf_info": "ZIP ZipCrypto (Ultra-Fast In-Memory)",
            "recommended_workers": cls.recommended_workers(0),
            "verifier": verify,
        }

    @classmethod
    def _prepare_7z_verifier(cls, p: Path) -> dict:
        with open(p, "rb") as f:
            magic = f.read(6)
        if magic != b"7z\xbc\xaf\x27\x1c":
            raise VaultError(T("corrupt"))
        sz_exe = locate_7z()
        if HAS_7Z:
            raw = p.read_bytes() if p.stat().st_size <= 64 * 1024 * 1024 else None
            try:
                with py7zr.SevenZipFile(io.BytesIO(raw) if raw is not None else p, mode="r") as sz:
                    needs_pw = bool(sz.needs_password())
                    first_mem = next((x.filename for x in sz.list() if not x.is_directory), None) if not needs_pw else None
            except Exception as exc:
                msg = str(exc).lower()
                if "password" not in msg and "encrypted" not in msg and "bad 7z" in msg:
                    raise VaultError(T("corrupt")) from None
                needs_pw = True
                first_mem = None
            if not needs_pw:
                return {"encrypted": False, "kdf_info": "7z (Unencrypted)", "recommended_workers": 1, "verifier": None}

            def verify(pw: str) -> bool:
                try:
                    src = io.BytesIO(raw) if raw is not None else p
                    with py7zr.SevenZipFile(src, mode="r", password=pw) as sz:
                        lst = sz.list()
                        m = first_mem or next((x.filename for x in lst if not x.is_directory), None)
                        if m is not None:
                            sz.reset()
                            sz.read([m])
                            return True
                        if hasattr(sz, "testzip"):
                            return sz.testzip() is None
                        return False
                except Exception:
                    return False

            return {"encrypted": True, "kdf_info": "7z AES-256 (py7zr)", "recommended_workers": cls.recommended_workers(0), "verifier": verify}

        if sz_exe:
            probe = subprocess.run([sz_exe, "t", "-p", "-y", "--", str(p)], capture_output=True, stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            if probe.returncode == 0:
                return {"encrypted": False, "kdf_info": "7z (Unencrypted)", "recommended_workers": 1, "verifier": None}

            def verify(pw: str) -> bool:
                try:
                    r = subprocess.run([sz_exe, "t", f"-p{pw}", "-y", "--", str(p)], capture_output=True,
                                       stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
                    return r.returncode == 0
                except Exception:
                    return False

            return {"encrypted": True, "kdf_info": "7z AES-256 (7-Zip CLI)", "recommended_workers": max(1, min(4, cls.recommended_workers(0))), "verifier": verify}

        raise VaultError("7z recovery requires 'py7zr' or 7-Zip CLI.")

    @classmethod
    def _prepare_rar_verifier(cls, p: Path) -> dict:
        with open(p, "rb") as f:
            hdr = f.read(16)
        if not (hdr.startswith(b"Rar!\x1a\x07\x00") or hdr.startswith(b"Rar!\x1a\x07\x01\x00")):
            raise VaultError(T("corrupt"))
        unrar = locate_unrar()
        if not unrar and not HAS_RARFILE:
            raise VaultError("RAR recovery requires UnRAR.exe or 'rarfile'.")
        first_member = None
        if HAS_RARFILE:
            try:
                if unrar:
                    rarfile.UNRAR_TOOL = unrar
                with rarfile.RarFile(p) as rf:
                    if not rf.needs_password():
                        return {"encrypted": False, "kdf_info": "RAR (Unencrypted)", "recommended_workers": 1, "verifier": None}
                    files = [i for i in rf.infolist() if not i.is_dir()]
                    if files:
                        first_member = min(files, key=lambda x: x.compress_size).filename
            except rarfile.BadRarFile:
                raise VaultError(T("corrupt")) from None
            except Exception:
                pass
        if unrar:
            probe = subprocess.run([unrar, "t", "-inul", "-y", "-p-", "--", str(p)], capture_output=True,
                                   stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            if probe.returncode == 0:
                return {"encrypted": False, "kdf_info": "RAR (Unencrypted)", "recommended_workers": 1, "verifier": None}
            if probe.returncode not in (3, 10, 11):
                raise VaultError(T("corrupt"))
            if not first_member:
                try:
                    lb = subprocess.run([unrar, "lb", "-p-", "--", str(p)], capture_output=True,
                                        stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
                    if lb.returncode == 0:
                        for line in lb.stdout.decode("utf-8", errors="replace").splitlines():
                            cand_m = line.strip()
                            if cand_m and not cand_m.endswith(("/", "\\")) and not cand_m.startswith(("-", "@")):
                                first_member = cand_m
                                break
                except Exception:
                    pass

            safe_member = first_member if (first_member and not first_member.startswith(("-", "@"))) else None

            def verify(pw: str) -> bool:
                if not pw or pw == "-":
                    return False
                try:
                    cmd = [unrar, "t", "-inul", "-y", f"-p{pw}", "--", str(p)]
                    if safe_member:
                        cmd.append(safe_member)
                    r = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
                    return r.returncode == 0
                except Exception:
                    return False

            return {"encrypted": True, "kdf_info": "RAR (UnRAR Native Engine)", "recommended_workers": max(1, min(4, cls.recommended_workers(0))), "verifier": verify}

        def verify_rf(pw: str) -> bool:
            try:
                with rarfile.RarFile(p) as rf:
                    rf.setpassword(pw)
                    m = first_member or next((i.filename for i in rf.infolist() if not i.is_dir()), None)
                    if not m:
                        return False
                    with rf.open(m) as f:
                        while f.read(65536):
                            pass
                    return True
            except Exception:
                return False

        return {"encrypted": True, "kdf_info": "RAR (rarfile)", "recommended_workers": max(1, min(4, cls.recommended_workers(0))), "verifier": verify_rf}

    @classmethod
    def _expand_clue_words(cls, clues_text: str = "", hint_text: str = "", wordlist_path=None, include_leet: bool = False) -> list[str]:
        tokens: list[str] = []
        seen_tok: set[str] = set()
        for src in (clues_text, hint_text):
            for part in re.split(r"[,;\s]+", str(src or "").strip()):
                tok = part.strip()
                if tok and tok not in seen_tok:
                    seen_tok.add(tok)
                    tokens.append(tok)
        if wordlist_path:
            wp = Path(wordlist_path)
            if wp.is_file():
                try:
                    with open(wp, "r", encoding="utf-8", errors="ignore") as f:
                        for i, line in enumerate(f):
                            if i >= 100_000:
                                break
                            w = line.rstrip("\r\n")
                            if w and w not in seen_tok:
                                seen_tok.add(w)
                                tokens.append(w)
                except OSError:
                    pass

        words: list[str] = []
        seen_w: set[str] = set()

        def _add_w(w: str):
            if w and w not in seen_w:
                seen_w.add(w)
                words.append(w)

        leet_pairs = (("a", "@"), ("a", "4"), ("e", "3"), ("i", "1"), ("o", "0"), ("s", "$"), ("s", "5"), ("t", "7"))
        leet_map = str.maketrans({"a": "@", "e": "3", "i": "1", "o": "0", "s": "$", "t": "7"})
        leet_num = str.maketrans({"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"})

        for tok in tokens:
            base_forms = []
            for b in (tok, tok.lower(), tok.capitalize(), tok.upper()):
                if b and b not in base_forms:
                    base_forms.append(b)
                _add_w(b)
            if include_leet:
                for b in base_forms:
                    for ch_src, ch_dst in leet_pairs:
                        if ch_src in b or ch_src.upper() in b:
                            _add_w(b.replace(ch_src, ch_dst).replace(ch_src.upper(), ch_dst))
                    for mp in (leet_map, leet_num):
                        _add_w(b.translate(mp))
        return words

    @classmethod
    def _mask_has_word_token(cls, mask: str) -> bool:
        i = 0
        while i < len(mask):
            if mask[i] == "?" and i + 1 < len(mask):
                tok = mask[i + 1]
                if tok in ("w", "W"):
                    return True
                i += 2
            else:
                i += 1
        return False

    @classmethod
    def parse_mask(cls, mask: str, clues_text: str = "", hint_text: str = "", wordlist_path=None) -> tuple[list, int]:
        pools: list = []
        w_cache: dict[bool, list[str]] = {}
        i = 0
        while i < len(mask):
            if mask[i] == "?" and i + 1 < len(mask):
                tok = mask[i + 1]
                if tok == "?":
                    pools.append("?")
                elif tok in ("w", "W"):
                    is_leet = (tok == "W")
                    if is_leet not in w_cache:
                        w_cache[is_leet] = cls._expand_clue_words(
                            clues_text, hint_text, wordlist_path, include_leet=is_leet
                        )
                    pools.append(w_cache[is_leet])
                elif tok in cls.MASK_TOKENS:
                    pools.append(cls.MASK_TOKENS[tok])
                else:
                    pools.append(["?" + tok])
                i += 2
            else:
                pools.append(mask[i])
                i += 1
        total = 1 if pools else 0
        for pl in pools:
            total *= len(pl)
        return pools, total

    @classmethod
    def iter_mask(cls, mask: str, clues_text: str = "", hint_text: str = "", wordlist_path=None):
        pools, total = cls.parse_mask(mask, clues_text=clues_text, hint_text=hint_text, wordlist_path=wordlist_path)
        if not pools or total == 0:
            return
        for tup in itertools.product(*pools):
            yield "".join(tup)

    @classmethod
    def iter_mask_with_clues(cls, mask: str, clues_text: str = "", hint_text: str = "", wordlist_path=None):
        """Maske ile ipucu/wordlist birlestirme (?w/?W yer tutucu veya otomatik on/son ek hibrit modu)."""
        c_txt = (clues_text or "").strip()
        h_txt = (hint_text or "").strip()

        def _iter_pools(pls: list, tot: int):
            if not pls or tot == 0:
                return
            for tup in itertools.product(*pls):
                yield "".join(tup)

        if cls._mask_has_word_token(mask):
            pools, total = cls.parse_mask(
                mask, clues_text=c_txt, hint_text=h_txt, wordlist_path=wordlist_path
            )
            return _iter_pools(pools, total), total
        if c_txt or wordlist_path or h_txt:
            base_pools, t3 = cls.parse_mask(mask)
            words = cls._expand_clue_words(c_txt, h_txt, wordlist_path, include_leet=False)
            p_suf = [words] + base_pools
            p_pre = base_pools + [words]
            t1 = (len(words) * t3) if base_pools else len(words)
            t2 = t1
            it = itertools.chain(
                _iter_pools(p_suf, t1),
                _iter_pools(p_pre, t2),
                _iter_pools(base_pools, t3),
            )
            return it, t1 + t2 + t3
        pools, total = cls.parse_mask(mask)
        return _iter_pools(pools, total), total

    @classmethod
    def iter_bruteforce(cls, charset: str, min_len: int, max_len: int):
        chars = "".join(dict.fromkeys(charset))
        if not chars:
            return
        for length in range(max(1, min_len), max(min_len, max_len) + 1):
            for tup in itertools.product(chars, repeat=length):
                yield "".join(tup)

    @classmethod
    def _word_mutations(cls, word: str, use_leet: bool = True):
        bases = []
        for b in (word, word.lower(), word.upper(), word.capitalize()):
            if b and b not in bases:
                bases.append(b)
        if use_leet:
            leet_pairs = (("a", "@"), ("a", "4"), ("e", "3"), ("i", "1"), ("o", "0"), ("s", "$"), ("s", "5"), ("t", "7"))
            leet_map = str.maketrans({"a": "@", "e": "3", "i": "1", "o": "0", "s": "$", "t": "7"})
            leet_num = str.maketrans({"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"})
            for b in list(bases):
                for ch_src, ch_dst in leet_pairs:
                    if ch_src in b or ch_src.upper() in b:
                        lv1 = b.replace(ch_src, ch_dst).replace(ch_src.upper(), ch_dst)
                        if lv1 not in bases:
                            bases.append(lv1)
                for mp in (leet_map, leet_num):
                    lv = b.translate(mp)
                    if lv not in bases:
                        bases.append(lv)
        suffixes = (
            ["", "1", "12", "123", "1234", "12345", "!", "@", "#", "$", "?", "0", "00", "01", "07", "007",
             "99", "!@#", "1!", "123!", "123@", "_1", "2020", "2021", "2022", "2023", "2024", "2025", "2026",
             "2024!", "2025!", "2026!"]
            if use_leet else [""]
        )
        for b in bases:
            for suf in suffixes:
                yield b + suf
        if use_leet:
            for b in bases[:4]:
                for pre in ("!", "@", "#", "1", "123"):
                    yield pre + b
                # 2-haneli sayisal kuyruk brute-force (00..99)
                for d2 in range(100):
                    yield f"{b}{d2}"
                    if d2 < 10:
                        yield f"{b}0{d2}"

    @classmethod
    def iter_smart_clues(cls, clues_text: str = "", hint_text: str = "", use_leet: bool = True, include_common: bool = True):
        seen = set()

        def emit(s: str):
            if s and s not in seen:
                seen.add(s)
                return True
            return False

        raw_tokens = []
        for src in (clues_text, hint_text):
            for part in re.split(r"[,;\s]+", str(src or "").strip()):
                tok = part.strip()
                if tok and tok not in raw_tokens:
                    raw_tokens.append(tok)
        if clues_text and clues_text.strip() and clues_text.strip() not in raw_tokens:
            raw_tokens.insert(0, clues_text.strip())

        # 1) Ham ve mutasyonlu ipucu kelimeleri
        for tok in raw_tokens:
            for cand in cls._word_mutations(tok, use_leet=use_leet):
                if emit(cand):
                    yield cand
            # Ters & ciftlenmis kelime
            for extra_w in (tok[::-1], tok + tok):
                if emit(extra_w):
                    yield extra_w

        # 2) Iki kelimeli kombinasyonlar (permutasyon + ayiricilar + ekler)
        if len(raw_tokens) >= 2:
            for a, b in itertools.permutations(raw_tokens[:10], 2):
                for sep in ("", "_", "-", ".", " ", "@"):
                    for va in (a, a.lower(), a.capitalize(), a.upper()):
                        for vb in (b, b.lower(), b.capitalize(), b.upper()):
                            joined = f"{va}{sep}{vb}"
                            if emit(joined):
                                yield joined
                            if use_leet:
                                for suf in ("!", "@", "1", "12", "123", "2024", "2025", "2026"):
                                    if emit(joined + suf):
                                        yield joined + suf

        # 3) Uc kelimeli kombinasyonlar (hatirlanan 3 parca birlestirme, or: ad + sehir + yil)
        if len(raw_tokens) >= 3:
            for a, b, c in itertools.permutations(raw_tokens[:7], 3):
                for sep in ("", "_", "-", "."):
                    for j3 in (
                        f"{a}{sep}{b}{sep}{c}",
                        f"{a.lower()}{sep}{b.lower()}{sep}{c.lower()}",
                        f"{a.capitalize()}{sep}{b.capitalize()}{sep}{c}",
                    ):
                        if emit(j3):
                            yield j3
                        if use_leet:
                            for suf in ("!", "@", "1", "123"):
                                if emit(j3 + suf):
                                    yield j3 + suf

        # 4) Yaygin parolalar
        if include_common:
            for pw in sorted(COMMON_PW) + cls.COMMON_EXTRA:
                if emit(pw):
                    yield pw

    @classmethod
    def iter_wordlist(cls, wordlist_path, mutate: bool = False):
        p = Path(wordlist_path)
        if not p.is_file():
            return
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                w = line.rstrip("\r\n")
                if not w:
                    continue
                if not mutate:
                    yield w
                else:
                    seen_local = set()
                    for cand in cls._word_mutations(w, use_leet=True):
                        if cand not in seen_local:
                            seen_local.add(cand)
                            yield cand

    @classmethod
    def run_recovery(cls, verifier, candidate_iter, workers: int = 2, total_est: int = 0,
                     skip_count: int = 0, cancel_event: threading.Event | None = None,
                     pause_event: threading.Event | None = None, progress_cb=None):
        """Paralel sinirli kuyruklu parola kurtarma dongusu. (found_pw_or_None, attempts_done) dondurur."""
        if cancel_event is None:
            cancel_event = threading.Event()
        _found_ev = threading.Event()
        found_box = {"pw": None}
        attempts = skip_count
        last_pw = ""
        t0 = time.monotonic()
        last_ui = t0

        it = iter(candidate_iter)
        if skip_count > 0:
            for _ in range(skip_count):
                try:
                    next(it)
                except StopIteration:
                    return None, attempts

        workers = max(1, int(workers))
        batch_cap = max(workers * 2, workers + 2)
        in_flight: dict[concurrent.futures.Future, str] = {}
        aborted = False
        ex = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
        try:
            exhausted = False

            while not cancel_event.is_set() and not _found_ev.is_set():
                if pause_event is not None and pause_event.is_set():
                    pause_t0 = time.monotonic()
                    while pause_event.is_set() and not cancel_event.is_set() and not _found_ev.is_set():
                        time.sleep(0.08)
                    t0 += time.monotonic() - pause_t0
                if cancel_event.is_set() or _found_ev.is_set():
                    break

                while len(in_flight) < batch_cap and not exhausted:
                    try:
                        cand = next(it)
                    except StopIteration:
                        exhausted = True
                        break
                    fut = ex.submit(verifier, cand)
                    in_flight[fut] = cand
                    if not last_pw:
                        last_pw = cand

                if not in_flight:
                    break

                done_set, _pending = concurrent.futures.wait(
                    in_flight.keys(), timeout=0.05, return_when=concurrent.futures.FIRST_COMPLETED
                )
                for fut in done_set:
                    cand = in_flight.pop(fut)
                    attempts += 1
                    last_pw = cand
                    try:
                        if fut.result():
                            found_box["pw"] = cand
                            _found_ev.set()
                            break
                    except Exception:
                        pass

                now = time.monotonic()
                if progress_cb is not None and (
                    now - last_ui >= 0.12 or _found_ev.is_set() or not in_flight or cancel_event.is_set()
                ):
                    last_ui = now
                    elapsed = max(0.001, now - t0)
                    rate = (attempts - skip_count) / elapsed
                    progress_cb(attempts, total_est, rate, elapsed, last_pw)
        except KeyboardInterrupt:
            aborted = True
            cancel_event.set()
            raise
        finally:
            for pending_fut in list(in_flight.keys()):
                pending_fut.cancel()
            ex.shutdown(wait=not aborted, cancel_futures=True)

        return found_box["pw"], attempts

    @classmethod
    def salvage_file(cls, path, dest_dir) -> tuple[int, list[str]]:
        """Bozuk/yeniden adlandirilmis kasa veya hasarli .zip icinden kurtarilabilen verileri cikarir."""
        p = Path(path)
        dest = Path(dest_dir)
        dest.mkdir(parents=True, exist_ok=True)
        dest_root = dest.resolve()
        recovered = []

        # 1) Polyglot veya PNG LSB tasiyici kurtarma
        poly = _detect_polyglot_footer(p)
        if poly is not None:
            out_v = unique_path(dest / f"{p.stem}_salvaged.avlt")
            extract_vault_from_carrier(p, out_v)
            recovered.append(str(out_v))
            return len(recovered), recovered

        if p.suffix.lower() == ".png" and HAS_PIL:
            try:
                lsb = _extract_png_lsb_bytes(p)
                if lsb is not None:
                    out_v = unique_path(dest / f"{p.stem}_lsb_salvaged.avlt")
                    out_v.write_bytes(lsb)
                    recovered.append(str(out_v))
                    return len(recovered), recovered
            except Exception:
                pass

        # 2) Ham dosya icinde AVLT4 imzasi taramasi (basta/sonda bozuk veri / uzanti degismis)
        sz = p.stat().st_size
        min_sz = HDR4_TOTAL + TRAILER_SIZE + 4 + NONCE_LEN + TAG_LEN
        if sz >= min_sz:
            hdr_offs = _scan_needle_offsets(p, MAGIC_V4)
            trl_offs = _scan_needle_offsets(p, TRAILER4_MAGIC, start_off=hdr_offs[0] + min_sz - TRAILER_SIZE) if hdr_offs else []
            if hdr_offs and trl_offs:
                with open(p, "rb") as fv:
                    for off in hdr_offs:
                        for toff in reversed(trl_offs):
                            end = toff + len(TRAILER4_MAGIC)
                            vlen = end - off
                            # Skip identical [0:sz] copy unless structural carving is actually needed
                            if vlen < min_sz or (off == 0 and end == sz):
                                continue
                            fv.seek(off)
                            try:
                                _unpack_v4_header_meta(fv.read(HDR4_TOTAL))
                            except Exception:
                                continue
                            fv.seek(end - TRAILER_SIZE)
                            trl_raw = fv.read(TRAILER_SIZE)
                            if len(trl_raw) != TRAILER_SIZE:
                                continue
                            idx_off, tm = struct.unpack(TRAILER_FMT, trl_raw)
                            if tm != TRAILER4_MAGIC or not HDR4_TOTAL <= idx_off <= vlen - TRAILER_SIZE - 4 - NONCE_LEN - TAG_LEN:
                                continue
                            fv.seek(off + idx_off)
                            idx_n_raw = fv.read(4)
                            if len(idx_n_raw) != 4:
                                continue
                            (idx_n,) = struct.unpack(">I", idx_n_raw)
                            max_n = vlen - TRAILER_SIZE - idx_off - 4 - NONCE_LEN
                            if idx_n < TAG_LEN or idx_n > max_n:
                                continue
                            out_v = unique_path(dest / f"{p.stem}_carved.avlt")
                            _atomic_copy_slice(p, out_v, off, vlen)
                            recovered.append(str(out_v))
                            return len(recovered), recovered

        # 3) Hasarli veya yeniden adlandirilmis .zip icinden saglam dosyalari kurtarma (CD + LFH PK\x03\x04)
        has_zip_sig = False
        if p.suffix.lower() != ".zip" and sz >= 30:
            try:
                with open(p, "rb") as fz:
                    has_zip_sig = b"PK\x03\x04" in fz.read(65536)
            except OSError:
                has_zip_sig = False
        if p.suffix.lower() == ".zip" or has_zip_sig:
            try:
                with zipfile.ZipFile(p, "r") as zf:
                    for zi in zf.infolist():
                        if zi.is_dir() or zi.file_size > MAX_SALVAGE_ENTRY:
                            continue
                        try:
                            with zf.open(zi, "r") as zmember:
                                blob = zmember.read(MAX_SALVAGE_ENTRY + 1)
                            if len(blob) > MAX_SALVAGE_ENTRY:
                                continue
                            srel = safe_rel(zi.filename)
                            out_f = unique_path(dest / (srel if srel.parts else Path(safe_name(zi.filename))))
                            if out_f.resolve() == dest_root or not out_f.resolve().is_relative_to(dest_root):
                                continue
                            out_f.parent.mkdir(parents=True, exist_ok=True)
                            if out_f.resolve() == dest_root or not out_f.resolve().is_relative_to(dest_root):
                                continue
                            out_f.write_bytes(blob)
                            recovered.append(str(out_f))
                        except Exception:
                            pass
            except Exception:
                pass
            if not recovered and sz <= 256 * 1024 * 1024:
                try:
                    raw = p.read_bytes()
                    pos = 0
                    while True:
                        idx = raw.find(b"PK\x03\x04", pos)
                        if idx == -1 or idx + 30 > len(raw):
                            break
                        (_sig, _ver, flags, comp, _mt, _md, crc, comp_sz, uncomp_sz,
                         fn_len, ex_len) = struct.unpack("<4sHHHHHIIIHH", raw[idx:idx + 30])
                        data_off = idx + 30 + fn_len + ex_len
                        if fn_len == 0 or fn_len > 1024 or data_off > len(raw) or (flags & 0x1):
                            pos = idx + 4
                            continue
                        raw_name = raw[idx + 30:idx + 30 + fn_len]
                        try:
                            name = raw_name.decode("utf-8" if (flags & 0x800) else "cp437")
                        except Exception:
                            pos = idx + 4
                            continue
                        if name.endswith(("/", "\\")):
                            pos = data_off
                            continue
                        plain = None
                        next_pos = data_off
                        try:
                            if comp == 0:
                                if 0 <= comp_sz <= MAX_SALVAGE_ENTRY and data_off + comp_sz <= len(raw):
                                    cand = raw[data_off:data_off + comp_sz]
                                    if (zlib.crc32(cand) & 0xFFFFFFFF) == crc:
                                        plain = cand
                                        next_pos = data_off + max(0, comp_sz)
                            elif comp == 8:
                                if uncomp_sz > MAX_SALVAGE_ENTRY:
                                    pos = idx + 4
                                    continue
                                if 0 < comp_sz and data_off + comp_sz <= len(raw):
                                    dobj = zlib.decompressobj(-zlib.MAX_WBITS)
                                    cand = dobj.decompress(raw[data_off:data_off + comp_sz], MAX_SALVAGE_ENTRY + 1)
                                    if len(cand) <= MAX_SALVAGE_ENTRY and not dobj.unconsumed_tail:
                                        cand += dobj.flush(MAX_SALVAGE_ENTRY + 1 - len(cand))
                                        if (
                                            len(cand) <= MAX_SALVAGE_ENTRY
                                            and dobj.eof
                                            and (zlib.crc32(cand) & 0xFFFFFFFF) == crc
                                            and (uncomp_sz == 0 or len(cand) == uncomp_sz)
                                        ):
                                            plain = cand
                                            next_pos = data_off + comp_sz
                                elif (flags & 0x8) or comp_sz == 0:
                                    max_win = min(len(raw), data_off + 32 * 1024 * 1024)
                                    dobj = zlib.decompressobj(-zlib.MAX_WBITS)
                                    cand = dobj.decompress(raw[data_off:max_win], MAX_SALVAGE_ENTRY + 1)
                                    if len(cand) <= MAX_SALVAGE_ENTRY and not dobj.unconsumed_tail:
                                        cand += dobj.flush(MAX_SALVAGE_ENTRY + 1 - len(cand))
                                        crc_ok = ((crc == 0 and (flags & 0x8)) or (zlib.crc32(cand) & 0xFFFFFFFF) == crc)
                                        if (
                                            len(cand) <= MAX_SALVAGE_ENTRY
                                            and dobj.eof
                                            and crc_ok
                                            and (uncomp_sz == 0 or len(cand) == uncomp_sz)
                                        ):
                                            consumed = max_win - data_off - len(dobj.unused_data)
                                            plain = cand
                                            next_pos = data_off + max(1, consumed)
                        except Exception:
                            plain = None
                        if plain is not None:
                            srel = safe_rel(name)
                            out_f = unique_path(dest / (srel if srel.parts else Path(safe_name(name))))
                            if out_f.resolve() == dest_root or not out_f.resolve().is_relative_to(dest_root):
                                pos = max(idx + 30, next_pos)
                                continue
                            out_f.parent.mkdir(parents=True, exist_ok=True)
                            if out_f.resolve() == dest_root or not out_f.resolve().is_relative_to(dest_root):
                                pos = max(idx + 30, next_pos)
                                continue
                            out_f.write_bytes(plain)
                            recovered.append(str(out_f))
                            pos = max(idx + 30, next_pos)
                        else:
                            pos = idx + 4
                except Exception:
                    pass
            if recovered:
                return len(recovered), recovered

        return 0, []


