"""Core AVLT4 vault format, Polyglot/LSB steganography, ArchiveVault, VaultStream, Stash, Session."""
from __future__ import annotations

import atexit
import base64
import copy
import ctypes
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import weakref
import zipfile
import zlib
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

from .config import (
    ARCHIVE_EXT, AUDIO_EXT, CHUNK, CREATE_NO_WINDOW, HAS_7Z, HAS_PIL,
    HAS_PYZIPPER, HAS_RARFILE, IMAGE_EXT, INCOMPRESSIBLE_EXT, LOG_N, MAX_LOG_N, MAX_PIXELS, MIN_LOG_N, NONCE_LEN,
    PDF_EXT, REC, TAG_LEN, VIDEO_EXT, TEXT_EXT, _WIN_RESERVED,
    locate_7z, locate_unrar, py7zr, pyzipper, rarfile, Image,
)
from .crypto import AESGCM, InvalidTag, _seal, derive_key, secure_zero
from .exceptions import Cancelled, CarrierCapacityError, PasswordRequired, VaultError, WrongPassword
from .i18n import T

TRAILER_FMT = ">Q8s"
TRAILER_SIZE = struct.calcsize(TRAILER_FMT)

MAGIC_V4 = b"AVLT4\x00\x00\x00"
HDR4_FIXED_FMT = ">8sB16s16sIH"
HDR4_FIXED_SIZE = struct.calcsize(HDR4_FIXED_FMT)  # 47
HDR4_TOTAL = 2048
KEYSLOT4_SIZE = 12 + 32 + 16  # 60 bytes (nonce + wrapped master_key + tag)
TRAILER4_MAGIC = b"AVLTEND4"

POLY_FOOTER_FMT = ">QQ8s"
POLY_FOOTER_MAGIC = b"AVPOLY4\x00"
POLY_FOOTER_SIZE = struct.calcsize(POLY_FOOTER_FMT)  # 24
MP4_FREE_BOX_MAGIC = b"\x00\x00\x00\x01free"
MP4_FREE_BOX_HDR_SIZE = 16

LSB_MAGIC = b"AVLSB4"
LSB_HDR_FMT = ">6sBBII"
LSB_HDR_SIZE = struct.calcsize(LSB_HDR_FMT)  # 16

VAULT_KINDS = ("avlt4",)

TEMP_BLOCK = 64 * 1024
TEMP_REC = 4 + 12 + TEMP_BLOCK + 16

MAX_INDEX_DECOMPRESSED = 64 * 1024 * 1024
MAX_ARCHIVE_MEMBER_BYTES = 512 * 1024 * 1024

_LSB_TMP_LOCK = threading.Lock()
_LSB_TMP_FILES: set[Path] = set()


def _register_lsb_tmp(p: Path) -> None:
    with _LSB_TMP_LOCK:
        _LSB_TMP_FILES.add(p)


def _unregister_lsb_tmp(p: Path) -> None:
    with _LSB_TMP_LOCK:
        _LSB_TMP_FILES.discard(p)


def _cleanup_lsb_tmp_files() -> None:
    with _LSB_TMP_LOCK:
        paths = list(_LSB_TMP_FILES)
        _LSB_TMP_FILES.clear()
    for fp in paths:
        try:
            if fp.exists() or fp.is_symlink():
                secure_delete(fp)
        except Exception:
            try:
                fp.unlink(missing_ok=True)
            except OSError:
                pass


atexit.register(_cleanup_lsb_tmp_files)


def _chmod_private(path: Path) -> None:
    if os.name == "posix":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


def _write_private_bytes(path: Path, data: bytes) -> None:
    if os.name == "posix":
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        _chmod_private(path)
    else:
        path.write_bytes(data)


def _zlib_decompress_limited(data: bytes, max_size: int) -> bytes:
    dobj = zlib.decompressobj()
    out = dobj.decompress(data, max_size)
    if dobj.unconsumed_tail:
        raise VaultError(T("corrupt"))
    tail = dobj.flush()
    if len(out) + len(tail) > max_size:
        raise VaultError(T("corrupt"))
    if tail:
        out += tail
    if not dobj.eof:
        raise VaultError(T("corrupt"))
    return out


def _validate_extract_path(dest: Path, dest_resolved: Path, rel: Path, check_final: bool = True) -> Path:
    cur = dest
    parts = rel.parts if check_final else rel.parts[:-1]
    for part in parts:
        cur = cur / part
        if cur.is_symlink():
            raise VaultError(f"Refusing to extract through symlink: {cur}")
    target = dest / rel
    if check_final and target.is_symlink():
        raise VaultError(f"Refusing to extract to symlink: {target}")
    if not target.resolve().is_relative_to(dest_resolved):
        raise VaultError(f"Extraction target escapes destination: {target}")
    return target


def kind_of(name):
    ext = Path(str(name)).suffix.lower().lstrip(".")
    for k, st in (("image", IMAGE_EXT), ("audio", AUDIO_EXT), ("video", VIDEO_EXT), ("pdf", PDF_EXT), ("text", TEXT_EXT)):
        if ext in st:
            return k
    return "other"


def fmt_size(n):
    n = float(n)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.2f} TB"


def fmt_date(ts):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else ""
    except (OverflowError, OSError, ValueError):
        return ""


def safe_name(name):
    name = Path(str(name)).name
    for ch in '<>:"/\\|?*\x00':
        name = name.replace(ch, "_")
    name = "".join("_" if ord(c) < 32 else c for c in name).strip(" .")
    if len(name) > 200:
        p = Path(name)
        suf = p.suffix[:190]
        name = (p.stem[:max(1, 200 - len(suf))] + suf).strip(" .")[:200].strip(" .")
    if name.split(".")[0].upper() in _WIN_RESERVED:
        name = "_" + name
    return name or "file"


def safe_rel(rel):
    parts = [safe_name(p.strip()) for p in str(rel or "").replace("\\", "/").split("/")
             if p.strip() not in ("", ".", "..") and ":" not in p]
    return Path(*parts) if parts else Path()


def unique_path(p):
    if not p.exists():
        return p
    i = 1
    while True:
        c = p.with_name(f"{p.stem} ({i}){p.suffix}")
        if not c.exists():
            return c
        i += 1


def retry(fn, tries=6):
    for i in range(tries):
        try:
            return fn()
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(0.05 * (i + 1))


def _clear_readonly(path):
    try:
        if sys.platform.startswith("win"):
            ctypes.windll.kernel32.SetFileAttributesW(str(path), 0x80)  # FILE_ATTRIBUTE_NORMAL
    except Exception:
        pass
    try:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    except OSError:
        pass


def secure_delete(path, prog=None, cancel=None):
    """Cok gecisli guvenli silme: rastgele bayt + sifir + fsync + truncate + rastgele yeniden adlandirma + unlink."""
    path = Path(path)
    if cancel is not None and cancel.is_set():
        raise Cancelled()
    if not path.exists() and not path.is_symlink():
        return
    if prog is not None:
        prog.set_label(path.name)
    if path.is_symlink():
        retry(path.unlink)
        return
    _clear_readonly(path)
    size = path.stat().st_size
    if size > 0:
        blk = 1 << 20
        zero = memoryview(b"\x00" * blk)
        with open(path, "r+b", buffering=0) as f:
            # Pass 1: rastgele baytlarla uzerine yaz (SSD/NTFS sifir sikistirmasini onler)
            f.seek(0)
            left = size
            while left > 0:
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                n = min(left, blk)
                f.write(os.urandom(n))
                left -= n
            os.fsync(f.fileno())
            # Pass 2: sifirlarla uzerine yaz + truncate(0)
            f.seek(0)
            left = size
            while left > 0:
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                n = min(left, blk)
                f.write(zero[:n])
                left -= n
                if prog is not None:
                    prog.add(n)
            os.fsync(f.fileno())
            f.truncate(0)
            os.fsync(f.fileno())
    # Dosya adini MFT/dizin girdisinden gizlemek icin rastgele adla degistir, sonra sil
    target = path
    try:
        rnd = path.with_name(secrets.token_hex(12))
        retry(lambda: os.replace(path, rnd))
        target = rnd
    except OSError:
        target = path
    retry(target.unlink)


def secure_delete_tree(p, prog=None, cancel=None, exclude=None):
    p = Path(p)
    excl = Path(exclude).resolve() if exclude else None
    if p.is_dir() and not p.is_symlink():
        for dp, _dn, fn in os.walk(p, topdown=False):
            for f in fn:
                fp = Path(dp) / f
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                try:
                    if excl and fp.resolve() == excl:
                        continue
                    secure_delete(fp, prog, cancel)
                except Cancelled:
                    raise
                except OSError:
                    pass
            dp_path = Path(dp)
            try:
                if excl and (dp_path.resolve() == excl or dp_path.resolve() in excl.parents):
                    continue
                if dp_path != p:
                    rnd_d = dp_path.with_name(secrets.token_hex(8))
                    os.replace(dp_path, rnd_d)
                    rnd_d.rmdir()
                else:
                    dp_path.rmdir()
            except OSError:
                try:
                    dp_path.rmdir()
                except OSError:
                    pass
    elif p.exists() or p.is_symlink():
        if not (excl and p.resolve() == excl):
            secure_delete(p, prog, cancel)



def open_with_system(path):
    if sys.platform.startswith("win"):
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


class Progress:
    def __init__(self, q=None, total=0):
        self.q, self.total, self.done, self.label, self._t = q, total, 0, "", 0.0

    def set_total(self, n):
        self.total = n
        self._emit(True)

    def set_label(self, s):
        self.label = s
        self._emit(True)

    def add(self, n):
        self.done += n
        self._emit()

    def _emit(self, force=False):
        now = time.monotonic()
        if self.q is not None and (force or now - self._t > 0.08):
            self._t = now
            self.q.put(("p", self.label, self.done, self.total))


@dataclass(eq=False)
class Entry:
    id: int
    path: str
    is_dir: bool = False
    size: int = 0
    mtime: float = 0.0
    sha: str = ""
    off: int = 0
    length: int = 0
    nchunks: int = 0
    comp: int = 0  # 0 = none, 1 = zlib
    chunk_lens: list[int] | None = None
    src: Path | None = None
    raw_data: bytes | None = None

    @property
    def name(self):
        return self.path.rsplit("/", 1)[-1]

    @property
    def parent(self):
        return self.path.rpartition("/")[0]

    @property
    def ext(self):
        return "" if self.is_dir else Path(self.name).suffix.lstrip(".")

    def chunk_offset(self, idx: int) -> int:
        if self.comp == 0 or not self.chunk_lens:
            return self.off + idx * REC
        cl = self.chunk_lens
        prefix = getattr(self, "_chunk_prefix", None)
        if prefix is None or getattr(self, "_chunk_prefix_src", None) is not cl or len(prefix) != len(cl) + 1:
            prefix = [0] * (len(cl) + 1)
            acc = 0
            for i, ln in enumerate(cl):
                acc += ln
                prefix[i + 1] = acc
            self._chunk_prefix = prefix
            self._chunk_prefix_src = cl
        if idx < 0:
            idx = max(0, len(cl) + idx)
        if idx >= len(prefix):
            return self.off + prefix[-1]
        return self.off + prefix[idx]

    def to_json(self):
        d = {"i": self.id, "p": self.path, "d": self.is_dir, "s": self.size, "m": self.mtime,
             "h": self.sha, "o": self.off, "l": self.length, "n": self.nchunks}
        if self.comp and self.chunk_lens:
            d["c"] = int(self.comp)
            d["cl"] = [int(x) for x in self.chunk_lens]
        return d

    @staticmethod
    def from_json(d):
        comp = int(d.get("c", 0) or 0)
        cl = d.get("cl")
        chunk_lens = [int(x) for x in cl] if comp and isinstance(cl, list) else None
        return Entry(
            int(d["i"]), str(d["p"]), bool(d["d"]), int(d["s"]), float(d["m"]),
            str(d["h"]), int(d["o"]), int(d["l"]), int(d["n"]),
            comp=comp if chunk_lens else 0, chunk_lens=chunk_lens,
        )


def _should_try_compress(rel_path: str, size: int, mode: str) -> bool:
    if mode not in ("smart", "aggressive") or size < 256:
        return False
    if mode == "smart" and Path(rel_path).suffix.lower() in INCOMPRESSIBLE_EXT:
        return False
    return True



def _pack_v4_header(log_n, kdf_salt, vsalt, master_key, password, hint=""):
    hint_str = str(hint or "").strip()
    meta_bytes = json.dumps({"hint": hint_str}, ensure_ascii=False).encode("utf-8")
    max_meta = HDR4_TOTAL - HDR4_FIXED_SIZE - KEYSLOT4_SIZE - 2
    while len(meta_bytes) > max_meta and hint_str:
        hint_str = hint_str[:-1]
        meta_bytes = json.dumps({"hint": hint_str}, ensure_ascii=False).encode("utf-8")
    if len(meta_bytes) > max_meta:
        meta_bytes = b"{}"
    kek = derive_key(password, kdf_salt, log_n, vsalt, info=b"anemovault-v4-kek")
    slot_nonce = secrets.token_bytes(NONCE_LEN)
    slot_aad = b"AVLT4-MK" + vsalt + struct.pack(">H", len(meta_bytes)) + meta_bytes
    slot_ct = AESGCM(kek).encrypt(slot_nonce, master_key, slot_aad)
    fixed = struct.pack(HDR4_FIXED_FMT, MAGIC_V4, log_n, kdf_salt, vsalt, CHUNK, HDR4_TOTAL)
    body = fixed + slot_nonce + slot_ct + struct.pack(">H", len(meta_bytes)) + meta_bytes
    return body + b"\x00" * (HDR4_TOTAL - len(body))


def _unpack_v4_header_meta(hdr_bytes):
    if len(hdr_bytes) < HDR4_FIXED_SIZE + KEYSLOT4_SIZE + 2:
        raise VaultError(T("not_vault"))
    magic, log_n, kdf_salt, vsalt, chunk, hdr_total = struct.unpack(HDR4_FIXED_FMT, hdr_bytes[:HDR4_FIXED_SIZE])
    if magic != MAGIC_V4 or not MIN_LOG_N <= log_n <= MAX_LOG_N or chunk != CHUNK or hdr_total < HDR4_FIXED_SIZE + KEYSLOT4_SIZE + 2:
        raise VaultError(T("not_vault"))
    pos = HDR4_FIXED_SIZE
    slot_nonce = hdr_bytes[pos:pos + NONCE_LEN]
    slot_ct = hdr_bytes[pos + NONCE_LEN:pos + KEYSLOT4_SIZE]
    pos += KEYSLOT4_SIZE
    (meta_len,) = struct.unpack(">H", hdr_bytes[pos:pos + 2])
    pos += 2
    if pos + meta_len > hdr_total or pos + meta_len > len(hdr_bytes):
        raise VaultError(T("corrupt"))
    meta_bytes = hdr_bytes[pos:pos + meta_len]
    try:
        meta = json.loads(meta_bytes.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        meta = {}
    return {
        "magic": magic, "log_n": log_n, "kdf_salt": kdf_salt, "vsalt": vsalt, "chunk": chunk, "hdr_total": hdr_total,
        "slot_nonce": slot_nonce, "slot_ct": slot_ct, "meta_bytes": meta_bytes, "hint": str(meta.get("hint", "")),
    }


# ---------------------------------------------------------------------------
# PNG LSB Steganografi & EOF Polyglot
# ---------------------------------------------------------------------------
def png_lsb_capacity(png_path, bpc=1):
    if not HAS_PIL:
        return 0
    try:
        with Image.open(png_path) as im:
            total_bits = im.width * im.height * 3 * bpc
            return max(0, (total_bits // 8) - LSB_HDR_SIZE)
    except Exception:
        return 0


def _lsb_pack_bytes(img_bytes_arr, data_bytes, bpc=1):
    idx = 0
    if bpc == 1:
        for b in data_bytes:
            for sh in (7, 6, 5, 4, 3, 2, 1, 0):
                img_bytes_arr[idx] = (img_bytes_arr[idx] & 0xFE) | ((b >> sh) & 1)
                idx += 1
    elif bpc == 2:
        for b in data_bytes:
            for sh in (6, 4, 2, 0):
                img_bytes_arr[idx] = (img_bytes_arr[idx] & 0xFC) | ((b >> sh) & 3)
                idx += 1
    else:
        raise ValueError("Unsupported bpc")


def _lsb_unpack_bytes(img_bytes, nbytes, bpc=1, start_idx=0):
    out = bytearray(nbytes)
    idx = start_idx
    if bpc == 1:
        for i in range(nbytes):
            v = 0
            for _ in range(8):
                v = (v << 1) | (img_bytes[idx] & 1)
                idx += 1
            out[i] = v
    elif bpc == 2:
        for i in range(nbytes):
            v = 0
            for _ in range(4):
                v = (v << 2) | (img_bytes[idx] & 3)
                idx += 1
            out[i] = v
    return bytes(out)


def _extract_png_lsb_bytes(png_path):
    """Extract embedded PNG LSB payload, or None."""
    if not HAS_PIL:
        return None
    try:
        with open(png_path, "rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                return None
        with Image.open(png_path) as im:
            if im.width * im.height > MAX_PIXELS:
                return None
            im_rgb = im.convert("RGB")
            raw = im_rgb.tobytes()
            if len(raw) < LSB_HDR_SIZE * 8:
                return None
            for bpc in (1, 2):
                step = 8 // bpc
                hdr = _lsb_unpack_bytes(raw, LSB_HDR_SIZE, bpc=bpc, start_idx=0)
                magic, hdr_bpc, _flags, plen, crc = struct.unpack(LSB_HDR_FMT, hdr)
                if magic == LSB_MAGIC and hdr_bpc == bpc:
                    need_channels = (LSB_HDR_SIZE + plen) * step
                    if plen <= 0 or need_channels > len(raw):
                        return None
                    payload = _lsb_unpack_bytes(raw, plen, bpc=bpc, start_idx=LSB_HDR_SIZE * step)
                    if (zlib.crc32(payload) & 0xFFFFFFFF) != crc:
                        raise VaultError(T("corrupt"))
                    return payload
    except VaultError:
        raise
    except Exception:
        return None
    return None


def _encode_png_lsb_bytes(carrier_png_path, vault_bytes, out_path):
    if not HAS_PIL:
        raise VaultError(T("need_pil"))
    with Image.open(carrier_png_path) as im:
        if im.width * im.height > MAX_PIXELS:
            raise ValueError("Image too large")
        has_alpha = im.mode in ("RGBA", "LA", "PA") or ("transparency" in im.info)
        if has_alpha:
            rgba = im.convert("RGBA")
            r, g, b, a = rgba.split()
            rgb = Image.merge("RGB", (r, g, b))
        else:
            a = None
            rgb = im.convert("RGB")
        cap1 = (rgb.width * rgb.height * 3) // 8 - LSB_HDR_SIZE
        cap2 = (rgb.width * rgb.height * 6) // 8 - LSB_HDR_SIZE
        if len(vault_bytes) <= cap1:
            bpc = 1
        elif len(vault_bytes) <= cap2:
            bpc = 2
        else:
            raise CarrierCapacityError(T("lsb_too_big", req=fmt_size(len(vault_bytes)), cap=fmt_size(max(0, cap2))))
        crc = zlib.crc32(vault_bytes) & 0xFFFFFFFF
        blob = struct.pack(LSB_HDR_FMT, LSB_MAGIC, bpc, 0, len(vault_bytes), crc) + vault_bytes
        arr = bytearray(rgb.tobytes())
        _lsb_pack_bytes(arr, blob, bpc=bpc)
        new_rgb = Image.frombytes("RGB", rgb.size, bytes(arr))
        out_im = Image.merge("RGBA", (*new_rgb.split(), a)) if a is not None else new_rgb
        tmp = Path(out_path).with_name(f"{Path(out_path).name}.{secrets.token_hex(4)}.png.tmp")
        try:
            out_im.save(tmp, format="PNG")
            retry(lambda: os.replace(tmp, out_path))
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise


def _detect_polyglot_footer(path):
    """Detect polyglot footer, returning (carrier_size, vault_size) or None."""
    try:
        sz = os.path.getsize(path)
        if sz < POLY_FOOTER_SIZE + HDR4_TOTAL + TRAILER_SIZE:
            return None
        with open(path, "rb") as f:
            f.seek(sz - POLY_FOOTER_SIZE)
            csize, vsize, pm = struct.unpack(POLY_FOOTER_FMT, f.read(POLY_FOOTER_SIZE))
            if pm == POLY_FOOTER_MAGIC and csize > 0 and vsize >= HDR4_TOTAL + TRAILER_SIZE and csize + vsize + POLY_FOOTER_SIZE == sz:
                return csize, vsize
    except (OSError, struct.error):
        pass
    return None


def _is_isobmff_carrier(path: Path, car_size: int) -> bool:
    """Return True if [0..car_size) is a valid top-level ISO BMFF (MP4/MOV/M4V) box stream."""
    if car_size < 12:
        return False
    try:
        with open(path, "rb") as f:
            head = f.read(8)
            if len(head) != 8 or head[4:8] != b"ftyp":
                return False
            pos = 0
            boxes = 0
            while pos < car_size:
                if boxes >= 10000 or car_size - pos < 8:
                    return False
                f.seek(pos)
                bh = f.read(8)
                if len(bh) != 8:
                    return False
                sz32 = struct.unpack(">I", bh[:4])[0]
                btype = bh[4:8]
                if not all(0x20 <= b <= 0x7E for b in btype):
                    return False
                if sz32 == 1:
                    if car_size - pos < 16:
                        return False
                    ext = f.read(8)
                    if len(ext) != 8:
                        return False
                    box_sz = struct.unpack(">Q", ext)[0]
                    if box_sz < 16:
                        return False
                elif sz32 == 0:
                    return False
                elif sz32 < 8:
                    return False
                else:
                    box_sz = sz32
                if box_sz > car_size - pos:
                    return False
                pos += box_sz
                boxes += 1
            return pos == car_size and boxes >= 1
    except (OSError, struct.error):
        return False


def _has_mp4_free_box_prefix(path: Path, v_off: int, v_size: int | None = None) -> bool:
    """Return True if an AnemoVault polyglot payload is wrapped inside a 64-bit ISO BMFF 'free' box."""
    if v_off < MP4_FREE_BOX_HDR_SIZE:
        return False
    try:
        with open(path, "rb") as f:
            ft = f.read(8)
            if len(ft) != 8 or ft[4:8] != b"ftyp":
                return False
            f.seek(v_off - MP4_FREE_BOX_HDR_SIZE)
            bh = f.read(MP4_FREE_BOX_HDR_SIZE)
            if len(bh) != MP4_FREE_BOX_HDR_SIZE or bh[:8] != MP4_FREE_BOX_MAGIC:
                return False
            if v_size is not None:
                largesize = struct.unpack(">Q", bh[8:16])[0]
                if largesize != MP4_FREE_BOX_HDR_SIZE + v_size + POLY_FOOTER_SIZE:
                    return False
            return True
    except (OSError, struct.error):
        return False


def _clean_carrier_size(path: Path, csize: int, vsize: int) -> int:
    """Return the exact original carrier byte length (stripping any ISO BMFF 'free' box header)."""
    if _has_mp4_free_box_prefix(path, csize, vsize):
        return csize - MP4_FREE_BOX_HDR_SIZE
    return csize


def _finish_polyglot_out(out, v_off: int, v_size: int, is_mp4_free: bool) -> None:
    """Write polyglot footer and patch ISO BMFF 64-bit 'free' box largesize if applicable."""
    out.write(struct.pack(POLY_FOOTER_FMT, v_off, v_size, POLY_FOOTER_MAGIC))
    if is_mp4_free and v_off >= MP4_FREE_BOX_HDR_SIZE:
        out.seek(v_off - 8)
        out.write(struct.pack(">Q", MP4_FREE_BOX_HDR_SIZE + v_size + POLY_FOOTER_SIZE))


def _copy_bytes(src_f, dst_f, nbytes: int, raise_on_eof: bool = False, cancel=None):
    left = nbytes
    while left > 0:
        if cancel is not None and cancel.is_set():
            raise Cancelled()
        b = src_f.read(min(left, 4 << 20))
        if not b:
            if raise_on_eof:
                raise VaultError(T("corrupt"))
            break
        dst_f.write(b)
        left -= len(b)


def _unique_vault_rel(taken: set[str], rel: str) -> str:
    if rel.lower() not in taken:
        taken.add(rel.lower())
        return rel
    base, _, nm = rel.rpartition("/")
    stem, ext = os.path.splitext(nm)
    i = 1
    while True:
        cand = f"{base}/{stem} ({i}){ext}" if base else f"{stem} ({i}){ext}"
        if cand.lower() not in taken:
            taken.add(cand.lower())
            return cand
        i += 1


def _remap_moved_entries(entries: list[Entry], src_paths, dest_dir: str) -> list[Entry] | None:
    dest_dir = str(dest_dir or "").strip("/")
    raw_src = [str(p).strip("/") for p in src_paths if str(p).strip("/")]
    if not raw_src:
        return None
    # Deduplicate and drop entries whose ancestor folder is also being moved
    uniq_src = list(dict.fromkeys(raw_src))
    src_set = set(uniq_src)
    src_list = [
        sp for sp in uniq_src
        if not any(sp.startswith(anc + "/") for anc in src_set if anc != sp)
    ]
    for sp in src_list:
        if dest_dir == sp or dest_dir.startswith(sp + "/"):
            raise VaultError("Cannot move a folder into itself.")
    src_list = [sp for sp in src_list if sp.rpartition("/")[0] != dest_dir]
    if not src_list:
        return None
    taken = {e.path.lower() for e in entries}
    moving_prefixes = tuple(sp + "/" for sp in src_list)
    for e in entries:
        if e.path in src_list or e.path.startswith(moving_prefixes):
            taken.discard(e.path.lower())
    remap = {sp: _unique_vault_rel(taken, f"{dest_dir}/{sp.rsplit('/', 1)[-1]}" if dest_dir else sp.rsplit("/", 1)[-1]) for sp in src_list}
    updated = []
    for e in entries:
        c = copy.copy(e)
        if e.path in remap:
            c.path = remap[e.path]
        else:
            for sp, np in remap.items():
                if e.path.startswith(sp + "/"):
                    c.path = np + e.path[len(sp):]
                    break
        updated.append(c)
    return updated


def parse_byte_range(rng_header: str, total: int) -> tuple[int, int, bool] | None:
    """Parse HTTP Range header; returns (start, end, valid) or None if no valid Range header."""
    rng = (rng_header or "").strip()
    if not rng:
        return None
    m = re.match(r"^bytes=(\d*)-(\d*)$", rng)
    if not m or (not m.group(1) and not m.group(2)):
        return None
    if total <= 0:
        return 0, -1, False
    if m.group(1):
        start = int(m.group(1))
        end = min(int(m.group(2)), total - 1) if m.group(2) else total - 1
    else:
        suffix = int(m.group(2))
        if suffix <= 0:
            return 0, -1, False
        start, end = max(total - suffix, 0), total - 1
    if start >= total or start > end:
        return start, end, False
    return start, end, True


def _protected_vault_paths(vault_obj) -> list[Path]:
    """Return resolved protected paths for a vault (path, backing_path, _lsb_tmp)."""
    paths: list[Path] = []
    seen: set[str] = set()
    for attr in ("path", "backing_path", "_lsb_tmp"):
        val = getattr(vault_obj, attr, None)
        if not val:
            continue
        p = Path(val)
        try:
            res = p.resolve()
        except OSError:
            res = p
        key = str(res)
        if key not in seen:
            seen.add(key)
            paths.append(res)
    return paths


def _is_protected_vault_file(candidate: Path, protected: list[Path]) -> bool:
    """Check if candidate points to any protected vault path via resolve() or os.path.samefile()."""
    try:
        cand_res = candidate.resolve()
    except OSError:
        cand_res = None
    for me in protected:
        if cand_res is not None and cand_res == me:
            return True
        try:
            if os.path.samefile(candidate, me):
                return True
        except OSError:
            pass
    return False


def _is_dir_containing_protected(dir_path: Path, protected: list[Path]) -> bool:
    """Check if dir_path (or symlink to dir) is an ancestor of any protected vault path."""
    try:
        dir_res = dir_path.resolve()
    except OSError:
        dir_res = None
    for me in protected:
        if dir_res is not None and (dir_res == me or dir_res in me.parents):
            return True
        for anc in me.parents:
            try:
                if os.path.samefile(dir_path, anc):
                    return True
            except OSError:
                pass
    return False


def validate_no_self_inclusion(vault_obj, items) -> None:
    """Raise VaultError(T('vault_in_src')) if any item would include the vault inside itself."""
    protected = _protected_vault_paths(vault_obj)
    if not protected:
        return
    for raw_it in items:
        it = Path(raw_it)
        # (a) Item is directly the vault file (or backing_path / symlink / hardlink)
        if _is_protected_vault_file(it, protected):
            raise VaultError(T("vault_in_src"))
        # (b) Item is a folder (or symlink to folder) containing the vault
        if it.is_dir():
            if _is_dir_containing_protected(it, protected):
                raise VaultError(T("vault_in_src"))
            # (c) Walk subdirectories to catch any nested file/symlink/hardlink pointing to the vault
            for dp, dn, fn in os.walk(it):
                for d in dn:
                    sub_d = Path(dp) / d
                    if sub_d.is_symlink() and sub_d.is_dir():
                        if _is_dir_containing_protected(sub_d, protected):
                            raise VaultError(T("vault_in_src"))
                for f in fn:
                    fp = Path(dp) / f
                    if _is_protected_vault_file(fp, protected):
                        raise VaultError(T("vault_in_src"))


def _plan_add_entries(vault_obj, items, dest: str, check_readable: bool) -> list[Entry]:
    """Shared directory-walk planner for Vault and ArchiveVault."""
    validate_no_self_inclusion(vault_obj, items)
    taken = {e.path.lower() for e in vault_obj.entries}
    new: list[Entry] = []
    vault_obj.skipped = 0
    protected = _protected_vault_paths(vault_obj)

    def join(a: str, b: str) -> str:
        return f"{a}/{b}" if a else b

    def add_file(src: Path, rel: str) -> None:
        try:
            if not src.is_file() or _is_protected_vault_file(src, protected):
                return
            st = src.stat()
            if check_readable:
                with open(src, "rb"):
                    pass
        except OSError:
            vault_obj.skipped += 1
            return
        e = Entry(vault_obj.next_id, _unique_vault_rel(taken, rel), False, st.st_size, st.st_mtime, src=src)
        vault_obj.next_id += 1
        new.append(e)

    for it in items:
        it = Path(it)
        if it.is_dir():
            root = _unique_vault_rel(taken, join(dest, safe_name(it.name)))
            try:
                root_mtime = it.stat().st_mtime
            except OSError:
                root_mtime = time.time()
            new.append(Entry(vault_obj.next_id, root, True, mtime=root_mtime))
            vault_obj.next_id += 1
            dir_map = {".": root}
            for dp, dn, fn in os.walk(it):
                rel = Path(dp).relative_to(it).as_posix()
                if rel == ".":
                    base = root
                else:
                    par_rel, _, cur_nm = rel.rpartition("/")
                    par_base = dir_map.get(par_rel or ".", root)
                    base = _unique_vault_rel(taken, join(par_base, safe_name(cur_nm)))
                    dir_map[rel] = base
                    try:
                        mt = Path(dp).stat().st_mtime
                    except OSError:
                        mt = time.time()
                    new.append(Entry(vault_obj.next_id, base, True, mtime=mt))
                    vault_obj.next_id += 1
                dn.sort()
                for f in sorted(fn):
                    add_file(Path(dp) / f, join(base, safe_name(f)))
        else:
            add_file(it, join(dest, safe_name(it.name)))
    return new


def embed_vault_into_file(vault_path, carrier_path, out_path, method="polyglot", cancel=None):
    vault_p, car_p, out_p = Path(vault_path), Path(carrier_path), Path(out_path)
    if not vault_p.is_file() or not car_p.is_file():
        raise VaultError("Missing source vault or carrier file")
    if vault_p.resolve() == out_p.resolve():
        raise VaultError("Output path cannot overwrite the source vault file.")
    if cancel is not None and cancel.is_set():
        raise Cancelled()
    if method == "png_lsb":
        vbytes = vault_p.read_bytes()
        if cancel is not None and cancel.is_set():
            raise Cancelled()
        _encode_png_lsb_bytes(car_p, vbytes, out_p)
        return str(out_p)
    # EOF Polyglot (ISO BMFF MP4/MOV/M4V icin 64-bit 'free' box sarmalama) + POLY_FOOTER
    # Eger tasiyicide zaten bir polyglot varsa once gercek tasiyici boyutunu al
    existing = _detect_polyglot_footer(car_p)
    car_size = _clean_carrier_size(car_p, existing[0], existing[1]) if existing else car_p.stat().st_size
    use_mp4_free = _is_isobmff_carrier(car_p, car_size)
    v_size = vault_p.stat().st_size
    tmp = out_p.with_name(f"{out_p.name}.{secrets.token_hex(4)}.tmp")
    try:
        with open(tmp, "wb") as out:
            with open(car_p, "rb") as fc:
                _copy_bytes(fc, out, car_size, cancel=cancel)
            if use_mp4_free:
                box_size = MP4_FREE_BOX_HDR_SIZE + v_size + POLY_FOOTER_SIZE
                out.write(MP4_FREE_BOX_MAGIC + struct.pack(">Q", box_size))
                v_off = car_size + MP4_FREE_BOX_HDR_SIZE
            else:
                v_off = car_size
            with open(vault_p, "rb") as fv:
                _copy_bytes(fv, out, v_size, cancel=cancel)
            out.write(struct.pack(POLY_FOOTER_FMT, v_off, v_size, POLY_FOOTER_MAGIC))
            out.flush()
            os.fsync(out.fileno())
        retry(lambda: os.replace(tmp, out_p))
        return str(out_p)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _atomic_copy_slice(src_p: Path, out_p: Path, offset: int, length: int, cancel=None) -> None:
    out_p.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_p.with_name(f"{out_p.name}.{secrets.token_hex(4)}.tmp")
    try:
        with open(src_p, "rb") as fc, open(tmp, "wb") as out:
            fc.seek(offset)
            _copy_bytes(fc, out, length, cancel=cancel)
            out.flush()
            os.fsync(out.fileno())
        retry(lambda: os.replace(tmp, out_p))
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _atomic_write_bytes(out_p: Path, data: bytes) -> None:
    out_p.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_p.with_name(f"{out_p.name}.{secrets.token_hex(4)}.tmp")
    try:
        with open(tmp, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        retry(lambda: os.replace(tmp, out_p))
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def extract_vault_from_carrier(carrier_path, out_vault_path, cancel=None):
    """Extract an embedded .avlt payload from a polyglot or PNG LSB carrier."""
    if cancel is not None and cancel.is_set():
        raise Cancelled()
    car_p, out_p = Path(carrier_path), Path(out_vault_path)
    if not car_p.is_file():
        raise VaultError(T("not_vault"))
    poly = _detect_polyglot_footer(car_p)
    if poly is not None:
        csize, vsize = poly
        _atomic_copy_slice(car_p, out_p, csize, vsize, cancel=cancel)
        return "polyglot"
    lsb = _extract_png_lsb_bytes(car_p)
    if cancel is not None and cancel.is_set():
        raise Cancelled()
    if lsb is not None:
        _atomic_write_bytes(out_p, lsb)
        return "png_lsb"
    raise VaultError(T("not_vault"))


def strip_vault_from_carrier(carrier_path, out_clean_path):
    """Remove appended EOF polyglot vault and footer to recover the clean carrier."""
    car_p, out_p = Path(carrier_path), Path(out_clean_path)
    if not car_p.is_file():
        raise VaultError(T("not_vault"))
    poly = _detect_polyglot_footer(car_p)
    if poly is not None:
        csize, vsize = poly
        clean_size = _clean_carrier_size(car_p, csize, vsize)
        _atomic_copy_slice(car_p, out_p, 0, clean_size)
        return "polyglot"
    if _extract_png_lsb_bytes(car_p) is not None:
        raise VaultError(T("strip_polyglot_only"))
    raise VaultError(T("not_vault"))


def is_vault_locked(v) -> bool:
    """Return True if a Vault or ArchiveVault instance is None, wiped, or locked."""
    if v is None:
        return True
    if getattr(v, "is_archive", False):
        return bool(getattr(v, "_wiped", False))
    return getattr(v, "aes", None) is None


# ---------------------------------------------------------------------------
# Vault (AVLT4 + Carrier Backing)
# ---------------------------------------------------------------------------
class Vault:
    def __init__(self, path):
        self.path = Path(path)
        self.version = 4
        self.log_n = LOG_N
        self.hdr = b""
        self.vsalt = b""
        self.master_key = None
        self.aes = None
        self.hint = ""
        self.entries: list[Entry] = []
        self.next_id = 1
        self.skipped = 0
        self.read_only = False
        self.is_archive = False
        # Carrier destegi (standalone: base_off=0, carrier_mode=None)
        self.carrier_mode = None  # None | "polyglot" | "png_lsb"
        self.base_off = 0
        self._mp4_free_carrier = False
        self._lsb_tmp: Path | None = None
        self._io_lock = threading.RLock()
        self._streams = weakref.WeakSet()
        self._rev = 0
        self._index_off = 0
        self._thumb_store: dict[str, str] = {}
        self._thumbs_dirty = False
        self.compression_mode = "smart"

    def _prune_thumb_store(self, valid_ids: set[int]):
        if not self._thumb_store:
            return
        for k in list(self._thumb_store):
            try:
                eid_s, _ = k.split(":", 1)
                if int(eid_s) not in valid_ids:
                    self._thumb_store.pop(k, None)
            except (ValueError, TypeError):
                self._thumb_store.pop(k, None)

    def get_cached_thumb(self, eid: int, px: int) -> bytes | None:
        with self._io_lock:
            val = self._thumb_store.get(f"{int(eid)}:{int(px)}")
            if not val:
                return None
            try:
                return base64.b64decode(val.encode("ascii"), validate=True)
            except Exception:
                return None

    def put_cached_thumb(self, eid: int, px: int, data: bytes) -> bool:
        if not data or len(data) > 128 * 1024:
            return False
        with self._io_lock:
            if (
                self.version != 4
                or self.read_only
                or self.aes is None
                or self.carrier_mode not in (None, "polyglot")
            ):
                return False
            key = f"{int(eid)}:{int(px)}"
            b64 = base64.b64encode(data).decode("ascii")
            if self._thumb_store.get(key) == b64:
                return False
            self._thumb_store.pop(key, None)
            self._thumb_store[key] = b64
            while len(self._thumb_store) > 512:
                self._thumb_store.pop(next(iter(self._thumb_store)), None)
            self._thumbs_dirty = True
            return True

    def flush_thumb_cache(self) -> bool:
        with self._io_lock:
            if (
                not self._thumbs_dirty
                or self.version != 4
                or self.read_only
                or self.aes is None
                or self.carrier_mode not in (None, "polyglot")
                or self._index_off < HDR4_TOTAL
            ):
                return False
            target_p = self.backing_path
            if not target_p.is_file():
                return False
            v_off = self.base_off if self.carrier_mode == "polyglot" else 0
            tail_reserve = TRAILER_SIZE + (POLY_FOOTER_SIZE if self.carrier_mode == "polyglot" else 0)
            valid_ids = {int(e.id) for e in self.entries if not e.is_dir}
            self._prune_thumb_store(valid_ids)
            doc = {"next_id": self.next_id, "entries": [e.to_json() for e in self.entries]}
            if self._thumb_store:
                doc["thumbs"] = dict(self._thumb_store)
            blob = _seal(
                self.aes,
                self._index_aad(),
                zlib.compress(json.dumps(doc, ensure_ascii=False).encode("utf-8"), 6),
            )
            tmp = target_p.with_name(f"{target_p.name}.{secrets.token_hex(4)}.tmp")
            try:
                with open(target_p, "rb") as f_in:
                    f_in.seek(0, os.SEEK_END)
                    fsz = f_in.tell()
                    if fsz < v_off + self._index_off + tail_reserve:
                        return False
                    f_in.seek(fsz - tail_reserve)
                    cur_idx, tm = struct.unpack(TRAILER_FMT, f_in.read(TRAILER_SIZE))
                    if cur_idx != self._index_off or tm != TRAILER4_MAGIC:
                        return False
                    f_in.seek(0)
                    with open(tmp, "wb") as out:
                        _copy_bytes(f_in, out, v_off + self._index_off, raise_on_eof=True)
                        out.write(blob)
                        out.write(struct.pack(TRAILER_FMT, self._index_off, TRAILER4_MAGIC))
                        if self.carrier_mode == "polyglot":
                            v_size = out.tell() - v_off
                            _finish_polyglot_out(out, v_off, v_size, self._mp4_free_carrier)
                        out.flush()
                        os.fsync(out.fileno())
                self._release_active_streams()
                if self.carrier_mode == "png_lsb":
                    _encode_png_lsb_bytes(self.path, tmp.read_bytes(), self.path)
                    retry(lambda: os.replace(tmp, target_p))
                else:
                    retry(lambda: os.replace(tmp, target_p))
            except (OSError, CarrierCapacityError, VaultError):
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
                return False
            except BaseException:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
                raise
            self._thumbs_dirty = False
            return True

    @property
    def backing_path(self):
        return self._lsb_tmp if self.carrier_mode == "png_lsb" and self._lsb_tmp is not None else self.path

    @property
    def format_label(self) -> str:
        """Short format tag for native AVLT4 vaults."""
        return "AVLT4"

    @classmethod
    def peek_info(cls, path):
        """Parola sormadan dosya turunu ve AVLT4 parola ipucunu okur."""
        p = Path(path)
        info = {"kind": None, "hint": "", "carrier_mode": None, "base_off": 0, "size": 0, "encrypted": True}
        try:
            if not p.is_file():
                return info
            sz = p.stat().st_size
            info["size"] = sz
            ext = p.suffix.lower()
            if ext in ARCHIVE_EXT:
                info["kind"] = ext.lstrip(".")
                info["encrypted"] = False
                if ext == ".zip":
                    try:
                        with zipfile.ZipFile(p, "r") as zf:
                            info["encrypted"] = any(bool(i.flag_bits & 0x1) and not i.is_dir() for i in zf.infolist())
                    except Exception:
                        pass
                elif ext == ".7z" and HAS_7Z:
                    try:
                        with py7zr.SevenZipFile(p, mode="r") as szf:
                            info["encrypted"] = bool(szf.needs_password())
                    except Exception:
                        info["encrypted"] = True
                elif ext == ".rar":
                    unrar = locate_unrar()
                    if HAS_RARFILE:
                        try:
                            with rarfile.RarFile(p, "r") as rf:
                                info["encrypted"] = bool(rf.needs_password())
                        except Exception:
                            info["encrypted"] = True
                    elif unrar:
                        try:
                            pr = subprocess.run([unrar, "t", "-inul", "-y", "-p-", str(p)], capture_output=True,
                                                stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
                            if pr.returncode == 11:
                                info["encrypted"] = True
                        except Exception:
                            pass
                return info
            with open(p, "rb") as f:
                m8 = f.read(8)
                if m8 == MAGIC_V4 and sz >= HDR4_TOTAL + TRAILER_SIZE:
                    f.seek(0)
                    meta = _unpack_v4_header_meta(f.read(HDR4_TOTAL))
                    info.update({"kind": "avlt4", "hint": meta["hint"]})
                    return info
            poly = _detect_polyglot_footer(p)
            if poly is not None:
                csize, vsize = poly
                with open(p, "rb") as f:
                    f.seek(csize)
                    pm8 = f.read(8)
                    if pm8 == MAGIC_V4 and vsize >= HDR4_TOTAL + TRAILER_SIZE:
                        f.seek(csize)
                        meta = _unpack_v4_header_meta(f.read(HDR4_TOTAL))
                        info.update({"kind": "avlt4", "hint": meta["hint"], "carrier_mode": "polyglot", "base_off": csize})
                        return info
            if ext == ".png" and HAS_PIL:
                lsb = _extract_png_lsb_bytes(p)
                if lsb is not None:
                    if lsb[:8] == MAGIC_V4 and len(lsb) >= HDR4_TOTAL + TRAILER_SIZE:
                        meta = _unpack_v4_header_meta(lsb[:HDR4_TOTAL])
                        info.update({"kind": "avlt4", "hint": meta["hint"], "carrier_mode": "png_lsb"})
                        return info
        except Exception:
            pass
        return info

    @classmethod
    def create(cls, path, password, log_n=LOG_N, hint=""):
        if not password:
            raise VaultError(T("pw_empty"))
        ln = int(log_n)
        if not MIN_LOG_N <= ln <= MAX_LOG_N:
            raise VaultError(f"log_n must be between {MIN_LOG_N} and {MAX_LOG_N}, got {ln}")
        v = cls(path)
        v.version = 4
        v.log_n = ln
        v.hint = str(hint or "").strip()
        kdf_salt, vsalt = secrets.token_bytes(16), secrets.token_bytes(16)
        v.vsalt = vsalt
        v.master_key = bytearray(secrets.token_bytes(32))
        v.aes = AESGCM(bytes(v.master_key))
        v.hdr = _pack_v4_header(v.log_n, kdf_salt, vsalt, bytes(v.master_key), password, v.hint)
        v._commit([])
        return v

    @classmethod
    def open(cls, path, password):
        p = Path(path)
        v = cls(p)
        try:
            with open(p, "rb") as f:
                file_total = os.fstat(f.fileno()).st_size
                m8 = f.read(8)
            base_off, vault_len = 0, file_total
            if m8 != MAGIC_V4:
                poly = _detect_polyglot_footer(p)
                if poly is not None:
                    base_off, vault_len = poly
                    v.carrier_mode = "polyglot"
                    v.base_off = base_off
                    v._mp4_free_carrier = _has_mp4_free_box_prefix(p, base_off, vault_len)
                elif p.suffix.lower() == ".png":
                    lsb = _extract_png_lsb_bytes(p)
                    if lsb is not None:
                        v.carrier_mode = "png_lsb"
                        fd, tmp_name = tempfile.mkstemp(prefix="av_lsb_", suffix=".avlt")
                        os.close(fd)
                        tmp_p = Path(tmp_name)
                        _chmod_private(tmp_p)
                        tmp_p.write_bytes(lsb)
                        v._lsb_tmp = tmp_p
                        _register_lsb_tmp(tmp_p)
                        base_off, vault_len = 0, len(lsb)
                    else:
                        raise VaultError(T("not_vault"))
                else:
                    raise VaultError(T("not_vault"))

            v._open_stream(v.backing_path, base_off, vault_len, password)
        except BaseException:
            v.wipe()
            raise
        return v

    def _open_stream(self, file_path, base_off, vault_len, password):
        try:
            with open(file_path, "rb") as f:
                f.seek(base_off)
                m8 = f.read(8)
                f.seek(base_off)
                if m8 == MAGIC_V4:
                    if vault_len < HDR4_TOTAL + TRAILER_SIZE:
                        raise VaultError(T("not_vault"))
                    raw_hdr = f.read(HDR4_TOTAL)
                    meta = _unpack_v4_header_meta(raw_hdr)
                    self.version = 4
                    self.log_n = int(meta["log_n"])
                    self.hdr = raw_hdr
                    self.vsalt = meta["vsalt"]
                    self.hint = meta["hint"]
                    f.seek(base_off + vault_len - TRAILER_SIZE)
                    idx_off, tm = struct.unpack(TRAILER_FMT, f.read(TRAILER_SIZE))
                    if tm != TRAILER4_MAGIC or not HDR4_TOTAL <= idx_off <= vault_len - TRAILER_SIZE - 4 - NONCE_LEN - TAG_LEN:
                        raise VaultError(T("corrupt"))
                    meta_aad_tail = meta["vsalt"] + struct.pack(">H", len(meta["meta_bytes"])) + meta["meta_bytes"]
                    kek = derive_key(password, meta["kdf_salt"], meta["log_n"], meta["vsalt"], info=b"anemovault-v4-kek")
                    slot_aad = b"AVLT4-MK" + meta_aad_tail
                    try:
                        mk = AESGCM(kek).decrypt(meta["slot_nonce"], meta["slot_ct"], slot_aad)
                    except InvalidTag:
                        raise WrongPassword(T("wrong_pw")) from None
                    if len(mk) != 32:
                        raise VaultError(T("corrupt"))
                    self.master_key = bytearray(mk)
                    self.aes = AESGCM(bytes(self.master_key))
                    f.seek(base_off + idx_off)
                    (n,) = struct.unpack(">I", f.read(4))
                    max_n = vault_len - TRAILER_SIZE - idx_off - 4 - NONCE_LEN
                    if n < TAG_LEN or n > max_n:
                        raise VaultError(T("corrupt"))
                    nonce, ct = f.read(NONCE_LEN), f.read(n)
                    if len(nonce) != NONCE_LEN or len(ct) != n:
                        raise VaultError(T("corrupt"))
                    try:
                        blob = self.aes.decrypt(nonce, ct, MAGIC_V4 + self.vsalt + b"INDEX4")
                    except InvalidTag:
                        raise VaultError(T("corrupt")) from None
                    hdr_min = HDR4_TOTAL
                else:
                    raise VaultError(T("not_vault"))

                try:
                    doc = json.loads(_zlib_decompress_limited(blob, MAX_INDEX_DECOMPRESSED).decode("utf-8"))
                    self.entries = [Entry.from_json(d) for d in doc["entries"]]
                    self.next_id = int(doc["next_id"])
                    self._index_off = idx_off
                    self._thumb_store = {}
                    raw_thumbs = doc.get("thumbs")
                    if isinstance(raw_thumbs, dict):
                        valid_ids = {int(e.id) for e in self.entries if not e.is_dir}
                        for tk, tv in raw_thumbs.items():
                            if isinstance(tv, str) and len(self._thumb_store) < 512:
                                self._thumb_store[str(tk)] = tv
                        self._prune_thumb_store(valid_ids)
                    self._thumbs_dirty = False
                except (ValueError, KeyError, TypeError, zlib.error):
                    raise VaultError(T("corrupt")) from None
                for e in self.entries:
                    if not e.is_dir and e.length:
                        if not (hdr_min <= e.off and e.off + e.length <= idx_off):
                            raise VaultError(T("corrupt"))
                        if e.comp not in (0, 1):
                            raise VaultError(T("corrupt"))
                        if e.comp == 1 and (not e.chunk_lens or len(e.chunk_lens) != e.nchunks or sum(e.chunk_lens) != e.length):
                            raise VaultError(T("corrupt"))
        except (OSError, struct.error) as exc:
            raise VaultError(str(exc)) from None

    def wipe(self):
        with self._io_lock:
            old_aes = self.aes
            old_mk = self.master_key
            self.aes = None
            self.master_key = None
            if hasattr(old_aes, "wipe"):
                try:
                    old_aes.wipe()
                except Exception:
                    pass
            if isinstance(old_mk, bytearray):
                secure_zero(old_mk)
            self.entries = []
            self._index_off = 0
            self._thumb_store.clear()
            self._thumbs_dirty = False
            self._rev += 1
            self._release_active_streams()
            if self._lsb_tmp is not None:
                lsb_p = self._lsb_tmp
                _unregister_lsb_tmp(lsb_p)
                try:
                    secure_delete(lsb_p)
                except OSError:
                    try:
                        lsb_p.unlink(missing_ok=True)
                    except OSError:
                        pass
                self._lsb_tmp = None

    def _aad(self, eid, idx, last):
        return MAGIC_V4 + self.vsalt + struct.pack(">QQB", eid, idx, 1 if last else 0)

    def _index_aad(self):
        return MAGIC_V4 + self.vsalt + b"INDEX4"

    def _trailer_magic(self):
        return TRAILER4_MAGIC

    def verify_password(self, password):
        """Mevcut kasa parolasini dogrular (parola degistirme oncesi)."""
        if self.master_key is None:
            return False
        meta = _unpack_v4_header_meta(self.hdr)
        kek = derive_key(password, meta["kdf_salt"], meta["log_n"], meta["vsalt"], info=b"anemovault-v4-kek")
        slot_aad = b"AVLT4-MK" + meta["vsalt"] + struct.pack(">H", len(meta["meta_bytes"])) + meta["meta_bytes"]
        try:
            mk = AESGCM(kek).decrypt(meta["slot_nonce"], meta["slot_ct"], slot_aad)
            return hmac.compare_digest(mk, bytes(self.master_key))
        except InvalidTag:
            return False

    def change_password(self, old_password, new_password, new_hint=None, prog=None, cancel=None, rotate_master_key: bool = True):
        """AVLT4 icin master-key rotasyonu (veya opsiyonel baslik yenileme) ile parola degistirir."""
        with self._io_lock:
            if self.read_only:
                raise VaultError(T("read_only_arch"))
            if self.aes is None or self.master_key is None:
                raise VaultError("Vault is locked")
            if not new_password:
                raise VaultError(T("pw_empty"))
            if not self.verify_password(old_password):
                raise WrongPassword(T("old_pw_wrong"))
            hint_val = self.hint if new_hint is None else str(new_hint).strip()
            new_kdf_salt = secrets.token_bytes(16)
            log_n = getattr(self, "log_n", LOG_N)
            if not rotate_master_key:
                new_hdr = _pack_v4_header(log_n, new_kdf_salt, self.vsalt, bytes(self.master_key), new_password, hint_val)
                src_p = self.backing_path
                tmp = src_p.with_name(f"{src_p.name}.{secrets.token_hex(4)}.hdr.tmp")
                v_off = self.base_off if self.carrier_mode == "polyglot" else 0
                try:
                    with open(src_p, "rb") as f_in, open(tmp, "wb") as out:
                        if v_off > 0:
                            _copy_bytes(f_in, out, v_off, raise_on_eof=True, cancel=cancel)
                        out.write(new_hdr)
                        f_in.seek(v_off + HDR4_TOTAL)
                        rem = os.fstat(f_in.fileno()).st_size - (v_off + HDR4_TOTAL)
                        if rem > 0:
                            _copy_bytes(f_in, out, rem, raise_on_eof=True, cancel=cancel)
                        out.flush()
                        os.fsync(out.fileno())
                    self._release_active_streams()
                    if self.carrier_mode == "png_lsb":
                        _encode_png_lsb_bytes(self.path, tmp.read_bytes(), self.path)
                        retry(lambda: os.replace(tmp, self._lsb_tmp))
                    else:
                        retry(lambda: os.replace(tmp, self.path))
                    self.hdr = new_hdr
                    self.hint = hint_val
                    self.log_n = log_n
                    self._rev += 1
                except BaseException:
                    tmp.unlink(missing_ok=True)
                    raise
            else:
                # AVLT4 master-key rotasyonu (yeni random master_key ile yeniden sifreleme)
                new_vsalt = secrets.token_bytes(16)
                new_mk = bytearray(secrets.token_bytes(32))
                new_aes = AESGCM(bytes(new_mk))
                new_hdr = _pack_v4_header(log_n, new_kdf_salt, new_vsalt, bytes(new_mk), new_password, hint_val)
                src_p = self.backing_path
                tmp = src_p.with_name(f"{src_p.name}.{secrets.token_hex(4)}.mig")
                v_off = self.base_off if self.carrier_mode == "polyglot" else 0
                files = [e for e in self.entries if not e.is_dir]
                if prog is not None:
                    prog.set_total(sum(e.size for e in files))
                try:
                    new_entries = []
                    with open(src_p, "rb") as f_in, open(tmp, "wb") as out:
                        if v_off > 0:
                            f_in.seek(0)
                            _copy_bytes(f_in, out, v_off, raise_on_eof=True, cancel=cancel)
                        out.write(new_hdr)
                        for e in self.entries:
                            if cancel is not None and cancel.is_set():
                                raise Cancelled()
                            c = copy.copy(e)
                            if c.is_dir:
                                c.off = c.length = c.nchunks = c.comp = 0
                                c.chunk_lens = None
                            elif c.nchunks > 0:
                                c.off = out.tell() - v_off
                                f_in.seek(v_off + e.off)
                                clens = [] if e.comp == 1 else None
                                for idx in range(e.nchunks):
                                    if cancel is not None and cancel.is_set():
                                        raise Cancelled()
                                    last = idx == e.nchunks - 1
                                    pt = self._read_chunk(f_in, e.id, idx, last, comp=e.comp)
                                    aad4 = MAGIC_V4 + new_vsalt + struct.pack(">QQB", c.id, idx, 1 if last else 0)
                                    payload = zlib.compress(pt, 6) if e.comp == 1 else pt
                                    rec = _seal(new_aes, aad4, payload)
                                    out.write(rec)
                                    if clens is not None:
                                        clens.append(len(rec))
                                    if prog is not None:
                                        prog.add(len(pt))
                                end_pos = out.tell() - v_off
                                c.length = end_pos - c.off
                                c.chunk_lens = clens
                            else:
                                c.off = out.tell() - v_off
                                c.comp = 0
                                c.chunk_lens = None
                            new_entries.append(c)
                        idx_off = out.tell() - v_off
                        self._prune_thumb_store({int(x.id) for x in new_entries if not x.is_dir})
                        doc_obj = {"next_id": self.next_id, "entries": [x.to_json() for x in new_entries]}
                        if self._thumb_store:
                            doc_obj["thumbs"] = dict(self._thumb_store)
                        doc = json.dumps(doc_obj, ensure_ascii=False).encode("utf-8")
                        out.write(_seal(new_aes, MAGIC_V4 + new_vsalt + b"INDEX4", zlib.compress(doc, 6)))
                        out.write(struct.pack(TRAILER_FMT, idx_off, TRAILER4_MAGIC))
                        if self.carrier_mode == "polyglot":
                            vsz = out.tell() - v_off
                            _finish_polyglot_out(out, v_off, vsz, self._mp4_free_carrier)
                        out.flush()
                        os.fsync(out.fileno())
                    self._release_active_streams()
                    if self.carrier_mode == "png_lsb":
                        _encode_png_lsb_bytes(self.path, tmp.read_bytes(), self.path)
                        retry(lambda: os.replace(tmp, self._lsb_tmp))
                    else:
                        retry(lambda: os.replace(tmp, self.path))
                    old_aes = self.aes
                    old_mk = self.master_key
                    self.version = 4
                    self.log_n = log_n
                    self.hdr = new_hdr
                    self.vsalt = new_vsalt
                    self.master_key = new_mk
                    self.aes = new_aes
                    self.hint = hint_val
                    self.entries = new_entries
                    self._index_off = idx_off
                    self._thumbs_dirty = False
                    self._rev += 1
                    if hasattr(old_aes, "wipe"):
                        try:
                            old_aes.wipe()
                        except Exception:
                            pass
                    if isinstance(old_mk, bytearray):
                        secure_zero(old_mk)
                except BaseException:
                    tmp.unlink(missing_ok=True)
                    raise

    def _release_active_streams(self):
        for st in list(self._streams):
            try:
                st.release_handle()
            except Exception:
                pass

    def _commit(self, entries, prog=None, cancel=None):
        with self._io_lock:
            if self.read_only:
                raise VaultError(T("read_only_arch"))
            if self.aes is None:
                raise VaultError("Vault is locked")
            new = [copy.copy(e) for e in entries]
            committed = []
            target_p = self.backing_path
            tmp = target_p.with_name(f"{target_p.name}.{secrets.token_hex(4)}.tmp")
            old = None
            v_off = self.base_off if self.carrier_mode == "polyglot" else 0
            try:
                if prog is not None:
                    prog.set_total(
                        sum(e.size for e in new if e.src or e.raw_data is not None)
                        + sum(e.length for e in new if not e.src and e.raw_data is None and not e.is_dir)
                    )
                if target_p.exists() and (v_off > 0 or any(e.length and not e.src and e.raw_data is None for e in new)):
                    old = open(target_p, "rb")
                with open(tmp, "wb") as out:
                    if v_off > 0:
                        old.seek(0)
                        _copy_bytes(old, out, v_off, raise_on_eof=True, cancel=cancel)
                    out.write(self.hdr)
                    for e in new:
                        if cancel is not None and cancel.is_set():
                            raise Cancelled()
                        if prog is not None:
                            prog.set_label(e.path)
                        if e.is_dir:
                            e.off = e.length = e.nchunks = 0
                        elif e.src is not None or e.raw_data is not None:
                            if not self._encrypt_into(out, e, prog, cancel, v_off=v_off):
                                self.skipped += 1
                                continue
                        elif e.length:
                            o = out.tell() - v_off
                            old.seek(v_off + e.off)
                            left = e.length
                            while left > 0:
                                if cancel is not None and cancel.is_set():
                                    raise Cancelled()
                                b = old.read(min(left, 4 << 20))
                                if not b:
                                    raise VaultError(T("corrupt"))
                                out.write(b)
                                left -= len(b)
                                if prog is not None:
                                    prog.add(len(b))
                            e.off = o
                        else:
                            e.off = out.tell() - v_off
                        committed.append(e)
                    idx_off = out.tell() - v_off
                    self._prune_thumb_store({int(e.id) for e in committed if not e.is_dir})
                    doc_obj = {"next_id": self.next_id, "entries": [e.to_json() for e in committed]}
                    if self._thumb_store:
                        doc_obj["thumbs"] = dict(self._thumb_store)
                    doc = json.dumps(doc_obj, ensure_ascii=False).encode("utf-8")
                    out.write(_seal(self.aes, self._index_aad(), zlib.compress(doc, 6)))
                    out.write(struct.pack(TRAILER_FMT, idx_off, self._trailer_magic()))
                    if self.carrier_mode == "polyglot":
                        v_size = out.tell() - v_off
                        _finish_polyglot_out(out, v_off, v_size, self._mp4_free_carrier)
                    out.flush()
                    os.fsync(out.fileno())
                if old is not None:
                    old.close()
                    old = None
                self._release_active_streams()
                if self.carrier_mode == "png_lsb":
                    _encode_png_lsb_bytes(self.path, tmp.read_bytes(), self.path)
                    retry(lambda: os.replace(tmp, target_p))
                else:
                    retry(lambda: os.replace(tmp, target_p))
            except BaseException:
                if old is not None:
                    old.close()
                try:
                    tmp.unlink()
                except OSError:
                    pass
                raise
            self.entries = committed
            self._index_off = idx_off
            self._thumbs_dirty = False
            self._rev += 1

    def optimize_compression(self, mode: str | None = None, prog=None, cancel=None) -> dict:
        """Rewrite vault entries in-place to apply (or strip) lossless zlib chunk compression."""
        with self._io_lock:
            if self.read_only:
                raise VaultError(T("read_only_arch"))
            if self.aes is None or self.version != 4:
                raise VaultError("Vault must be an unlocked AVLT4 vault")
            eff_mode = mode if mode in ("off", "smart", "aggressive") else self.compression_mode
            ratio_thresh = 0.95 if eff_mode == "smart" else 0.97
            target_p = self.backing_path
            before_bytes = target_p.stat().st_size if target_p.exists() else 0
            tmp = target_p.with_name(f"{target_p.name}.{secrets.token_hex(4)}.opt")
            old = None
            v_off = self.base_off if self.carrier_mode == "polyglot" else 0
            new = [copy.copy(e) for e in self.entries]
            changed_files = 0
            try:
                if prog is not None:
                    prog.set_total(sum(max(e.length, e.size) for e in new if not e.is_dir))
                old = open(target_p, "rb")
                with open(tmp, "wb") as out:
                    if v_off > 0:
                        old.seek(0)
                        _copy_bytes(old, out, v_off, raise_on_eof=True, cancel=cancel)
                    out.write(self.hdr)
                    for e in new:
                        if cancel is not None and cancel.is_set():
                            raise Cancelled()
                        if prog is not None:
                            prog.set_label(e.path)
                        if e.is_dir:
                            e.off = e.length = e.nchunks = e.comp = 0
                            e.chunk_lens = None
                            continue
                        if e.length == 0 or e.nchunks == 0:
                            e.off = out.tell() - v_off
                            e.comp = 0
                            e.chunk_lens = None
                            continue
                        orig_off = e.off
                        orig_len = e.length
                        if eff_mode == "off":
                            if e.comp == 1:
                                e.off = out.tell() - v_off
                                old.seek(v_off + orig_off)
                                for idx in range(e.nchunks):
                                    if cancel is not None and cancel.is_set():
                                        raise Cancelled()
                                    last = idx == e.nchunks - 1
                                    pt = self._read_chunk(old, e.id, idx, last, comp=1)
                                    out.write(_seal(self.aes, self._aad(e.id, idx, last), pt))
                                    if prog is not None:
                                        prog.add(len(pt))
                                e.length = (out.tell() - v_off) - e.off
                                e.comp = 0
                                e.chunk_lens = None
                                changed_files += 1
                            else:
                                e.off = out.tell() - v_off
                                old.seek(v_off + orig_off)
                                _copy_bytes(old, out, orig_len, raise_on_eof=True, cancel=cancel)
                                if prog is not None:
                                    prog.add(orig_len)
                            continue
                        # eff_mode is smart or aggressive
                        if e.comp == 1 or not _should_try_compress(e.path, e.size, eff_mode):
                            e.off = out.tell() - v_off
                            old.seek(v_off + orig_off)
                            _copy_bytes(old, out, orig_len, raise_on_eof=True, cancel=cancel)
                            if prog is not None:
                                prog.add(orig_len)
                            continue
                        old.seek(v_off + orig_off)
                        pt0 = self._read_chunk(old, e.id, 0, e.nchunks == 1, comp=0)
                        z0 = zlib.compress(pt0, 6)
                        if len(z0) < int(len(pt0) * ratio_thresh):
                            e.off = out.tell() - v_off
                            clens = []
                            rec0 = _seal(self.aes, self._aad(e.id, 0, e.nchunks == 1), z0)
                            out.write(rec0)
                            clens.append(len(rec0))
                            if prog is not None:
                                prog.add(len(pt0))
                            for idx in range(1, e.nchunks):
                                if cancel is not None and cancel.is_set():
                                    raise Cancelled()
                                last = idx == e.nchunks - 1
                                pt = self._read_chunk(old, e.id, idx, last, comp=0)
                                rec = _seal(self.aes, self._aad(e.id, idx, last), zlib.compress(pt, 6))
                                out.write(rec)
                                clens.append(len(rec))
                                if prog is not None:
                                    prog.add(len(pt))
                            e.length = (out.tell() - v_off) - e.off
                            e.comp = 1
                            e.chunk_lens = clens
                            changed_files += 1
                        else:
                            e.off = out.tell() - v_off
                            old.seek(v_off + orig_off)
                            _copy_bytes(old, out, orig_len, raise_on_eof=True, cancel=cancel)
                            if prog is not None:
                                prog.add(orig_len)
                    idx_off = out.tell() - v_off
                    self._prune_thumb_store({int(x.id) for x in new if not x.is_dir})
                    doc_obj = {"next_id": self.next_id, "entries": [x.to_json() for x in new]}
                    if self._thumb_store:
                        doc_obj["thumbs"] = dict(self._thumb_store)
                    doc = json.dumps(doc_obj, ensure_ascii=False).encode("utf-8")
                    out.write(_seal(self.aes, self._index_aad(), zlib.compress(doc, 6)))
                    out.write(struct.pack(TRAILER_FMT, idx_off, self._trailer_magic()))
                    if self.carrier_mode == "polyglot":
                        v_size = out.tell() - v_off
                        _finish_polyglot_out(out, v_off, v_size, self._mp4_free_carrier)
                    out.flush()
                    os.fsync(out.fileno())
                if old is not None:
                    old.close()
                    old = None
                self._release_active_streams()
                if self.carrier_mode == "png_lsb":
                    _encode_png_lsb_bytes(self.path, tmp.read_bytes(), self.path)
                    retry(lambda: os.replace(tmp, target_p))
                else:
                    retry(lambda: os.replace(tmp, target_p))
            except BaseException:
                if old is not None:
                    old.close()
                try:
                    tmp.unlink()
                except OSError:
                    pass
                raise
            self.entries = new
            self._index_off = idx_off
            self._thumbs_dirty = False
            self._rev += 1
            after_bytes = target_p.stat().st_size if target_p.exists() else before_bytes
            return {
                "before_bytes": before_bytes,
                "after_bytes": after_bytes,
                "saved_bytes": max(0, before_bytes - after_bytes),
                "compressed_files": changed_files,
                "mode": eff_mode,
            }

    def _encrypt_into(self, out, e, prog, cancel, v_off=0):
        mode = getattr(self, "compression_mode", "smart")
        ratio_thresh = 0.95 if mode == "smart" else 0.97
        if e.raw_data is not None:
            mv = memoryview(e.raw_data)
            e.off, e.nchunks, total = out.tell() - v_off, 0, len(mv)
            try_comp = _should_try_compress(e.path, total, mode)
            use_comp = False
            clens: list[int] = []
            sha = hashlib.sha256()
            pos = 0
            while pos < total:
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                nxt_pos = min(pos + CHUNK, total)
                cur = bytes(mv[pos:nxt_pos])
                sha.update(cur)
                last = (nxt_pos >= total)
                payload = cur
                if try_comp:
                    if e.nchunks == 0:
                        z0 = zlib.compress(cur, 6)
                        if len(z0) < int(len(cur) * ratio_thresh):
                            use_comp = True
                            payload = z0
                    elif use_comp:
                        payload = zlib.compress(cur, 6)
                rec = _seal(self.aes, self._aad(e.id, e.nchunks, last), payload)
                out.write(rec)
                if use_comp:
                    clens.append(len(rec))
                if prog is not None:
                    prog.add(len(cur))
                e.nchunks += 1
                pos = nxt_pos
            e.size = total
            e.sha = sha.hexdigest()
            e.mtime = e.mtime or time.time()
            e.length = (out.tell() - v_off) - e.off
            e.comp = 1 if use_comp else 0
            e.chunk_lens = clens if use_comp else None
            e.src = None
            e.raw_data = None
            return True
        try:
            st = e.src.stat()
            f = open(e.src, "rb")
        except OSError:
            return False
        with f:
            e.off, e.nchunks, total = out.tell() - v_off, 0, 0
            try_comp = _should_try_compress(e.path, st.st_size, mode)
            use_comp = False
            clens = []
            sha = hashlib.sha256()
            cur = f.read(CHUNK)
            while cur:
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                nxt = f.read(CHUNK) if len(cur) == CHUNK else b""
                sha.update(cur)
                total += len(cur)
                payload = cur
                if try_comp:
                    if e.nchunks == 0:
                        z0 = zlib.compress(cur, 6)
                        if len(z0) < int(len(cur) * ratio_thresh):
                            use_comp = True
                            payload = z0
                    elif use_comp:
                        payload = zlib.compress(cur, 6)
                rec = _seal(self.aes, self._aad(e.id, e.nchunks, not nxt), payload)
                out.write(rec)
                if use_comp:
                    clens.append(len(rec))
                if prog is not None:
                    prog.add(len(cur))
                e.nchunks += 1
                cur = nxt
        e.comp = 1 if use_comp else 0
        e.chunk_lens = clens if use_comp else None
        e.size, e.sha, e.mtime, e.length, e.src = total, sha.hexdigest(), st.st_mtime, (out.tell() - v_off) - e.off, None
        return True

    def _read_chunk(self, f, eid, idx, last, comp=0):
        if self.aes is None:
            raise VaultError("Vault is locked")
        raw = f.read(4)
        if len(raw) < 4:
            raise VaultError(T("corrupt"))
        (n,) = struct.unpack(">I", raw)
        max_allowed = (CHUNK + 512 + TAG_LEN) if comp == 1 else (CHUNK + TAG_LEN)
        if n < TAG_LEN or n > max_allowed:
            raise VaultError(T("corrupt"))
        nonce, ct = f.read(NONCE_LEN), f.read(n)
        if len(nonce) != NONCE_LEN or len(ct) != n:
            raise VaultError(T("corrupt"))
        try:
            data = self.aes.decrypt(nonce, ct, self._aad(eid, idx, last))
        except InvalidTag:
            raise VaultError(T("corrupt")) from None
        if comp == 1:
            try:
                data = _zlib_decompress_limited(data, CHUNK)
            except zlib.error:
                raise VaultError(T("corrupt")) from None
        if not last and len(data) != CHUNK:
            raise VaultError(T("corrupt"))
        return data

    def iter_chunks(self, e, f=None):
        with self._io_lock:
            own = f is None
            f = f or open(self.backing_path, "rb")
            v_off = self.base_off if self.carrier_mode == "polyglot" else 0
            try:
                f.seek(v_off + e.off)
                for i in range(e.nchunks):
                    yield self._read_chunk(f, e.id, i, i == e.nchunks - 1, comp=e.comp)
            finally:
                if own:
                    f.close()

    def plan_add(self, items, dest):
        if self.read_only:
            raise VaultError(T("read_only_arch"))
        with self._io_lock:
            return _plan_add_entries(self, items, dest, check_readable=True)

    def add_bytes(self, rel_path: str, data: bytes, overwrite: bool = True, prog=None, cancel=None) -> Entry:
        """Encrypt and commit in-memory bytes directly into the vault without temp disk files."""
        with self._io_lock:
            if self.read_only:
                raise VaultError(T("read_only_arch"))
            if self.aes is None:
                raise VaultError("Vault is locked")
            srel = safe_rel(rel_path)
            if not srel.parts:
                raise VaultError("Invalid entry path.")
            norm_rel = srel.as_posix()
            par = norm_rel.rpartition("/")[0]
            if overwrite:
                kept = [e for e in self.entries if e.path.strip("/").lower() != norm_rel.lower()]
                final_rel = norm_rel
            else:
                kept = list(self.entries)
                taken = {e.path.lower() for e in kept}
                final_rel = _unique_vault_rel(taken, norm_rel)
            if par:
                existing_dirs = {e.path.strip("/").lower() for e in kept if e.is_dir}
                cur = ""
                for seg in par.split("/"):
                    cur = f"{cur}/{seg}" if cur else seg
                    if cur.lower() not in existing_dirs:
                        kept.append(Entry(self.next_id, cur, True, 0, time.time()))
                        self.next_id += 1
                        existing_dirs.add(cur.lower())
            eid = self.next_id
            self.next_id += 1
            raw = bytes(data)
            ent = Entry(eid, final_rel, False, len(raw), time.time(), raw_data=raw)
            self._commit(kept + [ent], prog, cancel)
            return next((e for e in self.entries if e.id == eid), ent)

    def move_entries(self, src_paths, dest_dir, prog=None, cancel=None):
        """Kasa icindeki oge ve klasorleri hedef klasore tasir (parola tekrar istenmez)."""
        with self._io_lock:
            if self.read_only:
                raise VaultError(T("read_only_arch"))
            updated = _remap_moved_entries(self.entries, src_paths, dest_dir)
            if updated is None:
                return False
            self._commit(updated, prog, cancel)
            return True

    def extract(self, pairs, dest, prog, cancel):
        dest, ok, bad = Path(dest), 0, []
        dest_resolved = dest.resolve()
        prog.set_total(sum(e.size for e, _ in pairs if not e.is_dir))
        with self._io_lock:
            if self.aes is None:
                raise VaultError("Vault is locked")
            with open(self.backing_path, "rb") as f:
                for e, rel in pairs:
                    if cancel.is_set():
                        raise Cancelled()
                    srel = safe_rel(rel)
                    if e.is_dir:
                        if not srel.parts:
                            continue
                        try:
                            dir_target = _validate_extract_path(dest, dest_resolved, srel, check_final=True)
                            dir_target.mkdir(parents=True, exist_ok=True)
                        except (OSError, VaultError):
                            bad.append(e.path)
                        continue
                    rel_target = srel if srel.parts else Path(safe_name(e.name))
                    try:
                        target = _validate_extract_path(dest, dest_resolved, rel_target, check_final=True)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target = unique_path(target)
                        if target.is_symlink() or not target.resolve().is_relative_to(dest_resolved):
                            raise VaultError(f"Unsafe extraction target: {target}")
                    except (OSError, VaultError):
                        bad.append(e.path)
                        continue
                    tmp = target.with_name(f"{target.name}.{secrets.token_hex(4)}.part")
                    prog.set_label(e.path)
                    try:
                        sha = hashlib.sha256()
                        with open(tmp, "wb") as out:
                            for data in self.iter_chunks(e, f):
                                if cancel.is_set():
                                    raise Cancelled()
                                out.write(data)
                                sha.update(data)
                                prog.add(len(data))
                        if e.sha and sha.hexdigest() != e.sha:
                            raise VaultError("sha")
                        retry(lambda: os.replace(tmp, target))
                        if e.mtime and e.mtime > 0:
                            try:
                                os.utime(target, (time.time(), e.mtime))
                            except (OSError, ValueError):
                                pass
                        ok += 1
                    except VaultError:
                        bad.append(e.path)
                        tmp.unlink(missing_ok=True)
                    except BaseException:
                        tmp.unlink(missing_ok=True)
                        raise
        return ok, bad

    def verify(self, entries, prog, cancel):
        files = [e for e in entries if not e.is_dir]
        prog.set_total(sum(e.size for e in files))
        results = []
        with self._io_lock:
            if self.aes is None:
                raise VaultError("Vault is locked")
            with open(self.backing_path, "rb") as f:
                for e in files:
                    if cancel.is_set():
                        raise Cancelled()
                    prog.set_label(e.path)
                    status, got = "ok", ""
                    try:
                        sha = hashlib.sha256()
                        for data in self.iter_chunks(e, f):
                            if cancel.is_set():
                                raise Cancelled()
                            sha.update(data)
                            prog.add(len(data))
                        got = sha.hexdigest()
                        if got != e.sha:
                            status = "modified"
                    except VaultError:
                        status = "corrupt"
                    results.append({"path": e.path, "status": status, "size": e.size, "exp": e.sha, "got": got})
        return results


# ---------------------------------------------------------------------------
# Arsiv Kasasi Adaptoru (.zip, .7z, .rar)
# ---------------------------------------------------------------------------
class _ArchiveEntryStream(io.RawIOBase):
    """Arsiv girdisi icin seekable bellek/gecici akis."""

    def __init__(self, vault, e):
        super().__init__()
        self.v = vault
        self.e = e
        self._data = vault.read_entry_bytes(e)
        self.size = len(self._data)
        self._pos = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self._pos

    def seek(self, offset, whence=io.SEEK_SET):
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self._pos, io.SEEK_END: self.size}[whence]
        self._pos = max(0, min(base + offset, self.size))
        return self._pos

    def readinto(self, b):
        mv = memoryview(b).cast("B")
        take = min(len(mv), self.size - self._pos)
        if take <= 0:
            return 0
        mv[:take] = self._data[self._pos:self._pos + take]
        self._pos += take
        return take

    def readall(self):
        d = self._data[self._pos:]
        self._pos = self.size
        return d

    def close(self):
        self._data = b""
        super().close()


class ArchiveVault:
    """Vault arayuzu ile uyumlu .zip / .7z / .rar arsiv okuyucu & duzenleyici."""

    def __init__(self, path, fmt, password=None):
        self.path = Path(path)
        self.fmt = fmt  # "zip" | "7z" | "rar"
        self.password = password
        self.entries: list[Entry] = []
        self.next_id = 1
        self.skipped = 0
        self.is_archive = True
        self._wiped = False
        self.read_only = (fmt == "rar")
        self.hint = ""
        self.carrier_mode = None
        self.base_off = 0
        self._io_lock = threading.RLock()
        self._raw_map: dict[int, str] = {}  # entry.id -> original archive member name
        self._sha_cache: dict[int, str] = {}

    @classmethod
    def open(cls, path, password=None):
        p = Path(path)
        ext = p.suffix.lower().lstrip(".")
        if ext not in ("zip", "7z", "rar"):
            raise VaultError(T("not_vault"))
        av = cls(p, ext, password)
        av._load()
        return av

    def _load(self):
        self.entries = []
        self._raw_map = {}
        self.next_id = 1
        if self.fmt == "zip":
            self._load_zip()
        elif self.fmt == "7z":
            self._load_7z()
        elif self.fmt == "rar":
            self._load_rar()

    def _zip_cls(self):
        return pyzipper.AESZipFile if HAS_PYZIPPER else zipfile.ZipFile

    def _load_zip(self):
        zcls = self._zip_cls()
        try:
            with zcls(self.path, "r") as zf:
                if self.password is not None:
                    zf.setpassword(self.password.encode("utf-8"))
                infos = zf.infolist()
                needs_pw = any(bool(i.flag_bits & 0x1) and not i.is_dir() for i in infos)
                if needs_pw:
                    first_file = next((i for i in infos if not i.is_dir() and bool(i.flag_bits & 0x1)), None)
                    if first_file is None:
                        first_file = next((i for i in infos if not i.is_dir()), None)
                    if self.password is None:
                        raise PasswordRequired()
                    if first_file is not None:
                        try:
                            with zf.open(first_file, "r") as ftest:
                                ftest.read(64)
                        except RuntimeError as exc:
                            msg = str(exc).lower()
                            if "password" in msg or "encrypted" in msg or "bad" in msg:
                                raise WrongPassword(T("wrong_pw")) from None
                            raise
                        except Exception as exc:
                            msg = str(exc).lower()
                            if "password" in msg or "crc" in msg or "hmac" in msg or "bad" in msg:
                                raise WrongPassword(T("wrong_pw")) from None
                            raise
                seen_paths = set()
                for zi in infos:
                    norm = zi.filename.replace("\\", "/").strip("/")
                    if not norm:
                        continue
                    is_dir = zi.is_dir() or zi.filename.endswith("/")
                    if norm in seen_paths:
                        continue
                    seen_paths.add(norm)
                    try:
                        mt = time.mktime((*zi.date_time, 0, 0, -1))
                    except (OverflowError, ValueError):
                        mt = 0.0
                    eid = self.next_id
                    self.next_id += 1
                    self._raw_map[eid] = zi.filename
                    self.entries.append(Entry(eid, norm, is_dir, 0 if is_dir else int(zi.file_size), mt, sha=""))
        except (PasswordRequired, WrongPassword):
            raise
        except zipfile.BadZipFile:
            raise VaultError(T("corrupt")) from None
        except NotImplementedError as exc:
            if not HAS_PYZIPPER:
                raise VaultError(f"{exc}\n\npip install pyzipper") from None
            raise VaultError(str(exc)) from None
        except OSError as exc:
            raise VaultError(str(exc)) from None

    def _load_7z(self):
        if HAS_7Z:
            try:
                with py7zr.SevenZipFile(self.path, mode="r", password=self.password) as sz:
                    if sz.needs_password() and self.password is None:
                        raise PasswordRequired()
                    try:
                        lst = sz.list()
                    except Exception as exc:
                        if "password" in str(exc).lower():
                            if self.password is None:
                                raise PasswordRequired()
                            raise WrongPassword(T("wrong_pw")) from None
                        raise
                    if sz.needs_password() and lst:
                        # Parolanin gercekten dogru olup olmadigini en kucuk dosyayi okuyarak test et
                        files_only = [x for x in lst if not x.is_directory]
                        if files_only:
                            smallest = min(files_only, key=lambda x: int(x.uncompressed or 0)).filename
                            try:
                                sz.reset()
                                sz.read([smallest])
                            except Exception as exc:
                                msg = str(exc).lower()
                                if "password" in msg or "crc" in msg or "wrong" in msg or "corrupt" in msg or "data" in msg:
                                    raise WrongPassword(T("wrong_pw")) from None
                    seen = set()
                    for info in lst:
                        norm = info.filename.replace("\\", "/").strip("/")
                        if not norm or norm.lower() in seen:
                            continue
                        seen.add(norm.lower())
                        mt = info.creationtime.timestamp() if getattr(info, "creationtime", None) else 0.0
                        eid = self.next_id
                        self.next_id += 1
                        self._raw_map[eid] = info.filename
                        self.entries.append(Entry(eid, norm, bool(info.is_directory),
                                                  0 if info.is_directory else int(info.uncompressed or 0), mt, sha=""))
                return
            except (PasswordRequired, WrongPassword):
                raise
            except Exception as exc:
                msg = str(exc).lower()
                if "password" in msg:
                    if self.password is None:
                        raise PasswordRequired()
                    raise WrongPassword(T("wrong_pw")) from None
                raise VaultError(str(exc)) from None
        else:
            sz_exe = locate_7z()
            if not sz_exe:
                raise VaultError("7z support requires 'py7zr' (pip install py7zr) or 7-Zip installed.")
            self.read_only = True
            self._load_via_cli_7z(sz_exe)

    def _load_via_cli_7z(self, exe):
        pw_arg = f"-p{self.password}" if self.password else "-p"
        p = subprocess.run([exe, "l", "-slt", pw_arg, "--", str(self.path)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
        out = p.stdout + "\n" + p.stderr
        if "wrong password" in out.lower() or "can not open encrypted archive" in out.lower():
            if self.password is None:
                raise PasswordRequired()
            raise WrongPassword(T("wrong_pw"))
        if p.returncode != 0:
            raise VaultError(out.strip() or T("corrupt"))
        cur = {}
        for line in p.stdout.splitlines():
            line = line.strip()
            if not line:
                if "Path" in cur and cur["Path"] != str(self.path):
                    raw = cur["Path"]
                    norm = raw.replace("\\", "/").strip("/")
                    is_dir = cur.get("Folder", "-") == "+" or "D" in cur.get("Attributes", "")
                    sz = int(cur.get("Size") or 0)
                    eid = self.next_id
                    self.next_id += 1
                    self._raw_map[eid] = raw
                    self.entries.append(Entry(eid, norm, is_dir, 0 if is_dir else sz, 0.0, sha=""))
                cur = {}
            elif " = " in line:
                k, v = line.split(" = ", 1)
                cur[k.strip()] = v.strip()

    def _load_rar(self):
        unrar = locate_unrar()
        if HAS_RARFILE:
            try:
                if unrar:
                    rarfile.UNRAR_TOOL = unrar
                with rarfile.RarFile(self.path) as rf:
                    if rf.needs_password() and self.password is None:
                        raise PasswordRequired()
                    if self.password is not None:
                        rf.setpassword(self.password)
                    infos = rf.infolist()
                    def _ri_enc(ri):
                        np = getattr(ri, "needs_password", False)
                        return np() if callable(np) else bool(np)
                    first = next((i for i in infos if not i.is_dir() and _ri_enc(i)), None)
                    if first is None:
                        first = next((i for i in infos if not i.is_dir()), None)
                    if rf.needs_password() and first is not None:
                        try:
                            with rf.open(first) as ftest:
                                ftest.read(32)
                        except Exception:
                            raise WrongPassword(T("wrong_pw")) from None
                    for ri in infos:
                        norm = ri.filename.replace("\\", "/").strip("/")
                        if not norm:
                            continue
                        try:
                            mt = time.mktime((*ri.date_time, 0, 0, -1))
                        except Exception:
                            mt = 0.0
                        eid = self.next_id
                        self.next_id += 1
                        self._raw_map[eid] = ri.filename
                        self.entries.append(Entry(eid, norm, bool(ri.is_dir()), 0 if ri.is_dir() else int(ri.file_size), mt, sha=""))
                return
            except (PasswordRequired, WrongPassword):
                raise
            except Exception as exc:
                if "password" in str(exc).lower():
                    if self.password is None:
                        raise PasswordRequired()
                    raise WrongPassword(T("wrong_pw")) from None
                if not unrar:
                    raise VaultError(f"{exc}\n\npip install rarfile") from None
        if not unrar:
            raise VaultError("RAR support requires 'rarfile' (pip install rarfile) or UnRAR.")
        pw_arg = f"-p{self.password}" if self.password else "-p-"

        def _dec_unrar(raw: bytes) -> str:
            for enc in ("utf-8",):
                try:
                    return raw.decode(enc)
                except UnicodeDecodeError:
                    pass
            if sys.platform.startswith("win"):
                try:
                    oem = f"cp{ctypes.windll.kernel32.GetOEMCP()}"
                    return raw.decode(oem)
                except Exception:
                    pass
            return raw.decode("utf-8", errors="replace")

        test_proc = subprocess.run([unrar, "t", "-inul", "-y", pw_arg, "--", str(self.path)], capture_output=True,
                                   stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
        if test_proc.returncode == 11:
            if self.password is None:
                raise PasswordRequired()
            raise WrongPassword(T("wrong_pw"))
        if test_proc.returncode != 0:
            err_txt = (_dec_unrar(test_proc.stderr) or _dec_unrar(test_proc.stdout)).strip()
            raise VaultError(err_txt or T("corrupt"))

        proc = subprocess.run([unrar, "l", "-slt", pw_arg, "--", str(self.path)], capture_output=True,
                              stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
        stdout_txt = _dec_unrar(proc.stdout)
        stderr_txt = _dec_unrar(proc.stderr)
        out = stdout_txt + "\n" + stderr_txt
        if proc.returncode == 11:
            if self.password is None:
                raise PasswordRequired()
            raise WrongPassword(T("wrong_pw"))
        if proc.returncode != 0:
            raise VaultError(out.strip() or T("corrupt"))
        cur = {}
        for line in stdout_txt.splitlines() + [""]:
            line = line.strip()
            if not line:
                raw = cur.get("Name") or cur.get("Ad") or cur.get("Имя") or cur.get("Nom") or cur.get("Nombre")
                if raw:
                    norm = raw.replace("\\", "/").strip("/")
                    tval = (cur.get("Type") or cur.get("Tür") or "").lower()
                    is_dir = tval in ("directory", "dizin", "klasör")
                    try:
                        sz = int(cur.get("Size") or cur.get("Boyut") or 0)
                    except Exception:
                        sz = 0
                    eid = self.next_id
                    self.next_id += 1
                    self._raw_map[eid] = raw
                    self.entries.append(Entry(eid, norm, is_dir, 0 if is_dir else sz, 0.0, sha=""))
                cur = {}
            elif ": " in line:
                k, v = line.split(": ", 1)
                cur[k.strip()] = v.strip()
        if not self.entries:
            lb_proc = subprocess.run([unrar, "lb", pw_arg, "--", str(self.path)], capture_output=True,
                                     stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            if lb_proc.returncode == 0:
                for raw_line in _dec_unrar(lb_proc.stdout).splitlines():
                    raw = raw_line.strip()
                    if not raw:
                        continue
                    norm = raw.replace("\\", "/").strip("/")
                    if not norm:
                        continue
                    is_dir = raw.endswith(("/", "\\"))
                    eid = self.next_id
                    self.next_id += 1
                    self._raw_map[eid] = raw
                    self.entries.append(Entry(eid, norm, is_dir, 0, 0.0, sha=""))

    @staticmethod
    def _read_stream_bounded(stream, max_bytes: int, label: str) -> bytes:
        chunks = []
        total = 0
        while True:
            blk = stream.read(CHUNK)
            if not blk:
                break
            total += len(blk)
            if total > max_bytes:
                raise VaultError(f"Archive member exceeds size limit ({max_bytes} bytes): {label}")
            chunks.append(blk)
        return b"".join(chunks)

    @staticmethod
    def _run_subprocess_bounded(cmd: list[str], max_bytes: int, label: str, err_fallback: str | None = None) -> bytes:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
        )
        chunks = []
        total = 0
        try:
            assert proc.stdout is not None
            while True:
                blk = proc.stdout.read(CHUNK)
                if not blk:
                    break
                total += len(blk)
                if total > max_bytes:
                    proc.kill()
                    proc.wait()
                    raise VaultError(f"Archive member exceeds size limit ({max_bytes} bytes): {label}")
                chunks.append(blk)
            stderr_bytes = proc.stderr.read() if proc.stderr is not None else b""
            rc = proc.wait()
        except BaseException:
            try:
                proc.kill()
                proc.wait()
            except Exception:
                pass
            raise
        if rc != 0:
            raise VaultError(err_fallback if err_fallback is not None else stderr_bytes.decode("utf-8", errors="replace"))
        return b"".join(chunks)

    def read_entry_bytes(self, e: Entry) -> bytes:
        with self._io_lock:
            if self._wiped:
                raise VaultError("Vault is locked")
            if e.size > MAX_ARCHIVE_MEMBER_BYTES:
                raise VaultError(f"Archive member exceeds size limit ({MAX_ARCHIVE_MEMBER_BYTES} bytes): {e.path}")
            raw_name = self._raw_map.get(e.id, e.path)
            if self.fmt == "zip":
                zcls = self._zip_cls()
                with zcls(self.path, "r") as zf:
                    if self.password is not None:
                        zf.setpassword(self.password.encode("utf-8"))
                    info = zf.getinfo(raw_name)
                    if info.file_size > MAX_ARCHIVE_MEMBER_BYTES:
                        raise VaultError(f"Archive member exceeds size limit ({MAX_ARCHIVE_MEMBER_BYTES} bytes): {e.path}")
                    with zf.open(info, "r") as mf:
                        return self._read_stream_bounded(mf, MAX_ARCHIVE_MEMBER_BYTES, e.path)
            elif self.fmt == "7z":
                if HAS_7Z:
                    with py7zr.SevenZipFile(self.path, mode="r", password=self.password) as sz:
                        for fi in sz.list():
                            if fi.filename == raw_name or fi.filename.replace("\\", "/").strip("/") == e.path:
                                if getattr(fi, "uncompressed", 0) > MAX_ARCHIVE_MEMBER_BYTES:
                                    raise VaultError(f"Archive member exceeds size limit ({MAX_ARCHIVE_MEMBER_BYTES} bytes): {e.path}")
                                break
                        res = sz.read([raw_name])
                        bio = res.get(raw_name)
                        if bio is None:
                            for k, v in res.items():
                                if k.replace("\\", "/").strip("/") == e.path:
                                    bio = v
                                    break
                        return self._read_stream_bounded(bio, MAX_ARCHIVE_MEMBER_BYTES, e.path) if bio is not None else b""
                exe = locate_7z()
                if not exe:
                    raise VaultError("7z support requires 'py7zr' or 7-Zip installed.")
                if raw_name.startswith("@"):
                    raise VaultError("Archive member names starting with '@' require 'py7zr'.")
                pw_arg = f"-p{self.password}" if self.password else "-p"
                return self._run_subprocess_bounded(
                    [exe, "x", "-so", pw_arg, "--", str(self.path), raw_name],
                    MAX_ARCHIVE_MEMBER_BYTES,
                    e.path,
                )
            elif self.fmt == "rar":
                if HAS_RARFILE:
                    with rarfile.RarFile(self.path) as rf:
                        if self.password is not None:
                            rf.setpassword(self.password)
                        info = rf.getinfo(raw_name)
                        if getattr(info, "file_size", 0) > MAX_ARCHIVE_MEMBER_BYTES:
                            raise VaultError(f"Archive member exceeds size limit ({MAX_ARCHIVE_MEMBER_BYTES} bytes): {e.path}")
                        with rf.open(info, "r") as mf:
                            return self._read_stream_bounded(mf, MAX_ARCHIVE_MEMBER_BYTES, e.path)
                unrar = locate_unrar()
                if not unrar:
                    raise VaultError("RAR support requires 'rarfile' or UnRAR.")
                if raw_name.startswith("@"):
                    raise VaultError("Archive member names starting with '@' require 'rarfile'.")
                pw_arg = f"-p{self.password}" if self.password else "-p-"
                return self._run_subprocess_bounded(
                    [unrar, "p", "-inul", pw_arg, "--", str(self.path), raw_name],
                    MAX_ARCHIVE_MEMBER_BYTES,
                    e.path,
                    err_fallback=T("corrupt"),
                )
            raise VaultError("Unsupported archive")

    def open_entry_stream(self, e: Entry):
        return _ArchiveEntryStream(self, e)

    def iter_chunks(self, e: Entry, f=None):
        data = self.read_entry_bytes(e)
        for i in range(0, len(data), CHUNK):
            yield data[i:i + CHUNK]

    def plan_add(self, items, dest):
        if self.read_only:
            raise VaultError(T("read_only_arch"))
        with self._io_lock:
            return _plan_add_entries(self, items, dest, check_readable=False)

    def add_bytes(self, rel_path: str, data: bytes, overwrite: bool = True, prog=None, cancel=None) -> Entry:
        """Write in-memory bytes directly into a writable ZIP/7z archive."""
        if self.read_only:
            raise VaultError(T("read_only_arch"))
        with self._io_lock:
            if self._wiped:
                raise VaultError("Vault is locked")
            srel = safe_rel(rel_path)
            if not srel.parts:
                raise VaultError("Invalid entry path.")
            norm_rel = srel.as_posix()
            par = norm_rel.rpartition("/")[0]
            if overwrite:
                kept = [e for e in self.entries if e.path.strip("/").lower() != norm_rel.lower()]
                final_rel = norm_rel
            else:
                kept = list(self.entries)
                taken = {e.path.lower() for e in kept}
                final_rel = _unique_vault_rel(taken, norm_rel)
            if par:
                existing_dirs = {e.path.strip("/").lower() for e in kept if e.is_dir}
                cur = ""
                for seg in par.split("/"):
                    cur = f"{cur}/{seg}" if cur else seg
                    if cur.lower() not in existing_dirs:
                        kept.append(Entry(self.next_id, cur, True, 0, time.time()))
                        self.next_id += 1
                        existing_dirs.add(cur.lower())
            raw = bytes(data)
            ent = Entry(self.next_id, final_rel, False, len(raw), time.time(), raw_data=raw)
            self.next_id += 1
            self._commit(kept + [ent], prog, cancel)
            return next((e for e in self.entries if e.path.strip("/").lower() == final_rel.lower()), ent)

    def move_entries(self, src_paths, dest_dir, prog=None, cancel=None):
        if self.read_only:
            raise VaultError(T("read_only_arch"))
        with self._io_lock:
            if self._wiped:
                raise VaultError("Vault is locked")
            updated = _remap_moved_entries(self.entries, src_paths, dest_dir)
            if updated is None:
                return False
            self._commit(updated, prog, cancel)
            return True

    def _commit(self, entries, prog=None, cancel=None):
        if self.read_only:
            raise VaultError(T("read_only_arch"))
        with self._io_lock:
            if self._wiped:
                raise VaultError("Vault is locked")
            if self.fmt == "zip":
                self._commit_zip(entries, prog, cancel)
            elif self.fmt == "7z":
                self._commit_7z(entries, prog, cancel)
            self._load()

    def _commit_zip(self, entries, prog, cancel):
        if self.password and not HAS_PYZIPPER:
            raise VaultError("Editing password-protected .zip requires 'pyzipper': pip install pyzipper")
        tmp = self.path.with_name(f"{self.path.name}.{secrets.token_hex(4)}.zip.tmp")
        if prog:
            prog.set_total(sum(e.size for e in entries if not e.is_dir))
        use_aes = bool(self.password and HAS_PYZIPPER)
        zcls = pyzipper.AESZipFile if use_aes else zipfile.ZipFile
        kw = {"compression": zipfile.ZIP_DEFLATED}
        if use_aes:
            kw["encryption"] = pyzipper.WZ_AES
        try:
            with self._zip_cls()(self.path, "r") as zin, zcls(tmp, "w", **kw) as zout:
                if self.password is not None:
                    zin.setpassword(self.password.encode("utf-8"))
                    if use_aes:
                        zout.setpassword(self.password.encode("utf-8"))
                for e in entries:
                    if cancel and cancel.is_set():
                        raise Cancelled()
                    if prog:
                        prog.set_label(e.path)
                    if e.is_dir:
                        zi = zipfile.ZipInfo(e.path.rstrip("/") + "/")
                        zout.writestr(zi, b"")
                    elif e.src is not None:
                        zout.write(e.src, arcname=e.path)
                        if prog:
                            prog.add(e.size)
                    elif e.raw_data is not None:
                        zi = zipfile.ZipInfo(e.path)
                        zi.compress_type = zout.compression
                        lt = time.localtime(e.mtime or time.time())
                        if lt.tm_year >= 1980:
                            zi.date_time = lt[:6]
                        zout.writestr(zi, e.raw_data)
                        if prog:
                            prog.add(len(e.raw_data))
                        e.raw_data = None
                    else:
                        raw_nm = self._raw_map.get(e.id, e.path)
                        data = zin.read(raw_nm)
                        zi = zipfile.ZipInfo(e.path)
                        zi.compress_type = zout.compression
                        if e.mtime:
                            lt = time.localtime(e.mtime)
                            if lt.tm_year >= 1980:
                                zi.date_time = lt[:6]
                        zout.writestr(zi, data)
                        if prog:
                            prog.add(len(data))
            retry(lambda: os.replace(tmp, self.path))
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise

    def _commit_7z(self, entries, prog, cancel):
        if not HAS_7Z:
            raise VaultError("Editing .7z requires 'py7zr': pip install py7zr")
        tmp = self.path.with_name(f"{self.path.name}.{secrets.token_hex(4)}.7z.tmp")
        if prog:
            prog.set_total(sum(e.size for e in entries if not e.is_dir))
        try:
            # Mevcut korunacak dosyalarin icerigini oku
            existing_data = {}
            keep_raw = [
                self._raw_map.get(e.id, e.path)
                for e in entries
                if not e.is_dir and e.src is None and e.raw_data is None and e.id in self._raw_map
            ]
            if keep_raw:
                with py7zr.SevenZipFile(self.path, mode="r", password=self.password) as sz_in:
                    res = sz_in.read(keep_raw)
                    for k, bio in res.items():
                        existing_data[k.replace("\\", "/").strip("/")] = bio.read()
            with tempfile.TemporaryDirectory(prefix="av7z_") as stage:
                st_p = Path(stage)
                try:
                    with py7zr.SevenZipFile(tmp, mode="w", password=self.password) as sz_out:
                        for e in entries:
                            if cancel and cancel.is_set():
                                raise Cancelled()
                            if prog:
                                prog.set_label(e.path)
                            if e.is_dir:
                                d = st_p / "_dirs" / f"{e.id}"
                                d.mkdir(parents=True, exist_ok=True)
                                sz_out.write(d, arcname=e.path)
                            elif e.src is not None:
                                sz_out.write(e.src, arcname=e.path)
                                if prog:
                                    prog.add(e.size)
                            elif e.raw_data is not None:
                                if hasattr(sz_out, "writestr"):
                                    sz_out.writestr(e.raw_data, arcname=e.path)
                                else:
                                    f_tmp = st_p / f"{e.id}.bin"
                                    _write_private_bytes(f_tmp, e.raw_data)
                                    sz_out.write(f_tmp, arcname=e.path)
                                if prog:
                                    prog.add(len(e.raw_data))
                                e.raw_data = None
                            else:
                                raw_nm = self._raw_map.get(e.id, e.path)
                                data = existing_data.get(raw_nm.replace("\\", "/").strip("/"), b"")
                                if hasattr(sz_out, "writestr"):
                                    sz_out.writestr(data, arcname=e.path)
                                else:
                                    f_tmp = st_p / f"{e.id}.bin"
                                    _write_private_bytes(f_tmp, data)
                                    sz_out.write(f_tmp, arcname=e.path)
                                if prog:
                                    prog.add(len(data))
                finally:
                    secure_delete_tree(st_p)
            _chmod_private(tmp)
            retry(lambda: os.replace(tmp, self.path))
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise

    def extract(self, pairs, dest, prog, cancel):
        if self._wiped:
            raise VaultError("Vault is locked")
        dest, ok, bad = Path(dest), 0, []
        dest_resolved = dest.resolve()
        prog.set_total(sum(e.size for e, _ in pairs if not e.is_dir))
        for e, rel in pairs:
            if cancel.is_set():
                raise Cancelled()
            srel = safe_rel(rel)
            if e.is_dir:
                if not srel.parts:
                    continue
                try:
                    dir_target = _validate_extract_path(dest, dest_resolved, srel, check_final=True)
                    dir_target.mkdir(parents=True, exist_ok=True)
                except (OSError, VaultError):
                    bad.append(e.path)
                continue
            if e.size > MAX_ARCHIVE_MEMBER_BYTES:
                bad.append(e.path)
                continue
            rel_target = srel if srel.parts else Path(safe_name(e.name))
            try:
                target = _validate_extract_path(dest, dest_resolved, rel_target, check_final=True)
                target.parent.mkdir(parents=True, exist_ok=True)
                target = unique_path(target)
                if target.is_symlink() or not target.resolve().is_relative_to(dest_resolved):
                    raise VaultError(f"Unsafe extraction target: {target}")
            except (OSError, VaultError):
                bad.append(e.path)
                continue
            tmp = target.with_name(f"{target.name}.{secrets.token_hex(4)}.part")
            prog.set_label(e.path)
            try:
                data = self.read_entry_bytes(e)
                with open(tmp, "wb") as out:
                    out.write(data)
                    out.flush()
                retry(lambda: os.replace(tmp, target))
                prog.add(len(data))
                ok += 1
            except Cancelled:
                tmp.unlink(missing_ok=True)
                raise
            except Exception:
                tmp.unlink(missing_ok=True)
                bad.append(e.path)
        return ok, bad

    def verify(self, entries, prog, cancel):
        if self._wiped:
            raise VaultError("Vault is locked")
        files = [e for e in entries if not e.is_dir]
        prog.set_total(sum(e.size for e in files))
        results = []
        for e in files:
            if cancel.is_set():
                raise Cancelled()
            prog.set_label(e.path)
            status, got = "ok", ""
            try:
                data = self.read_entry_bytes(e)
                got = hashlib.sha256(data).hexdigest()
                self._sha_cache[e.id] = got
                e.sha = got
                prog.add(len(data))
            except Exception:
                status = "corrupt"
            results.append({"path": e.path, "status": status, "size": e.size, "exp": got, "got": got})
        return results

    def wipe(self):
        with self._io_lock:
            self._wiped = True
            self.entries = []
            self._raw_map = {}
            self._sha_cache = {}
            self.password = None


def open_any_vault(path, password=None):
    p = Path(path)
    if p.suffix.lower() in ARCHIVE_EXT:
        return ArchiveVault.open(p, password)
    if password is None:
        # Kasa parolasiz acilamaz; once tipini kontrol et
        info = Vault.peek_info(p)
        if info["kind"] in VAULT_KINDS:
            raise PasswordRequired()
        raise VaultError(T("not_vault"))
    return Vault.open(p, password)


def _scan_needle_offsets(path: Path, needle: bytes, start_off: int = 0) -> list[int]:
    """Stream-scan a file for byte offsets matching `needle` without loading the full file into RAM."""
    if not needle:
        return []
    blk = 4 << 20
    overlap = len(needle) - 1
    out: list[int] = []
    pos = max(0, int(start_off))
    carry = b""
    with open(path, "rb") as f:
        f.seek(pos)
        while True:
            chunk = f.read(blk)
            if not chunk:
                break
            buf = carry + chunk
            base = pos - len(carry)
            idx = 0
            while True:
                hit = buf.find(needle, idx)
                if hit == -1:
                    break
                out.append(base + hit)
                idx = hit + 1
            pos += len(chunk)
            carry = buf[-overlap:] if overlap > 0 and len(buf) >= overlap else buf
    return out


def repair_vault(path, password, out_path=None, prog=None, cancel=None) -> dict:
    """Repair a header/trailer-shifted or noise-wrapped AVLT4 vault."""
    src_p = Path(path)
    if not src_p.is_file():
        raise VaultError(T("not_vault"))
    if not password:
        raise VaultError(T("pw_empty"))

    dest_p = Path(out_path) if out_path else src_p
    peek = Vault.peek_info(src_p)
    orig_kind = peek.get("kind") or "unknown"
    repaired = False

    def _finalize_opened(v: Vault) -> dict:
        try:
            entry_count = len(v.entries)
        finally:
            v.wipe()
        return {
            "status": "repaired" if repaired else "ok",
            "from_format": "AVLT4",
            "to_format": "AVLT4",
            "from_kind": orig_kind,
            "to_kind": "avlt4",
            "repaired": repaired,
            "entries": entry_count,
            "path": str(dest_p),
        }

    # Case 1: Try standard Vault.open (covers standalone/polyglot/PNG LSB AVLT4)
    try:
        v = Vault.open(src_p, password)
        if dest_p != src_p:
            dest_p.parent.mkdir(parents=True, exist_ok=True)
            if v.carrier_mode == "png_lsb" and dest_p.suffix.lower() != ".png" and v._lsb_tmp is not None:
                # Extract PNG LSB stream directly to standalone target path
                shutil.copyfile(v._lsb_tmp, dest_p)
                v.wipe()
                v = Vault.open(dest_p, password)
            else:
                v.wipe()
                shutil.copy2(src_p, dest_p)
                v = Vault.open(dest_p, password)
        return _finalize_opened(v)
    except WrongPassword:
        raise
    except VaultError:
        pass

    # Case 2: Carve intact AVLT4 vault stream from damaged/shifted/junk-wrapped file via streamed scan
    file_sz = src_p.stat().st_size
    min_sz = HDR4_TOTAL + TRAILER_SIZE
    tmp_dir = Path(tempfile.mkdtemp(prefix="av_repair_"))
    try:
        if file_sz >= min_sz:
            hdr_offs = _scan_needle_offsets(src_p, MAGIC_V4)
            trl_offs = _scan_needle_offsets(src_p, TRAILER4_MAGIC, start_off=hdr_offs[0] + min_sz - len(TRAILER4_MAGIC)) if hdr_offs else []
            for off in hdr_offs:
                end_candidates = [t + len(TRAILER4_MAGIC) for t in reversed(trl_offs) if (t + len(TRAILER4_MAGIC)) - off >= min_sz]
                for end in end_candidates:
                    carved = tmp_dir / f"carved_{secrets.token_hex(4)}.avlt"
                    _atomic_copy_slice(src_p, carved, off, end - off, cancel=cancel)
                    try:
                        v = Vault.open(carved, password)
                    except WrongPassword:
                        raise
                    except VaultError:
                        carved.unlink(missing_ok=True)
                        continue
                    repaired = True
                    orig_kind = Vault.peek_info(carved).get("kind") or orig_kind
                    res = _finalize_opened(v)
                    dest_p.parent.mkdir(parents=True, exist_ok=True)
                    tmp_out = dest_p.with_name(f"{dest_p.name}.{secrets.token_hex(4)}.rep")
                    try:
                        shutil.copyfile(carved, tmp_out)
                        retry(lambda: os.replace(tmp_out, dest_p))
                    except BaseException:
                        tmp_out.unlink(missing_ok=True)
                        raise
                    return res
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    raise VaultError(T("corrupt"))


class VaultStream(io.RawIOBase):
    """Zero-Extraction: Vault icindeki dosyayi diske yazmadan RAM uzerinde parca parca cozerek okur."""

    def __init__(self, vault, e):
        super().__init__()
        if getattr(vault, "is_archive", False):
            self._arch = vault.open_entry_stream(e)
            self.size = self._arch.size
            return
        self._arch = None
        self.v, self.e, self.size, self._pos = vault, e, e.size, 0
        self._cache = OrderedDict()
        self._lock = threading.RLock()
        with vault._io_lock:
            self._f = open(vault.backing_path, "rb")
            self._v_off = vault.base_off if vault.carrier_mode == "polyglot" else 0
            if hasattr(vault, "_streams"):
                vault._streams.add(self)

    def release_handle(self):
        if self._arch is not None:
            return
        with self._lock:
            self._cache.clear()
            if self._f is not None:
                try:
                    self._f.close()
                except OSError:
                    pass
                self._f = None

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        if self._arch is not None:
            return self._arch.tell()
        with self._lock:
            return self._pos

    def seek(self, offset, whence=io.SEEK_SET):
        if self._arch is not None:
            return self._arch.seek(offset, whence)
        with self._lock:
            base = {io.SEEK_SET: 0, io.SEEK_CUR: self._pos, io.SEEK_END: self.size}[whence]
            self._pos = max(0, min(base + offset, self.size))
            return self._pos

    def _chunk(self, i):
        with self._lock:
            d = self._cache.get(i)
            if d is not None:
                self._cache.move_to_end(i)
                return d
        # Global lock order: v._io_lock -> self._lock (deadlock-safe with _release_active_streams)
        with self.v._io_lock:
            with self._lock:
                d = self._cache.get(i)
                if d is not None:
                    self._cache.move_to_end(i)
                    return d
                cur = next((x for x in self.v.entries if x.id == self.e.id), None)
                if cur is None or not (0 <= i < cur.nchunks):
                    raise VaultError(T("corrupt"))
                self.e = cur
                self._v_off = self.v.base_off if self.v.carrier_mode == "polyglot" else 0
                if self._f is None:
                    self._f = open(self.v.backing_path, "rb")
                self._f.seek(self._v_off + self.e.chunk_offset(i))
                d = self.v._read_chunk(self._f, self.e.id, i, i == self.e.nchunks - 1, comp=self.e.comp)
                self._cache[i] = d
                while len(self._cache) > 6:
                    self._cache.popitem(last=False)
                return d

    def readinto(self, b):
        if self._arch is not None:
            return self._arch.readinto(b)
        with self.v._io_lock:
            with self._lock:
                mv = memoryview(b).cast("B")
                want, done = min(len(mv), self.size - self._pos), 0
                while done < want:
                    i, off = divmod(self._pos, CHUNK)
                    d = self._chunk(i)
                    take = min(want - done, len(d) - off)
                    if take <= 0:
                        break
                    mv[done:done + take] = d[off:off + take]
                    done += take
                    self._pos += take
                return done

    def readall(self):
        if self._arch is not None:
            return self._arch.readall()
        buf = bytearray(max(self.size - self._pos, 0))
        return bytes(buf[:self.readinto(buf)])

    def close(self):
        if not self.closed:
            try:
                if self._arch is not None:
                    self._arch.close()
                elif hasattr(self, "_lock"):
                    with self._lock:
                        if getattr(self, "_f", None) is not None:
                            self._f.close()
                            self._f = None
                elif getattr(self, "_f", None) is not None:
                    self._f.close()
                    self._f = None
            finally:
                if hasattr(self, "_cache"):
                    self._cache.clear()
                super().close()


class EncryptedTempStream(io.RawIOBase):
    """Disk Temp modu: Oturum anahtariyla 64KB bloklar halinde sifreli gecici dosyadan okur (minimal RAM)."""

    def __init__(self, temp_path: Path, aes: AESGCM, entry_id: int, size: int):
        super().__init__()
        self.path = temp_path
        self.aes = aes
        self.entry_id = entry_id
        self.size = size
        self._pos = 0
        self._f = open(temp_path, "rb")
        self._last_idx = -1
        self._last_blk = b""
        self._lock = threading.RLock()

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        with self._lock:
            return self._pos

    def seek(self, offset, whence=io.SEEK_SET):
        with self._lock:
            base = {io.SEEK_SET: 0, io.SEEK_CUR: self._pos, io.SEEK_END: self.size}[whence]
            self._pos = max(0, min(base + offset, self.size))
            return self._pos

    def _block(self, i):
        with self._lock:
            if i == self._last_idx:
                return self._last_blk
            self._f.seek(i * TEMP_REC)
            hdr = self._f.read(4)
            if len(hdr) < 4:
                raise VaultError(T("corrupt"))
            (ct_len,) = struct.unpack(">I", hdr)
            if ct_len < TAG_LEN or ct_len > TEMP_BLOCK + TAG_LEN:
                raise VaultError(T("corrupt"))
            nonce = self._f.read(NONCE_LEN)
            ct = self._f.read(ct_len)
            if len(nonce) != NONCE_LEN or len(ct) != ct_len:
                raise VaultError(T("corrupt"))
            aad = struct.pack(">QQ", self.entry_id, i)
            try:
                pt = self.aes.decrypt(nonce, ct, aad)
            except InvalidTag:
                raise VaultError(T("corrupt")) from None
            self._last_idx = i
            self._last_blk = pt
            return pt

    def readinto(self, b):
        with self._lock:
            mv = memoryview(b).cast("B")
            want, done = min(len(mv), self.size - self._pos), 0
            while done < want:
                i, off = divmod(self._pos, TEMP_BLOCK)
                d = self._block(i)
                take = min(want - done, len(d) - off)
                if take <= 0:
                    break
                mv[done:done + take] = d[off:off + take]
                done += take
                self._pos += take
            return done

    def readall(self):
        with self._lock:
            buf = bytearray(max(self.size - self._pos, 0))
            return bytes(buf[:self.readinto(buf)])

    def close(self):
        if not self.closed:
            with self._lock:
                try:
                    self._f.close()
                finally:
                    self._last_blk = b""
                    self._last_idx = -1
                    super().close()


class Stash:
    def __init__(self):
        self.dir = None
        self._session_key = bytearray(secrets.token_bytes(32))
        self._session_aes = AESGCM(bytes(self._session_key))
        self._enc_map: dict[int, tuple[Path, int]] = {}  # entry.id -> (tmp_path, size)
        self._lock = threading.RLock()

    def _ensure_dir(self):
        if self.dir is None:
            self.dir = Path(tempfile.mkdtemp(prefix="av_"))

    def extract(self, vault, e, prog=None, cancel=None):
        with self._lock:
            self._ensure_dir()
            p = unique_path(self.dir / safe_name(e.name))
        try:
            with open(p, "wb") as out:
                for d in vault.iter_chunks(e):
                    if cancel is not None and cancel.is_set():
                        raise Cancelled()
                    out.write(d)
                    if prog:
                        prog.add(len(d))
        except BaseException:
            try:
                secure_delete(p)
            except OSError:
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
            raise
        return p

    def open_encrypted_temp_stream(self, vault, e) -> EncryptedTempStream:
        """Medya dosyalarini kucuk tamponlarla oturum anahtarli sifreli temp dosyasina yazar ve stream dondurur."""
        with self._lock:
            if self._session_aes is None:
                raise VaultError("Session locked")
            cached = self._enc_map.get(e.id)
            if cached is not None and cached[0].is_file():
                return EncryptedTempStream(cached[0], self._session_aes, e.id, cached[1])
            self._ensure_dir()
            p = unique_path(self.dir / f"enc_{e.id}_{secrets.token_hex(4)}.avtmp")
            blk_idx = 0
            total = 0
            buf = bytearray()
            with VaultStream(vault, e) as src, open(p, "wb") as out:
                while True:
                    chunk = src.read(TEMP_BLOCK - len(buf))
                    if chunk:
                        buf.extend(chunk)
                    if len(buf) == TEMP_BLOCK or (not chunk and len(buf) > 0):
                        pt = bytes(buf)
                        buf.clear()
                        nonce = secrets.token_bytes(NONCE_LEN)
                        aad = struct.pack(">QQ", e.id, blk_idx)
                        ct = self._session_aes.encrypt(nonce, pt, aad)
                        out.write(struct.pack(">I", len(ct)) + nonce + ct)
                        total += len(pt)
                        blk_idx += 1
                    if not chunk:
                        break
                out.flush()
            self._enc_map[e.id] = (p, total)
            return EncryptedTempStream(p, self._session_aes, e.id, total)

    def purge(self):
        with self._lock:
            self._enc_map.clear()
            old_aes = self._session_aes
            old_key = self._session_key
            self._session_key = None
            self._session_aes = None
            if hasattr(old_aes, "wipe"):
                try:
                    old_aes.wipe()
                except Exception:
                    pass
            if isinstance(old_key, bytearray):
                secure_zero(old_key)
            if self.dir is not None:
                secure_delete_tree(self.dir)
                self.dir = None


class VaultSession:
    """Acik bir kasanin kilit, mutasyon ve gecici Stash yasam dongusunu yonetir."""

    def __init__(self, app, vault):
        self.app = app
        self.vault = vault
        self.stash = Stash()
        self.locked = False
        self._mutating = False
        self._mut_lock = threading.Lock()

    @property
    def is_mutating(self) -> bool:
        with self._mut_lock:
            return self._mutating

    def begin_mutation(self) -> bool:
        with self._mut_lock:
            if self._mutating or self.locked:
                return False
            self._mutating = True
            return True

    def end_mutation(self):
        with self._mut_lock:
            self._mutating = False

    def lock_all(self):
        with self._mut_lock:
            if self.locked:
                return
            self.locked = True
            self._mutating = False
        self.stash.purge()
        if hasattr(self.vault, "flush_thumb_cache"):
            try:
                self.vault.flush_thumb_cache()
            except Exception:
                pass
        self.vault.wipe()



def normalize_exts(ext_text: str) -> set[str]:
    out = set()
    for raw in re.split(r"[,;\s]+", str(ext_text or "")):
        tok = raw.strip().lower()
        if not tok or tok in ("*", ".*"):
            continue
        if tok.startswith("*."):
            tok = tok[1:]
        elif not tok.startswith("."):
            tok = "." + tok
        out.add(tok)
    return out


def scan_auto_filter_files(src_dir, exts, include_sub=True, exclude_path=None, backing_path=None):
    """Klasordeki dosyalari secilen uzantilara ve disinda kalanlara ayirir."""
    src = Path(src_dir)
    if not src.is_dir():
        return [], []
    ext_set = normalize_exts(exts) if isinstance(exts, str) else {
        ("." + x.strip().lstrip(".").lower()) for x in exts if str(x).strip()
    }
    excluded: list[Path] = []
    seen_ex: set[str] = set()

    def _add_ex(item):
        if not item:
            return
        if hasattr(item, "path"):
            for p in _protected_vault_paths(item):
                k = str(p)
                if k not in seen_ex:
                    seen_ex.add(k)
                    excluded.append(p)
            return
        if isinstance(item, (list, tuple, set)):
            for sub in item:
                _add_ex(sub)
            return
        p = Path(item)
        try:
            res = p.resolve()
        except OSError:
            res = p
        k = str(res)
        if k not in seen_ex:
            seen_ex.add(k)
            excluded.append(res)

    _add_ex(exclude_path)
    _add_ex(backing_path)

    matches, untouched = [], []
    if include_sub:
        walker = os.walk(src)
    else:
        try:
            walker = [(str(src), [], [p.name for p in src.iterdir() if p.is_file()])]
        except OSError:
            return [], []
    for dp, _dn, fn in walker:
        for name in sorted(fn):
            p = Path(dp) / name
            if excluded and _is_protected_vault_file(p, excluded):
                continue
            if ext_set and p.suffix.lower() in ext_set:
                matches.append(p)
            else:
                untouched.append(p)
    return matches, untouched


def auto_filter_vault_folder(src_dir, vault, matches, prog=None, cancel=None, confirm_delete: bool = True):
    """Secili dosyalari goreceli klasor yapisiyla kasaya ekler ve sadece basarili eklenen kaynaklari guvenli siler."""
    if not confirm_delete:
        raise VaultError("Deletion confirmation required for auto_filter_vault_folder.")
    src = Path(src_dir).resolve()
    if getattr(vault, "read_only", False):
        raise VaultError(T("read_only_arch"))
    with vault._io_lock:
        taken = {e.path.lower() for e in vault.entries}
        new_entries = []
        added_src = []
        protected = _protected_vault_paths(vault)

        def ensure_dir(rel_dir: str):
            rel_dir = rel_dir.strip("/")
            if not rel_dir:
                return
            cur = ""
            for part in rel_dir.split("/"):
                part_clean = safe_name(part)
                cur = f"{cur}/{part_clean}" if cur else part_clean
                if cur.lower() not in taken:
                    taken.add(cur.lower())
                    new_entries.append(Entry(vault.next_id, cur, True, mtime=time.time()))
                    vault.next_id += 1

        vault.skipped = 0
        for fp in matches:
            if cancel is not None and cancel.is_set():
                raise Cancelled()
            fp = Path(fp)
            if _is_protected_vault_file(fp, protected):
                continue
            try:
                fp_res = fp.resolve()
            except OSError:
                vault.skipped += 1
                continue
            try:
                rel_p = fp_res.relative_to(src)
            except ValueError:
                rel_p = Path(fp.name)
            parent_parts = [safe_name(pt) for pt in rel_p.parent.parts if pt not in ("", ".")]
            parent_clean = "/".join(parent_parts)
            if parent_clean:
                ensure_dir(parent_clean)
            file_rel = f"{parent_clean}/{safe_name(fp.name)}" if parent_clean else safe_name(fp.name)
            file_rel = _unique_vault_rel(taken, file_rel)
            try:
                st = fp.stat()
            except OSError:
                vault.skipped += 1
                continue
            ent = Entry(vault.next_id, file_rel, False, st.st_size, st.st_mtime, src=fp)
            vault.next_id += 1
            new_entries.append(ent)
            added_src.append((ent, fp, (st.st_size, st.st_mtime_ns)))

        if not new_entries:
            return 0, vault.skipped
        vault._commit(vault.entries + new_entries, prog, cancel)
        committed_ids = {e.id for e in vault.entries}
    deleted = 0
    for ent, orig_p, orig_sig in added_src:
        if cancel is not None and cancel.is_set():
            raise Cancelled()
        if ent.id in committed_ids:
            try:
                if orig_p.exists() and not _is_protected_vault_file(orig_p, protected):
                    cur_st = orig_p.stat()
                    if (cur_st.st_size, cur_st.st_mtime_ns) != orig_sig:
                        vault.skipped += 1
                        continue
                    secure_delete(orig_p, prog, cancel)
                    deleted += 1
            except OSError:
                vault.skipped += 1
    # Eslestirilip bosalan alt klasorleri (icinde dislanan dosya yoksa) temizle
    if deleted > 0:
        for dp, _dn, _fn in os.walk(src, topdown=False):
            dp_p = Path(dp)
            if dp_p.resolve() == src:
                continue
            try:
                if not any(dp_p.iterdir()):
                    dp_p.rmdir()
            except OSError:
                pass
    return deleted, vault.skipped

