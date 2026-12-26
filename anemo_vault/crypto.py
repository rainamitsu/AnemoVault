"""Cryptographic primitives: AES-256-GCM (cryptography/OpenSSL), X25519, HKDF, Scrypt, SHA-256."""
from __future__ import annotations

import base64
import binascii
import ctypes
import hashlib
import hmac
import math
import os
import secrets
import string
import struct
import sys

from .config import COMMON_PW
from .exceptions import Cancelled, VaultError

class _FallbackInvalidTag(Exception):
    pass


def _x25519_clamp(k: int) -> int:
    k &= ~(1 | 2 | 4)
    k &= ~(1 << 255)
    k |= (1 << 254)
    return k


_X25519_P = (1 << 255) - 19
_X25519_A24 = 121665


def secure_zero(buf) -> None:
    """Best-effort in-place zeroization for mutable bytearray or ctypes buffers."""
    if buf is None:
        return
    try:
        if isinstance(buf, ctypes.Array):
            sz = ctypes.sizeof(buf)
            if sz > 0:
                ctypes.memset(ctypes.addressof(buf), 0, sz)
        elif isinstance(buf, bytearray):
            n = len(buf)
            if n > 0:
                arr = (ctypes.c_char * n).from_buffer(buf)
                try:
                    ctypes.memset(ctypes.addressof(arr), 0, n)
                finally:
                    del arr
    except Exception:
        pass


def _x25519_cswap(swap: int, x2: int, x3: int):
    mask = -int(swap & 1)
    dummy = mask & (x2 ^ x3)
    return x2 ^ dummy, x3 ^ dummy


def _x25519_inv(z: int) -> int:
    """Fixed-sequence Curve25519 inversion z^(p-2) mod p via Fermat addition chain."""
    p = _X25519_P

    def sq(val: int, times: int) -> int:
        r = val
        for _ in range(times):
            r = (r * r) % p
        return r

    z2 = sq(z, 1)
    z9 = (sq(z2, 2) * z) % p
    z11 = (z9 * z2) % p
    t0 = (sq(z11, 1) * z9) % p
    t1 = (sq(t0, 5) * t0) % p
    t2 = (sq(t1, 10) * t1) % p
    t3 = (sq(t2, 20) * t2) % p
    t4 = (sq(t3, 10) * t1) % p
    t5 = (sq(t4, 50) * t4) % p
    t6 = (sq(t5, 100) * t5) % p
    t7 = (sq(t6, 50) * t4) % p
    return (sq(t7, 5) * z11) % p


def _x25519_scalarmult(scalar_bytes: bytes, u_bytes: bytes) -> bytes:
    if len(scalar_bytes) != 32 or len(u_bytes) != 32:
        raise ValueError("X25519 key must be 32 bytes")
    k = _x25519_clamp(int.from_bytes(scalar_bytes, "little"))
    u = int.from_bytes(u_bytes, "little") & ((1 << 255) - 1)
    p = _X25519_P
    x1 = u
    x2, z2 = 1, 0
    x3, z3 = u, 1
    swap = 0
    for t in range(254, -1, -1):
        kt = (k >> t) & 1
        swap ^= kt
        x2, x3 = _x25519_cswap(swap, x2, x3)
        z2, z3 = _x25519_cswap(swap, z2, z3)
        swap = kt
        a = (x2 + z2) % p
        aa = (a * a) % p
        b = (x2 - z2) % p
        bb = (b * b) % p
        e = (aa - bb) % p
        c = (x3 + z3) % p
        d = (x3 - z3) % p
        da = (d * a) % p
        cb = (c * b) % p
        x3 = pow((da + cb) % p, 2, p)
        z3 = (x1 * pow((da - cb) % p, 2, p)) % p
        x2 = (aa * bb) % p
        z2 = (e * (aa + _X25519_A24 * e)) % p
    x2, x3 = _x25519_cswap(swap, x2, x3)
    z2, z3 = _x25519_cswap(swap, z2, z3)
    res = (x2 * _x25519_inv(z2)) % p
    return res.to_bytes(32, "little")


def _load_libcrypto():
    import ssl
    cands = []
    if sys.platform.startswith("win"):
        try:
            d = os.path.dirname(ssl._ssl.__file__)
            cands.extend([
                os.path.join(d, "libcrypto-3.dll"),
                os.path.join(d, "libcrypto-3-x64.dll"),
                os.path.join(d, "libcrypto-1_1.dll"),
                os.path.join(d, "libcrypto-1_1-x64.dll"),
            ])
        except Exception:
            pass
        dlls_dir = os.path.join(sys.base_prefix, "DLLs")
        for fn in ("libcrypto-3.dll", "libcrypto-3-x64.dll", "libcrypto-1_1.dll", "libcrypto-1_1-x64.dll"):
            cands.append(os.path.join(dlls_dir, fn))
    else:
        from ctypes.util import find_library
        for n in ("crypto", "libcrypto.so.3", "libcrypto.so.1.1"):
            f = find_library(n)
            if f:
                cands.append(f)
        if sys.platform == "darwin":
            cands.extend(["/opt/homebrew/opt/openssl@3/lib/libcrypto.dylib", "/usr/local/opt/openssl@3/lib/libcrypto.dylib"])
    for c in cands:
        if c and os.path.exists(c):
            try:
                lib = ctypes.CDLL(c)
                if hasattr(lib, "EVP_aes_256_gcm") and hasattr(lib, "EVP_CIPHER_CTX_new"):
                    lib.EVP_CIPHER_CTX_new.restype = ctypes.c_void_p
                    lib.EVP_CIPHER_CTX_free.argtypes = [ctypes.c_void_p]
                    lib.EVP_aes_256_gcm.restype = ctypes.c_void_p
                    lib.EVP_EncryptInit_ex.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
                    lib.EVP_EncryptUpdate.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int), ctypes.c_char_p, ctypes.c_int]
                    lib.EVP_EncryptFinal_ex.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int)]
                    lib.EVP_CIPHER_CTX_ctrl.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
                    lib.EVP_DecryptInit_ex.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
                    lib.EVP_DecryptUpdate.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int), ctypes.c_char_p, ctypes.c_int]
                    lib.EVP_DecryptFinal_ex.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int)]
                    return lib
            except Exception:
                pass
    return None


try:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PrivateKey as X25519PrivateKey,
        X25519PublicKey as X25519PublicKey,
    )
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    HAS_CRYPTO = True
    CRYPTO_BACKEND = "cryptography"
except ImportError:
    HAS_CRYPTO = False
    _LIBCRYPTO = _load_libcrypto()
    if _LIBCRYPTO is None:
        raise RuntimeError("Neither 'cryptography' nor OpenSSL libcrypto could be loaded.")
    CRYPTO_BACKEND = "openssl-stdlib"
    import warnings as _warnings
    _warnings.warn(
        "AnemoVault is using the openssl-stdlib fallback: pure-Python X25519 is not constant-time. "
        "Install cryptography>=41.0.0 for hardened native primitives.",
        RuntimeWarning,
        stacklevel=2,
    )
    InvalidTag = _FallbackInvalidTag

    class hashes:
        class SHA256:
            name = "sha256"

    class Scrypt:
        def __init__(self, salt, length, n, r, p):
            self.salt, self.length, self.n, self.r, self.p = salt, length, n, r, p

        def derive(self, key_material):
            need_mem = max(256 * 1024 * 1024, 128 * self.r * self.n * 2)
            return hashlib.scrypt(key_material, salt=self.salt, n=self.n, r=self.r, p=self.p,
                                  dklen=self.length, maxmem=need_mem)

    class HKDF:
        def __init__(self, algorithm, length, salt, info):
            if length < 0 or length > 255 * 32:
                raise ValueError("HKDF output length out of range")
            self.length = length
            self.salt = salt if salt else b"\x00" * 32
            self.info = info or b""

        def derive(self, key_material):
            km = bytes(key_material)
            prk = hmac.new(self.salt, km, hashlib.sha256).digest()
            t, okm, c = b"", b"", 1
            while len(okm) < self.length:
                t = hmac.new(prk, t + self.info + bytes([c]), hashlib.sha256).digest()
                okm += t
                c += 1
            return okm[:self.length]

    class AESGCM:
        _CTRL_SET_IVLEN = 0x9
        _CTRL_GET_TAG = 0x10
        _CTRL_SET_TAG = 0x11

        def __init__(self, key):
            if len(key) != 32:
                raise ValueError("AESGCM requires 256-bit (32-byte) key")
            self._key_buf = ctypes.create_string_buffer(bytes(key), 32)
            self._cipher = _LIBCRYPTO.EVP_aes_256_gcm()
            self._wiped = False

        def wipe(self):
            self._wiped = True
            secure_zero(getattr(self, "_key_buf", None))

        def encrypt(self, nonce, data, associated_data):
            if self._wiped:
                raise VaultError("Key wiped")
            nonce = bytes(nonce)
            if len(nonce) != 12:
                raise ValueError("AESGCM nonce must be 12 bytes")
            data = bytes(data)
            aad = bytes(associated_data) if associated_data else b""
            if len(data) > (1 << 30) or len(aad) > (1 << 30):
                raise ValueError("AESGCM input exceeds 1 GiB limit")
            ctx = _LIBCRYPTO.EVP_CIPHER_CTX_new()
            if not ctx:
                raise MemoryError("EVP_CIPHER_CTX_new failed")
            try:
                if _LIBCRYPTO.EVP_EncryptInit_ex(ctx, self._cipher, None, None, None) != 1:
                    raise RuntimeError("EVP_EncryptInit_ex failed")
                if _LIBCRYPTO.EVP_CIPHER_CTX_ctrl(ctx, self._CTRL_SET_IVLEN, len(nonce), None) != 1:
                    raise RuntimeError("EVP_CTRL_GCM_SET_IVLEN failed")
                if _LIBCRYPTO.EVP_EncryptInit_ex(ctx, None, None, ctypes.cast(self._key_buf, ctypes.c_char_p), nonce) != 1:
                    raise RuntimeError("EVP_EncryptInit_ex key/iv failed")
                out_len = ctypes.c_int(0)
                if aad:
                    if _LIBCRYPTO.EVP_EncryptUpdate(ctx, None, ctypes.byref(out_len), aad, len(aad)) != 1:
                        raise RuntimeError("EVP_EncryptUpdate AAD failed")
                ct_buf = ctypes.create_string_buffer(len(data) + 16)
                ct_total = 0
                if data:
                    if _LIBCRYPTO.EVP_EncryptUpdate(ctx, ct_buf, ctypes.byref(out_len), data, len(data)) != 1:
                        raise RuntimeError("EVP_EncryptUpdate failed")
                    ct_total += out_len.value
                fin_buf = ctypes.create_string_buffer(16)
                if _LIBCRYPTO.EVP_EncryptFinal_ex(ctx, fin_buf, ctypes.byref(out_len)) != 1:
                    raise RuntimeError("EVP_EncryptFinal_ex failed")
                tag_buf = ctypes.create_string_buffer(16)
                if _LIBCRYPTO.EVP_CIPHER_CTX_ctrl(ctx, self._CTRL_GET_TAG, 16, tag_buf) != 1:
                    raise RuntimeError("EVP_CTRL_GCM_GET_TAG failed")
                return ct_buf.raw[:ct_total] + fin_buf.raw[:out_len.value] + tag_buf.raw
            finally:
                _LIBCRYPTO.EVP_CIPHER_CTX_free(ctx)

        def decrypt(self, nonce, data, associated_data):
            if self._wiped:
                raise VaultError("Key wiped")
            nonce = bytes(nonce)
            if len(nonce) != 12:
                raise ValueError("AESGCM nonce must be 12 bytes")
            data = bytes(data)
            aad = bytes(associated_data) if associated_data else b""
            if len(data) > (1 << 30) or len(aad) > (1 << 30):
                raise ValueError("AESGCM input exceeds 1 GiB limit")
            if len(data) < 16:
                raise InvalidTag()
            ct, tag = data[:-16], data[-16:]
            ctx = _LIBCRYPTO.EVP_CIPHER_CTX_new()
            if not ctx:
                raise MemoryError("EVP_CIPHER_CTX_new failed")
            pt_buf = None
            fin_buf = None
            try:
                if _LIBCRYPTO.EVP_DecryptInit_ex(ctx, self._cipher, None, None, None) != 1:
                    raise RuntimeError("EVP_DecryptInit_ex failed")
                if _LIBCRYPTO.EVP_CIPHER_CTX_ctrl(ctx, self._CTRL_SET_IVLEN, len(nonce), None) != 1:
                    raise RuntimeError("EVP_CTRL_GCM_SET_IVLEN failed")
                if _LIBCRYPTO.EVP_DecryptInit_ex(ctx, None, None, ctypes.cast(self._key_buf, ctypes.c_char_p), nonce) != 1:
                    raise RuntimeError("EVP_DecryptInit_ex key/iv failed")
                out_len = ctypes.c_int(0)
                if aad:
                    if _LIBCRYPTO.EVP_DecryptUpdate(ctx, None, ctypes.byref(out_len), aad, len(aad)) != 1:
                        raise RuntimeError("EVP_DecryptUpdate AAD failed")
                pt_buf = ctypes.create_string_buffer(max(len(ct), 1) + 16)
                pt_total = 0
                if ct:
                    if _LIBCRYPTO.EVP_DecryptUpdate(ctx, pt_buf, ctypes.byref(out_len), ct, len(ct)) != 1:
                        raise InvalidTag()
                    pt_total += out_len.value
                tag_c = ctypes.create_string_buffer(tag, 16)
                if _LIBCRYPTO.EVP_CIPHER_CTX_ctrl(ctx, self._CTRL_SET_TAG, 16, tag_c) != 1:
                    raise InvalidTag()
                fin_buf = ctypes.create_string_buffer(16)
                if _LIBCRYPTO.EVP_DecryptFinal_ex(ctx, fin_buf, ctypes.byref(out_len)) != 1:
                    raise InvalidTag()
                return pt_buf.raw[:pt_total] + fin_buf.raw[:out_len.value]
            finally:
                secure_zero(pt_buf)
                secure_zero(fin_buf)
                _LIBCRYPTO.EVP_CIPHER_CTX_free(ctx)

    class X25519PublicKey:
        def __init__(self, raw: bytes):
            if len(raw) != 32:
                raise ValueError("Invalid X25519 public key length")
            self._raw = bytes(raw)

        @classmethod
        def from_public_bytes(cls, data: bytes):
            return cls(data)

        def public_bytes_raw(self) -> bytes:
            return self._raw

    class X25519PrivateKey:
        _BASE_U = (9).to_bytes(32, "little")

        def __init__(self, raw: bytes):
            if len(raw) != 32:
                raise ValueError("Invalid X25519 private key length")
            self._raw = bytes(raw)

        @classmethod
        def generate(cls):
            return cls(secrets.token_bytes(32))

        @classmethod
        def from_private_bytes(cls, data: bytes):
            if len(data) != 32:
                raise ValueError("Invalid X25519 private key length")
            return cls(data)

        def public_key(self) -> X25519PublicKey:
            return X25519PublicKey(_x25519_scalarmult(self._raw, self._BASE_U))

        def exchange(self, peer_public_key: X25519PublicKey) -> bytes:
            shared = _x25519_scalarmult(self._raw, peer_public_key.public_bytes_raw())
            if hmac.compare_digest(shared, b"\x00" * 32):
                raise ValueError("Invalid X25519 shared secret (all-zero)")
            return shared


def x25519_raw_pub(pub) -> bytes:
    if hasattr(pub, "public_bytes_raw"):
        return pub.public_bytes_raw()
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    return pub.public_bytes(Encoding.Raw, PublicFormat.Raw)



def pw_strength(pw):
    if not pw:
        return 0.0, 0
    pool = (26 if any(c.islower() for c in pw) else 0) + (26 if any(c.isupper() for c in pw) else 0) \
        + (10 if any(c.isdigit() for c in pw) else 0) + (32 if any(not c.isalnum() for c in pw) else 0)
    uniq = len(set(pw))
    bits = (uniq + (len(pw) - uniq) * 0.25) * math.log2(max(pool, 2))
    if pw.lower() in COMMON_PW:
        bits = min(bits, 8)
    lvl = 0 if bits < 28 else 1 if bits < 40 else 2 if bits < 60 else 3 if bits < 80 else 4
    return bits, lvl


def gen_password(n=20):
    n = int(n)
    if n < 4:
        raise ValueError("Password length must be at least 4")
    sets = (string.ascii_lowercase, string.ascii_uppercase, string.digits, "!@#$%^&*()-_=+[]{}:,.?")
    allc = "".join(sets)
    while True:
        pw = "".join(secrets.choice(allc) for _ in range(n))
        if all(any(c in st for c in pw) for st in sets):
            return pw


def sha256_file(path, prog=None, cancel=None):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(4 << 20)
            if not b:
                break
            if cancel is not None and cancel.is_set():
                raise Cancelled()
            h.update(b)
            if prog:
                prog.add(len(b))
    return h.hexdigest()



def derive_key(password, kdf_salt, log_n, vault_salt, info=b"anemovault-v3"):
    master = Scrypt(salt=kdf_salt, length=32, n=1 << log_n, r=8, p=1).derive(password.encode("utf-8"))
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=vault_salt, info=info).derive(master)


def _seal(aes, aad, data):
    nonce = secrets.token_bytes(12)
    ct = aes.encrypt(nonce, data, aad)
    return struct.pack(">I", len(ct)) + nonce + ct


def b64u_encode(data: bytes) -> str:
    """Encode bytes to unpadded URL-safe base64 ASCII."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64u_decode(text: str, strict_canonical: bool = False) -> bytes:
    """Decode unpadded or padded URL-safe base64 string."""
    s = str(text or "").strip()
    if not s:
        raise ValueError("Empty base64url input")
    pad = "=" * ((4 - len(s) % 4) % 4)
    try:
        raw = base64.urlsafe_b64decode(s + pad)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("Malformed base64url encoding") from exc
    if strict_canonical and b64u_encode(raw) != s:
        raise ValueError("Non-canonical base64url padding bits")
    return raw
