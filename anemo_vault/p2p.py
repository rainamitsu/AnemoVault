"""E2EE P2P file transfer: LAN discovery, IPv6 Direct, UPnP IGD, STUN/CGNAT check, Zero-Knowledge Relay."""
from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

from .crypto import AESGCM, HKDF, InvalidTag, X25519PrivateKey, X25519PublicKey, b64u_decode, b64u_encode, hashes, sha256_file, x25519_raw_pub
from .exceptions import Cancelled, VaultError, WrongPassword
from .os_integration import _recv_exact
from .vault_io import VaultStream, is_vault_locked, retry, safe_name, safe_rel, unique_path

# ============================================================================
P2P_DISCOVERY_PORT = 47890
P2P_MAX_FRAME = 8 * 1024 * 1024


def _recv_exact_cancel(sock: socket.socket, n: int, cancel=None, deadline: float | None = None) -> bytes:
    """Receive exact n bytes while honoring periodic cancel checks."""
    if cancel is None:
        return _recv_exact(sock, n)
    buf = bytearray()
    while len(buf) < n:
        if cancel.is_set():
            raise Cancelled()
        if deadline is not None and time.monotonic() > deadline:
            raise TimeoutError("P2P socket read timed out")
        try:
            chunk = sock.recv(n - len(buf))
        except socket.timeout:
            continue
        if not chunk:
            raise EOFError("Connection closed")
        buf.extend(chunk)
    return bytes(buf)


def _send_raw_frame(sock, data: bytes):
    sock.sendall(struct.pack(">I", len(data)) + data)


def _recv_raw_frame(sock, cancel=None, timeout: float = 120.0) -> bytes:
    deadline = (time.monotonic() + timeout) if (cancel is not None and timeout) else None
    hdr = _recv_exact_cancel(sock, 4, cancel=cancel, deadline=deadline)
    (n,) = struct.unpack(">I", hdr)
    if n > P2P_MAX_FRAME:
        raise VaultError("P2P frame too large")
    return _recv_exact_cancel(sock, n, cancel=cancel, deadline=deadline)


class P2PChannel:
    """X25519 + HKDF-SHA256 + AES-256-GCM cift yonlu sifreli P2P kanali."""

    def __init__(self, sock, send_aes: AESGCM, recv_aes: AESGCM, send_dir: int, recv_dir: int, sas: str, cancel=None):
        self.sock = sock
        self.send_aes = send_aes
        self.recv_aes = recv_aes
        self.send_dir = send_dir
        self.recv_dir = recv_dir
        self.sas = sas
        self.cancel = cancel
        self.send_seq = 0
        self.recv_seq = 0
        self._lock = threading.Lock()
        self._recv_lock = threading.Lock()

    def send_enc(self, payload: bytes):
        with self._lock:
            seq = self.send_seq
            self.send_seq += 1
            nonce = struct.pack(">QI", seq, self.send_dir)
            aad = struct.pack(">QB", seq, self.send_dir)
            ct = self.send_aes.encrypt(nonce, payload, aad)
            _send_raw_frame(self.sock, ct)

    def recv_enc(self, timeout: float = 120.0) -> bytes:
        with self._recv_lock:
            ct = _recv_raw_frame(self.sock, cancel=self.cancel, timeout=timeout)
            seq = self.recv_seq
            nonce = struct.pack(">QI", seq, self.recv_dir)
            aad = struct.pack(">QB", seq, self.recv_dir)
            try:
                pt = self.recv_aes.decrypt(nonce, ct, aad)
            except InvalidTag:
                raise WrongPassword("P2P PIN mismatch or tampered data") from None
            self.recv_seq += 1
            return pt

    def send_json(self, obj: dict):
        self.send_enc(json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def recv_json(self) -> dict:
        return json.loads(self.recv_enc().decode("utf-8"))


# RFC 3526 Group 14 (2048-bit MODP safe prime)
_PAKE_P = int(
    "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD1"
    "29024E088A67CC74020BBEA63B139B22514A08798E3404DD"
    "EF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245"
    "E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
    "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3D"
    "C2007CB8A163BF0598DA48361C55D39A69163FA8FD24CF5F"
    "83655D23DCA3AD961C62F356208552BB9ED529077096966D"
    "670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B"
    "E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9"
    "DE2BCBF6955817183995497CEA956AE515D2261898FA0510"
    "15728E5A8AACAA68FFFFFFFFFFFFFFFF",
    16,
)
_PAKE_Q = (_PAKE_P - 1) // 2
_PAKE_BYTES = 256


def _pake_derive_subgen(tag: bytes) -> int:
    """Derive a prime-order subgroup generator (order _PAKE_Q) in Z*_p."""
    ctr = 0
    while True:
        buf = b"".join(hashlib.sha256(tag + struct.pack(">I", i)).digest() for i in range(ctr, ctr + 8))
        ctr += 8
        h = int.from_bytes(buf, "big") % _PAKE_P
        m = pow(h, 2, _PAKE_P)
        if m > 1:
            return m


_PAKE_M = _pake_derive_subgen(b"AnemoVault-AVP2P-v2-M")
_PAKE_N = _pake_derive_subgen(b"AnemoVault-AVP2P-v2-N")


def _pake_pin_scalar(pin: str) -> int:
    pin_bytes = str(pin or "").encode("utf-8")
    raw = hashlib.pbkdf2_hmac("sha256", pin_bytes, b"anemovault-p2p-pake-v2", 60_000, dklen=64)
    return (int.from_bytes(raw, "big") % (_PAKE_Q - 1)) + 1


def _p2p_derive_keys_v2(shared_x: bytes, k_pake: bytes, transcript: bytes, pin: str):
    # Mix X25519 forward secrecy, Group-14 SPAKE2 PAKE, and transcript
    salt = hashlib.sha256(b"anemovault-p2p-salt-v2|" + transcript).digest()
    pin_bytes = str(pin or "").encode("utf-8")
    pin_digest = hashlib.pbkdf2_hmac("sha256", pin_bytes, salt, 10_000, dklen=32)
    ikm = shared_x + k_pake + pin_digest
    master = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b"anemovault-p2p-master-v2").derive(ikm)
    k_s2r = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b"avp2p-s2r-v2").derive(master)
    k_r2s = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b"avp2p-r2s-v2").derive(master)
    sas = hashlib.sha256(b"SAS-v2|" + master + transcript).hexdigest()[:6].upper()
    return AESGCM(k_s2r), AESGCM(k_r2s), sas


def p2p_handshake_sender(sock, pin: str) -> P2PChannel:
    try:
        r_hello = json.loads(_recv_raw_frame(sock).decode("utf-8"))
        if not isinstance(r_hello, dict) or r_hello.get("proto") != "AVP2P-v2":
            raise VaultError("Unsupported P2P protocol")
        r_pub_raw = base64.b64decode(r_hello["pub"], validate=True)
        pake_r_bytes = base64.b64decode(r_hello["pake"], validate=True)
        if len(r_pub_raw) != 32 or len(pake_r_bytes) != _PAKE_BYTES:
            raise VaultError("Invalid peer public key")
        pake_r_val = int.from_bytes(pake_r_bytes, "big")
        if not (1 < pake_r_val < _PAKE_P):
            raise VaultError("Invalid PAKE value")
        r_pub = X25519PublicKey.from_public_bytes(r_pub_raw)
    except VaultError:
        raise
    except Exception as exc:
        raise VaultError("Invalid P2P handshake hello") from exc

    w = _pake_pin_scalar(pin)
    unblind = pow(_PAKE_M, _PAKE_Q - w, _PAKE_P)
    u_val = (pake_r_val * unblind) % _PAKE_P
    if u_val <= 1 or pow(u_val, _PAKE_Q, _PAKE_P) != 1:
        raise WrongPassword("P2P PIN mismatch or invalid PAKE point")

    s_priv = X25519PrivateKey.generate()
    s_pub_raw = x25519_raw_pub(s_priv.public_key())
    y = secrets.randbelow(_PAKE_Q - 2) + 2
    pake_s_val = (pow(2, y, _PAKE_P) * pow(_PAKE_N, w, _PAKE_P)) % _PAKE_P
    pake_s_bytes = pake_s_val.to_bytes(_PAKE_BYTES, "big")
    _send_raw_frame(
        sock,
        json.dumps({
            "proto": "AVP2P-v2",
            "pub": base64.b64encode(s_pub_raw).decode("ascii"),
            "pake": base64.b64encode(pake_s_bytes).decode("ascii"),
        }).encode("utf-8"),
    )

    k_pake = pow(u_val, y, _PAKE_P).to_bytes(_PAKE_BYTES, "big")
    shared_x = s_priv.exchange(r_pub)
    transcript = r_pub_raw + s_pub_raw + pake_r_bytes + pake_s_bytes
    aes_s2r, aes_r2s, sas = _p2p_derive_keys_v2(shared_x, k_pake, transcript, pin)
    ch = P2PChannel(sock, aes_s2r, aes_r2s, send_dir=0, recv_dir=1, sas=sas)
    try:
        auth = ch.recv_json()
    except (ConnectionError, OSError, InvalidTag, VaultError, ValueError):
        raise WrongPassword("P2P PIN mismatch or authentication failed") from None
    if auth.get("auth") != "recv" or not hmac.compare_digest(str(auth.get("sas", "")), sas):
        raise WrongPassword("P2P PIN mismatch")
    ch.send_json({"auth": "send", "sas": sas})
    return ch


def p2p_handshake_receiver(sock, pin: str, cancel=None) -> P2PChannel:
    r_priv = X25519PrivateKey.generate()
    r_pub_raw = x25519_raw_pub(r_priv.public_key())
    w = _pake_pin_scalar(pin)
    x = secrets.randbelow(_PAKE_Q - 2) + 2
    pake_r_val = (pow(2, x, _PAKE_P) * pow(_PAKE_M, w, _PAKE_P)) % _PAKE_P
    pake_r_bytes = pake_r_val.to_bytes(_PAKE_BYTES, "big")
    _send_raw_frame(
        sock,
        json.dumps({
            "proto": "AVP2P-v2",
            "pub": base64.b64encode(r_pub_raw).decode("ascii"),
            "pake": base64.b64encode(pake_r_bytes).decode("ascii"),
        }).encode("utf-8"),
    )
    try:
        s_hello = json.loads(_recv_raw_frame(sock, cancel=cancel, timeout=30.0).decode("utf-8"))
        if not isinstance(s_hello, dict) or s_hello.get("proto") != "AVP2P-v2":
            raise VaultError("Unsupported P2P protocol")
        s_pub_raw = base64.b64decode(s_hello["pub"], validate=True)
        pake_s_bytes = base64.b64decode(s_hello["pake"], validate=True)
        if len(s_pub_raw) != 32 or len(pake_s_bytes) != _PAKE_BYTES:
            raise VaultError("Invalid peer public key")
        pake_s_val = int.from_bytes(pake_s_bytes, "big")
        if not (1 < pake_s_val < _PAKE_P):
            raise VaultError("Invalid PAKE value")
        s_pub = X25519PublicKey.from_public_bytes(s_pub_raw)
    except VaultError:
        raise
    except Exception as exc:
        raise VaultError("Invalid P2P handshake hello") from exc

    unblind = pow(_PAKE_N, _PAKE_Q - w, _PAKE_P)
    v_val = (pake_s_val * unblind) % _PAKE_P
    if v_val <= 1 or pow(v_val, _PAKE_Q, _PAKE_P) != 1:
        raise WrongPassword("P2P PIN mismatch or invalid PAKE point")

    k_pake = pow(v_val, x, _PAKE_P).to_bytes(_PAKE_BYTES, "big")
    shared_x = r_priv.exchange(s_pub)
    transcript = r_pub_raw + s_pub_raw + pake_r_bytes + pake_s_bytes
    aes_s2r, aes_r2s, sas = _p2p_derive_keys_v2(shared_x, k_pake, transcript, pin)
    ch = P2PChannel(sock, aes_r2s, aes_s2r, send_dir=1, recv_dir=0, sas=sas, cancel=cancel)
    ch.send_json({"auth": "recv", "sas": sas})
    try:
        auth = ch.recv_json()
    except Cancelled:
        raise
    except (ConnectionError, OSError, InvalidTag, VaultError, ValueError, TimeoutError):
        raise WrongPassword("P2P PIN mismatch or authentication failed") from None
    if auth.get("auth") != "send" or not hmac.compare_digest(str(auth.get("sas", "")), sas):
        raise WrongPassword("P2P PIN mismatch")
    return ch


def get_local_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        try:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                ips.append(ip)
        finally:
            s.close()
    except OSError:
        pass
    try:
        for res in socket.getaddrinfo(socket.gethostname(), None):
            ip = res[4][0].split("%")[0]
            if ":" in ip:
                # Global IPv6 (link-local fe80:: haric)
                if not ip.startswith(("fe80:", "::1")):
                    if ip not in ips:
                        ips.append(ip)
            elif not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    return ips


def _validate_upnp_url(url: str, expected_ip: str) -> bool:
    try:
        sp = urllib.parse.urlsplit(url)
        if sp.scheme.lower() not in ("http", "https") or not sp.hostname:
            return False
        ip_obj = ipaddress.ip_address(sp.hostname)
        exp_obj = ipaddress.ip_address(expected_ip)
        return ip_obj == exp_obj and ip_obj.is_private and not ip_obj.is_loopback and not ip_obj.is_unspecified
    except ValueError:
        return False


_UPNP_SERVICE_TYPE_RE = re.compile(r"^urn:schemas-upnp-org:service:WAN(?:IP|PPP)Connection:[12]$")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect blocked", headers, fp)


def upnp_discover_control():
    msg = (
        "M-SEARCH * HTTP/1.1\r\n"
        "HOST: 239.255.255.250:1900\r\n"
        'MAN: "ssdp:discover"\r\n'
        "MX: 1\r\n"
        "ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n"
    ).encode("ascii")
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.settimeout(1.5)
    try:
        s.sendto(msg, ("239.255.255.250", 1900))
        locs = []
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline and len(locs) < 16:
            try:
                data, addr = s.recvfrom(4096)
            except socket.timeout:
                break
            text = data.decode("utf-8", errors="replace")
            m = re.search(r"^LOCATION:\s*(.+)$", text, re.I | re.M)
            if m:
                locs.append((m.group(1).strip(), str(addr[0])))
        opener = urllib.request.build_opener(_NoRedirectHandler())
        for loc, peer_ip in locs:
            if not _validate_upnp_url(loc, peer_ip):
                continue
            try:
                with opener.open(loc, timeout=2.0) as resp:
                    xml_data = resp.read(512 * 1024 + 1)
                if len(xml_data) > 512 * 1024:
                    continue
                upper = xml_data.upper()
                if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
                    continue
                root = ET.fromstring(xml_data)
                for svc in root.iter():
                    if svc.tag.endswith("service"):
                        stype = ""
                        curl = ""
                        for ch in svc:
                            if ch.tag.endswith("serviceType"):
                                stype = (ch.text or "").strip()
                            elif ch.tag.endswith("controlURL"):
                                curl = (ch.text or "").strip()
                        if _UPNP_SERVICE_TYPE_RE.match(stype) and curl:
                            full = urllib.parse.urljoin(loc, curl)
                            if _validate_upnp_url(full, peer_ip):
                                return full, stype
            except Exception:
                continue
    except OSError:
        pass
    finally:
        s.close()
    return None, None


def _upnp_soap(control_url, service_type, action, body_xml):
    sp = urllib.parse.urlsplit(str(control_url or ""))
    if sp.scheme not in ("http", "https") or not sp.hostname:
        raise VaultError("Invalid UPnP control URL")
    if not _UPNP_SERVICE_TYPE_RE.match(str(service_type or "")):
        raise VaultError("Invalid UPnP service type")
    envelope = (
        '<?xml version="1.0"?>'
        '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
        's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
        f'<s:Body><u:{action} xmlns:u="{service_type}">{body_xml}</u:{action}></s:Body>'
        "</s:Envelope>"
    ).encode("utf-8")
    req = urllib.request.Request(
        control_url,
        data=envelope,
        headers={
            "Content-Type": 'text/xml; charset="utf-8"',
            "SOAPAction": f'"{service_type}#{action}"',
        },
        method="POST",
    )
    opener = urllib.request.build_opener(_NoRedirectHandler())
    with opener.open(req, timeout=2.5) as resp:
        return resp.read(65536).decode("utf-8", errors="replace")


def upnp_add_port(port: int, local_ip: str):
    ctrl, stype = upnp_discover_control()
    if not ctrl:
        return None
    try:
        ext_xml = _upnp_soap(ctrl, stype, "GetExternalIPAddress", "")
        m = re.search(r"<NewExternalIPAddress>([^<]+)</NewExternalIPAddress>", ext_xml)
        ext_ip = m.group(1).strip() if m else None
        body = (
            f"<NewRemoteHost></NewRemoteHost>"
            f"<NewExternalPort>{port}</NewExternalPort>"
            f"<NewProtocol>TCP</NewProtocol>"
            f"<NewInternalPort>{port}</NewInternalPort>"
            f"<NewInternalClient>{local_ip}</NewInternalClient>"
            f"<NewEnabled>1</NewEnabled>"
            f"<NewPortMappingDescription>AnemoVault P2P</NewPortMappingDescription>"
            f"<NewLeaseDuration>3600</NewLeaseDuration>"
        )
        _upnp_soap(ctrl, stype, "AddPortMapping", body)
        return {"ctrl": ctrl, "stype": stype, "port": port, "ext_ip": ext_ip}
    except Exception:
        return None


def upnp_del_port(mapping):
    if not mapping:
        return
    try:
        body = (
            f"<NewRemoteHost></NewRemoteHost>"
            f"<NewExternalPort>{mapping['port']}</NewExternalPort>"
            f"<NewProtocol>TCP</NewProtocol>"
        )
        _upnp_soap(mapping["ctrl"], mapping["stype"], "DeletePortMapping", body)
    except Exception:
        pass


def encode_p2p_ticket(obj: dict) -> str:
    raw = zlib.compress(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"), 9)
    return "AVP2P1:" + b64u_encode(raw)


def decode_p2p_ticket(code: str) -> dict:
    s = str(code or "").strip()
    if not s.startswith("AVP2P1:"):
        raise VaultError("Invalid P2P Share Code")
    try:
        raw = b64u_decode(s[7:])
        dobj = zlib.decompressobj()
        data = dobj.decompress(raw, 65536)
        if dobj.unconsumed_tail:
            raise ValueError("P2P ticket exceeds maximum decompressed size")
        data += dobj.flush()
        if len(data) > 65536 or not dobj.eof:
            raise ValueError("P2P ticket invalid or truncated")
        obj = json.loads(data.decode("utf-8"))
    except Exception as exc:
        raise VaultError("Invalid P2P Share Code") from exc
    if not isinstance(obj, dict):
        raise VaultError("Invalid P2P Share Code")
    return obj


class P2PRelayServer:
    """Sifir-bilgi P2P sifreli cerceve aktarici (NAT arkasindaki cihazlar icin)."""

    MAX_ROOMS = 256
    MAX_ACTIVE_BRIDGES = 128
    MAX_PENDING_HANDSHAKES = 64
    MAX_CONNS_PER_IP = 8
    ROOM_IDLE_TTL = 120.0
    BRIDGE_IDLE_TIMEOUT = 120.0

    def __init__(self, host="0.0.0.0", port=47891, auth_token: str = "", tls_cert: str = "", tls_key: str = ""):
        self.host = host
        self.port = port
        self.auth_token = str(auth_token or "")
        self.tls_cert = str(tls_cert or "")
        self.tls_key = str(tls_key or "")
        self._ssl_ctx: ssl.SSLContext | None = None
        self._srv = None
        self._stop = threading.Event()
        self._rooms: dict[bytes, list[tuple[bytes, socket.socket, float]]] = {}
        self._room_owners: dict[bytes, tuple[bytes, float]] = {}
        self._active_bridges: set[socket.socket] = set()
        self._pending_handshakes = 0
        self._sock_ips: dict[socket.socket, str] = {}
        self._ip_conns: dict[str, int] = {}
        self._lock = threading.Lock()

    def _release_sock(self, s: socket.socket) -> None:
        with self._lock:
            ip = self._sock_ips.pop(s, None)
            if ip is not None:
                c = self._ip_conns.get(ip, 0)
                if c <= 1:
                    self._ip_conns.pop(ip, None)
                else:
                    self._ip_conns[ip] = c - 1

    def start(self):
        if self.tls_cert or self.tls_key:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(certfile=self.tls_cert, keyfile=self.tls_key)
            self._ssl_ctx = ctx
        else:
            self._ssl_ctx = None
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.host, self.port))
        srv.listen(32)
        srv.settimeout(0.5)
        self._srv = srv
        self.port = srv.getsockname()[1]
        threading.Thread(target=self._accept_loop, daemon=True).start()
        return self.port

    def _accept_loop(self):
        while not self._stop.is_set() and self._srv is not None:
            try:
                conn, addr = self._srv.accept()
                peer_ip = str(addr[0]) if addr else ""
                reject = False
                with self._lock:
                    if (
                        self._pending_handshakes >= self.MAX_PENDING_HANDSHAKES
                        or len(self._active_bridges) >= self.MAX_ACTIVE_BRIDGES
                        or self._ip_conns.get(peer_ip, 0) >= self.MAX_CONNS_PER_IP
                    ):
                        reject = True
                    else:
                        self._pending_handshakes += 1
                        self._sock_ips[conn] = peer_ip
                        self._ip_conns[peer_ip] = self._ip_conns.get(peer_ip, 0) + 1
                if reject:
                    try:
                        conn.close()
                    except OSError:
                        pass
                    continue
                threading.Thread(target=self._handle_client, args=(conn,), daemon=True).start()
            except socket.timeout:
                continue
            except OSError:
                break

    @staticmethod
    def _sock_alive(s: socket.socket) -> bool:
        try:
            if isinstance(s, ssl.SSLSocket) and s.pending() > 0:
                return True
            old_t = s.gettimeout()
            s.settimeout(0.0)
            try:
                if isinstance(s, ssl.SSLSocket):
                    peek = socket.socket.recv(s, 1, socket.MSG_PEEK)
                else:
                    peek = s.recv(1, socket.MSG_PEEK)
                return peek != b""
            except (BlockingIOError, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                return True
            except OSError:
                return False
            finally:
                try:
                    s.settimeout(old_t)
                except OSError:
                    pass
        except OSError:
            return False

    def _handle_client(self, conn: socket.socket):
        peer = None
        pending_released = False

        def _done_pending():
            nonlocal pending_released
            if not pending_released:
                pending_released = True
                with self._lock:
                    self._pending_handshakes = max(0, self._pending_handshakes - 1)

        try:
            conn.settimeout(30)
            if self._ssl_ctx is not None:
                ssl_conn = self._ssl_ctx.wrap_socket(conn, server_side=True)
                with self._lock:
                    ip = self._sock_ips.pop(conn, "")
                    if ip:
                        self._sock_ips[ssl_conn] = ip
                conn = ssl_conn
                conn.settimeout(30)

            hdr = _recv_exact(conn, 6 + 32 + 1 + 32 + 32)
            _done_pending()
            if hdr[:6] != b"AVRLY2":
                self._release_sock(conn)
                conn.close()
                return
            room_id = hdr[6:38]
            role = hdr[38:39]
            peer_secret = hdr[39:71]
            auth_mac = hdr[71:103]
            if role not in (b"S", b"R"):
                self._release_sock(conn)
                conn.close()
                return
            if self.auth_token:
                exp_mac = hmac.new(
                    self.auth_token.encode("utf-8"),
                    b"AVRLY2|" + room_id + role + peer_secret,
                    "sha256",
                ).digest()
                if not hmac.compare_digest(auth_mac, exp_mac):
                    self._release_sock(conn)
                    conn.close()
                    return

            now = time.monotonic()
            stale_close = []
            rejected = False
            with self._lock:
                if len(self._active_bridges) >= self.MAX_ACTIVE_BRIDGES:
                    rejected = True
                else:
                    for rk in list(self._rooms.keys()):
                        kept = []
                        for r, psock, ts in self._rooms[rk]:
                            if now - ts > self.ROOM_IDLE_TTL or not self._sock_alive(psock):
                                stale_close.append(psock)
                            else:
                                kept.append((r, psock, ts))
                        if kept:
                            self._rooms[rk] = kept
                        else:
                            self._rooms.pop(rk, None)
                    for ok_id, (_sec, ots) in list(self._room_owners.items()):
                        if ok_id not in self._rooms and (now - ots) > self.ROOM_IDLE_TTL * 5:
                            self._room_owners.pop(ok_id, None)

                    if room_id not in self._rooms and len(self._rooms) >= self.MAX_ROOMS:
                        rejected = True
                    elif role == b"S":
                        if peer_secret == b"\x00" * 32:
                            rejected = True
                        else:
                            prev_owner = self._room_owners.get(room_id)
                            if prev_owner is not None and not hmac.compare_digest(prev_owner[0], peer_secret):
                                rejected = True
                            else:
                                self._room_owners[room_id] = (peer_secret, now)

                    if not rejected:
                        lst = self._rooms.get(room_id, [])
                        alive_lst = []
                        for r, psock, ts in lst:
                            if peer is None and r != role:
                                peer = psock
                            elif r == role:
                                stale_close.append(psock)
                            else:
                                alive_lst.append((r, psock, ts))
                        if alive_lst:
                            self._rooms[room_id] = alive_lst
                        else:
                            self._rooms.pop(room_id, None)
                        if peer is None:
                            self._rooms.setdefault(room_id, []).append((role, conn, now))

            for sc in stale_close:
                self._release_sock(sc)
                try:
                    sc.close()
                except OSError:
                    pass
            if rejected:
                self._release_sock(conn)
                conn.close()
                return
            if peer is None:
                return
            conn.settimeout(30)
            peer.settimeout(30)
            conn.sendall(b"AVRLY_OK")
            peer.sendall(b"AVRLY_OK")
            self._bridge(conn, peer)
        except Exception:
            _done_pending()
            for s in (conn, peer):
                if s is not None:
                    self._release_sock(s)
                    try:
                        s.close()
                    except OSError:
                        pass

    def _bridge(self, a: socket.socket, b: socket.socket):
        try:
            a.settimeout(self.BRIDGE_IDLE_TIMEOUT)
            b.settimeout(self.BRIDGE_IDLE_TIMEOUT)
        except OSError:
            pass
        with self._lock:
            self._active_bridges.update((a, b))
        fin_lock = threading.Lock()
        alive = [2]

        def pump(src, dst):
            try:
                while not self._stop.is_set():
                    data = src.recv(65536)
                    if not data:
                        break
                    dst.sendall(data)
                try:
                    dst.shutdown(socket.SHUT_WR)
                except OSError:
                    pass
            except OSError:
                try:
                    dst.shutdown(socket.SHUT_WR)
                except OSError:
                    pass
            finally:
                with fin_lock:
                    alive[0] -= 1
                    is_last = (alive[0] == 0)
                if is_last:
                    with self._lock:
                        self._active_bridges.discard(a)
                        self._active_bridges.discard(b)
                    self._release_sock(a)
                    self._release_sock(b)
                    for s in (a, b):
                        try:
                            s.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                        try:
                            s.close()
                        except OSError:
                            pass

        t1 = threading.Thread(target=pump, args=(a, b), daemon=True)
        t2 = threading.Thread(target=pump, args=(b, a), daemon=True)
        t1.start()
        t2.start()

    def stop(self):
        self._stop.set()
        if self._srv is not None:
            try:
                self._srv.close()
            except OSError:
                pass
            self._srv = None
        with self._lock:
            for lst in self._rooms.values():
                for _r, s, _ts in lst:
                    try:
                        s.close()
                    except OSError:
                        pass
            self._rooms.clear()
            self._room_owners.clear()
            for s in list(self._active_bridges):
                try:
                    s.close()
                except OSError:
                    pass
            self._active_bridges.clear()
            self._sock_ips.clear()
            self._ip_conns.clear()
            self._pending_handshakes = 0


class LanDiscovery:
    """Intersiz ayni agdaki AnemoVault P2P paylasimlarini UDP Broadcast ile kesfeder."""

    MAX_PEERS = 64

    def __init__(self, on_peers_changed=None):
        self.on_peers_changed = on_peers_changed
        self.peers: dict[str, dict] = {}
        self._stop = threading.Event()
        self._sock = None
        self._broadcast_payload = None
        self._lock = threading.Lock()

    def start(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(0.5)
        try:
            s.bind(("", P2P_DISCOVERY_PORT))
        except OSError:
            s.bind(("", 0))
        self._sock = s
        threading.Thread(target=self._listen_loop, daemon=True).start()
        threading.Thread(target=self._announce_loop, daemon=True).start()

    def set_share(self, info: dict | None):
        with self._lock:
            self._broadcast_payload = info

    def _announce_loop(self):
        while not self._stop.is_set():
            sock = self._sock
            if sock is None:
                break
            with self._lock:
                pl = copy.copy(self._broadcast_payload) if self._broadcast_payload else None
            if pl is not None:
                raw = json.dumps(pl, ensure_ascii=False).encode("utf-8")
                targets = {"255.255.255.255"}
                for ip in get_local_ips():
                    if "." in ip:
                        parts = ip.split(".")
                        if len(parts) == 4:
                            targets.add(f"{parts[0]}.{parts[1]}.{parts[2]}.255")
                for bcast in targets:
                    try:
                        sock.sendto(raw, (bcast, P2P_DISCOVERY_PORT))
                    except OSError:
                        pass
            self._stop.wait(1.5)

    def _prune_stale_peers(self) -> None:
        now = time.monotonic()
        removed = False
        with self._lock:
            for k in [k for k, v in self.peers.items() if now - v.get("seen", 0) > 6.0]:
                self.peers.pop(k, None)
                removed = True
        if removed and self.on_peers_changed:
            self.on_peers_changed()

    def _listen_loop(self):
        last_prune = time.monotonic()
        while not self._stop.is_set():
            sock = self._sock
            if sock is None:
                break
            try:
                data, addr = sock.recvfrom(8192)
                obj = json.loads(data.decode("utf-8"))
                if obj.get("magic") == "AVP2P_LAN":
                    sid = str(obj["id"])
                    obj["ip"] = addr[0]
                    obj["seen"] = time.monotonic()
                    changed = False
                    with self._lock:
                        prev = self.peers.get(sid)
                        if prev is None:
                            if len(self.peers) >= self.MAX_PEERS:
                                continue
                            changed = True
                        else:
                            old_cmp = {k: v for k, v in prev.items() if k != "seen"}
                            new_cmp = {k: v for k, v in obj.items() if k != "seen"}
                            changed = (old_cmp != new_cmp)
                        self.peers[sid] = obj
                    if changed and self.on_peers_changed:
                        self.on_peers_changed()
            except socket.timeout:
                pass
            except Exception:
                continue
            now = time.monotonic()
            if now - last_prune >= 1.0:
                last_prune = now
                self._prune_stale_peers()

    def get_peers(self):
        now = time.monotonic()
        with self._lock:
            return [copy.copy(v) for v in self.peers.values() if now - v.get("seen", 0) <= 6.0]

    def stop(self):
        self._stop.set()
        sock = self._sock
        self._sock = None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass


def is_cgnat_or_private_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(str(ip_str).split("%")[0].strip())
        if isinstance(ip_obj, ipaddress.IPv4Address):
            cgnat_net = ipaddress.IPv4Network("100.64.0.0/10")
            if ip_obj in cgnat_net:
                return True
        return bool(ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved or ip_obj.is_multicast)
    except ValueError:
        return True


def _stun_parse_resp(data: bytes, txid: bytes):
    if len(data) < 20:
        return None
    msg_type, msg_len, cookie = struct.unpack("!HHI", data[:8])
    if msg_type != 0x0101 or cookie != 0x2112A442 or data[8:20] != txid:
        return None
    pos = 20
    end = min(len(data), 20 + msg_len)
    fallback = None
    while pos + 4 <= end:
        atype, alen = struct.unpack("!HH", data[pos:pos + 4])
        val = data[pos + 4:pos + 4 + alen]
        pos += 4 + ((alen + 3) & ~3)
        if len(val) < 4:
            continue
        fam = val[1]
        if atype == 0x0020 and fam == 0x01 and len(val) >= 8:  # XOR-MAPPED-ADDRESS IPv4
            xport = struct.unpack("!H", val[2:4])[0] ^ 0x2112
            xip = struct.unpack("!I", val[4:8])[0] ^ 0x2112A442
            return str(ipaddress.IPv4Address(xip)), xport
        if atype == 0x0001 and fam == 0x01 and len(val) >= 8 and fallback is None:  # MAPPED-ADDRESS IPv4
            port = struct.unpack("!H", val[2:4])[0]
            ip = str(ipaddress.IPv4Address(val[4:8]))
            fallback = (ip, port)
    return fallback


def stun_public_endpoint(servers=(("stun.l.google.com", 19302), ("stun1.l.google.com", 19302), ("stun.cloudflare.com", 3478)), timeout=2.0):
    for host, port in servers:
        s = None
        try:
            txid = secrets.token_bytes(12)
            req = struct.pack("!HHI", 0x0001, 0, 0x2112A442) + txid
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(timeout)
            s.sendto(req, (host, port))
            resp, _ = s.recvfrom(2048)
            parsed = _stun_parse_resp(resp, txid)
            if parsed:
                return {"ip": parsed[0], "port": parsed[1], "server": f"{host}:{port}"}
        except OSError:
            continue
        finally:
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
    return None


def _parse_relay_spec(s: str, default_port=47891):
    s = str(s or "").strip()
    scheme = "tcp"
    for pref in ("tls://", "tcp://", "https://", "http://"):
        if s.lower().startswith(pref):
            scheme = "tls" if pref in ("tls://", "https://") else "tcp"
            s = s[len(pref):].split("/", 1)[0].strip()
            break
    if not s:
        return None
    if s.startswith("[") and "]" in s:
        host, _, rest = s[1:].partition("]")
        port = int(rest[1:]) if rest.startswith(":") and rest[1:].isdigit() else default_port
        return (scheme, host, port) if (host and 1 <= port <= 65535) else None
    if ":" in s and s.count(":") == 1:
        host, p = s.split(":", 1)
        port = int(p) if p.isdigit() else default_port
        return (scheme, host.strip(), port) if (host.strip() and 1 <= port <= 65535) else None
    return (scheme, s, default_port)


def _parse_host_port(s: str, default_port=47891):
    spec = _parse_relay_spec(s, default_port=default_port)
    return (spec[1], spec[2]) if spec else None


def _parse_relay_list(spec: str) -> list[str]:
    out = []
    seen = set()
    for part in re.split(r"[,;\s]+", str(spec or "").strip()):
        part = part.strip()
        if not part:
            continue
        sp = _parse_relay_spec(part)
        if sp:
            scheme, host, port = sp
            hp_str = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
            norm = f"tls://{hp_str}" if scheme == "tls" else hp_str
            if norm not in seen:
                seen.add(norm)
                out.append(norm)
    return out


def _connect_relay_sock(r_addr: str, timeout: float = 10.0, tls_ca: str = "") -> socket.socket | None:
    spec = _parse_relay_spec(r_addr)
    if not spec:
        return None
    scheme, host, port = spec
    raw_sock = socket.create_connection((host, port), timeout=timeout)
    if scheme != "tls":
        return raw_sock
    try:
        ctx = ssl.create_default_context(cafile=tls_ca) if tls_ca else ssl.create_default_context()
        return ctx.wrap_socket(raw_sock, server_hostname=host)
    except Exception:
        try:
            raw_sock.close()
        except OSError:
            pass
        raise


def _send_relay_hello(
    sock: socket.socket,
    room_id: bytes,
    role: bytes,
    peer_secret: bytes,
    auth_token: str = "",
) -> None:
    if auth_token:
        mac = hmac.new(
            auth_token.encode("utf-8"),
            b"AVRLY2|" + room_id + role + peer_secret,
            "sha256",
        ).digest()
    else:
        mac = b"\x00" * 32
    sock.sendall(b"AVRLY2" + room_id + role + peer_secret + mac)


class P2PSenderSession:
    """Disk dosyalarini veya acik kasadaki dosyalari E2EE P2P ile sunar (LAN + Direct + Relay)."""

    MAX_ACTIVE_CONNS = 32
    MAX_GLOBAL_PIN_FAILS = 30
    MAX_PEER_PIN_FAILS = 10

    def __init__(
        self,
        items,
        pin: str,
        relay_addr: str = "",
        log_cb=None,
        vault=None,
        public_ep: str = "",
        relay_auth: str = "",
        tls_ca: str = "",
        sas_confirm_cb=None,
    ):
        norm_items = []
        for it in items:
            if isinstance(it, dict):
                norm_items.append(dict(it))
            else:
                p = Path(it)
                if p.is_file():
                    norm_items.append({"rel": p.name, "path": p, "size": p.stat().st_size, "sha": ""})
                elif p.is_dir():
                    base_name = safe_name(p.name)
                    for dp, _dn, fn in os.walk(p):
                        for fn_name in sorted(fn):
                            fp = Path(dp) / fn_name
                            if fp.is_symlink():
                                continue
                            rel = (Path(base_name) / fp.relative_to(p)).as_posix()
                            try:
                                norm_items.append({"rel": rel, "path": fp, "size": fp.stat().st_size, "sha": ""})
                            except OSError:
                                pass
        self.items = norm_items  # list of {"rel": str, "path": Path | None, "vault": Vault | None, "entry": Entry | None, "size": int, "sha": str}
        self.pin = pin
        self.relay_addr = relay_addr.strip()
        self.public_ep = public_ep.strip()
        self.relay_auth = str(relay_auth or "")
        self.tls_ca = str(tls_ca or "")
        self.sas_confirm_cb = sas_confirm_cb
        self.relays = _parse_relay_list(self.relay_addr)
        self.log_cb = log_cb or (lambda m: None)
        self.vault = vault
        self.share_id = secrets.token_hex(16)
        self._relay_owner_secret = secrets.token_bytes(32)
        self.port = 0
        self.ticket = ""
        self.upnp_mapping = None
        self._stop = threading.Event()
        self._srv_v4 = None
        self._srv_v6 = None
        self._manifest_lock = threading.Lock()
        self._conn_lock = threading.Lock()
        self._active_conns: set[socket.socket] = set()
        self._peer_sem = threading.Semaphore(8)
        self._fail_lock = threading.Lock()
        self._failed_peers: dict[str, tuple[int, float]] = {}
        self._global_pin_fails = 0

    def _prep_manifest(self):
        if self.vault is not None and is_vault_locked(self.vault):
            raise VaultError("Vault is locked")
        with self._manifest_lock:
            manifest = []
            for it in self.items:
                if it.get("path") is not None:
                    p = it["path"]
                    st = p.stat()
                    if it.get("size") != st.st_size or it.get("_mtime") != st.st_mtime or not it.get("sha"):
                        it["size"] = st.st_size
                        it["_mtime"] = st.st_mtime
                        it["sha"] = sha256_file(p)
                elif not it.get("sha") and it.get("entry") is not None:
                    v_obj = it["vault"]
                    if is_vault_locked(v_obj):
                        raise VaultError("Vault is locked")
                    e = it["entry"]
                    if e.sha:
                        it["sha"] = e.sha
                    else:
                        h = hashlib.sha256()
                        for ch in v_obj.iter_chunks(e):
                            h.update(ch)
                        it["sha"] = h.hexdigest()
                manifest.append({"rel": it["rel"], "size": int(it["size"]), "sha": it["sha"]})
            return manifest

    def start(self, try_upnp=True):
        # TCP dinleyici baslat (IPv4 ve mumkunse IPv6)
        srv4 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv4.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv4.bind(("0.0.0.0", 0))
        srv4.listen(8)
        srv4.settimeout(0.5)
        self._srv_v4 = srv4
        self.port = srv4.getsockname()[1]
        threading.Thread(target=self._accept_loop, args=(srv4,), daemon=True).start()

        try:
            srv6 = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
            srv6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            srv6.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv6.bind(("::", self.port))
            srv6.listen(8)
            srv6.settimeout(0.5)
            self._srv_v6 = srv6
            threading.Thread(target=self._accept_loop, args=(srv6,), daemon=True).start()
        except OSError:
            self._srv_v6 = None

        ips = get_local_ips()
        v4_ips = [ip for ip in ips if ":" not in ip]
        v6_ips = [ip for ip in ips if ":" in ip]
        endpoints = [[ip, self.port] for ip in (v4_ips + v6_ips)]
        if not any(ep[0] == "127.0.0.1" for ep in endpoints):
            endpoints.append(["127.0.0.1", self.port])

        if self.public_ep:
            pep = _parse_host_port(self.public_ep, default_port=self.port)
            if pep:
                endpoints.insert(0, [pep[0], pep[1]])
                self.log_cb(f"Public Endpoint added: {pep[0]}:{pep[1]}")

        if try_upnp and ips:
            v4 = next((ip for ip in ips if "." in ip), None)
            if v4:
                m = upnp_add_port(self.port, v4)
                if m is not None:
                    self.upnp_mapping = m
                    ext_ip = m.get("ext_ip")
                    if ext_ip:
                        if is_cgnat_or_private_ip(ext_ip):
                            self.log_cb(f"UPnP mapped port {self.port}, but WAN IP ({ext_ip}) is CGNAT/private — use Relay or Tunnel for cross-internet.")
                        else:
                            endpoints.insert(0, [ext_ip, self.port])
                            self.log_cb(f"UPnP Public IP OK: {ext_ip}:{self.port}")
                else:
                    self.log_cb("UPnP: N/A (checking IPv6 / STUN / Relay...)")

        stun = stun_public_endpoint(timeout=1.5)
        v6s = [ip for ip in ips if ":" in ip and not is_cgnat_or_private_ip(ip)]
        if stun:
            upnp_ext = self.upnp_mapping.get("ext_ip") if self.upnp_mapping else None
            if upnp_ext and upnp_ext != stun["ip"] and not is_cgnat_or_private_ip(stun["ip"]):
                self.log_cb(f"Double NAT / CGNAT detected (Router WAN={upnp_ext}, Public STUN={stun['ip']}). Cross-internet requires Relay or Public Tunnel.")
            else:
                self.log_cb(f"Public IPv4 (STUN): {stun['ip']}" + ("" if (self.public_ep or (self.upnp_mapping and not is_cgnat_or_private_ip(upnp_ext or ""))) else " — Direct requires UPnP/Port-Forward or Relay"))
        if v6s:
            self.log_cb(f"Global IPv6 Direct Ready: {v6s[0]}:{self.port}")

        for r_addr in self.relays:
            threading.Thread(target=self._relay_loop, args=(r_addr,), daemon=True).start()

        t_obj = {
            "v": 1, "id": self.share_id, "ep": endpoints,
            "relay": self.relays[0] if self.relays else "",
            "relays": self.relays, "n": len(self.items),
            "sz": sum(int(i["size"]) for i in self.items),
            "host": socket.gethostname(),
        }
        self.ticket = encode_p2p_ticket(t_obj)
        return self.ticket

    def _accept_loop(self, srv):
        while not self._stop.is_set():
            try:
                conn, addr = srv.accept()
                with self._conn_lock:
                    if len(self._active_conns) >= self.MAX_ACTIVE_CONNS:
                        try:
                            conn.close()
                        except OSError:
                            pass
                        continue
                    self._active_conns.add(conn)
                try:
                    threading.Thread(target=self._serve_conn, args=(conn, str(addr[0])), daemon=True).start()
                except Exception:
                    with self._conn_lock:
                        self._active_conns.discard(conn)
                    try:
                        conn.close()
                    except OSError:
                        pass
            except socket.timeout:
                continue
            except OSError:
                break

    def _relay_loop(self, relay_addr: str = ""):
        r_addr = relay_addr or self.relay_addr
        if not _parse_relay_spec(r_addr):
            return
        room_id = hashlib.sha256(self.share_id.encode("utf-8")).digest()
        fails = 0
        while not self._stop.is_set():
            s = None
            handed_off = False
            try:
                s = _connect_relay_sock(r_addr, timeout=10.0, tls_ca=self.tls_ca)
                if s is None:
                    return
                with self._conn_lock:
                    self._active_conns.add(s)
                _send_relay_hello(s, room_id, b"S", self._relay_owner_secret, self.relay_auth)
                s.settimeout(1.0)
                ack_buf = bytearray()
                while len(ack_buf) < 8 and not self._stop.is_set():
                    try:
                        chunk = s.recv(8 - len(ack_buf))
                        if not chunk:
                            break
                        ack_buf.extend(chunk)
                    except socket.timeout:
                        continue
                if self._stop.is_set():
                    try:
                        s.close()
                    except OSError:
                        pass
                    break
                if bytes(ack_buf) == b"AVRLY_OK":
                    fails = 0
                    self.log_cb(f"Relay paired ({r_addr})")
                    if not self._peer_sem.acquire(timeout=2.0):
                        try:
                            s.close()
                        except OSError:
                            pass
                        continue
                    handed_off = True

                    def _run_relay_peer(sock_obj=s, lbl=f"Relay:{r_addr}"):
                        try:
                            self._serve_conn(sock_obj, lbl, is_relay=True)
                        finally:
                            self._peer_sem.release()

                    threading.Thread(target=_run_relay_peer, daemon=True).start()
                else:
                    fails += 1
                    s.close()
                    self._stop.wait(min(30.0, 1.0 * (2 ** min(fails - 1, 5))))
            except Exception:
                fails += 1
                if s is not None:
                    try:
                        s.close()
                    except OSError:
                        pass
                if not self._stop.is_set():
                    self._stop.wait(min(30.0, 1.0 * (2 ** min(fails - 1, 5))))
            finally:
                if s is not None and not handed_off:
                    with self._conn_lock:
                        self._active_conns.discard(s)
                    try:
                        s.close()
                    except OSError:
                        pass

    def _serve_conn(self, sock: socket.socket, peer_label: str, is_relay: bool = False):
        with self._conn_lock:
            self._active_conns.add(sock)
        try:
            with self._fail_lock:
                fails, locked_until = self._failed_peers.get(peer_label, (0, 0.0))
                if not is_relay and fails >= self.MAX_PEER_PIN_FAILS:
                    self.log_cb(f"Blocked peer after repeated wrong PIN ({peer_label})")
                    return
                if fails >= 5 and time.monotonic() < locked_until:
                    self.log_cb(f"Rate-limited peer ({peer_label})")
                    return
                if self._global_pin_fails >= self.MAX_GLOBAL_PIN_FAILS and fails > 0:
                    self.log_cb("P2P global wrong-PIN threshold reached; consider rotating share PIN")
                    return
            sock.settimeout(30)
            try:
                ch = p2p_handshake_sender(sock, self.pin)
            except WrongPassword:
                with self._fail_lock:
                    self._global_pin_fails += 1
                    c, _ = self._failed_peers.get(peer_label, (0, 0.0))
                    c += 1
                    if is_relay:
                        wait_s = min(5.0, 1.0 * c)
                    else:
                        wait_s = min(60.0, 2.0 ** max(0, c - 3)) if c >= 3 else 0.0
                    self._failed_peers[peer_label] = (c, time.monotonic() + wait_s)
                raise
            with self._fail_lock:
                self._failed_peers.pop(peer_label, None)
            sock.settimeout(120)
            self.log_cb(f"E2EE OK ({peer_label}) | SAS: {ch.sas}")
            if self.sas_confirm_cb is not None and not self.sas_confirm_cb(ch.sas):
                raise VaultError("SAS verification rejected")
            manifest = self._prep_manifest()
            ch.send_json({"files": manifest})
            for it, man_it in zip(self.items, manifest):
                if self._stop.is_set():
                    break
                ch.send_json(man_it)
                if it.get("path") is not None:
                    with open(it["path"], "rb") as f:
                        while True:
                            buf = f.read(256 * 1024)
                            if not buf:
                                break
                            ch.send_enc(buf)
                elif it.get("entry") is not None:
                    v_obj = it["vault"]
                    if is_vault_locked(v_obj):
                        raise VaultError("Vault is locked")
                    cm = v_obj.open_entry_stream(it["entry"]) if getattr(v_obj, "is_archive", False) else VaultStream(v_obj, it["entry"])
                    with cm as st:
                        while True:
                            buf = st.read(256 * 1024)
                            if not buf:
                                break
                            ch.send_enc(buf)
                ch.send_enc(b"")  # EOF marker for this file
            ch.send_json({"done": True})
            ack = ch.recv_json()
            if ack.get("ack"):
                self.log_cb(f"Transfer OK -> {peer_label}")
        except Exception as exc:
            self.log_cb(f"Peer error ({peer_label}): {exc}")
        finally:
            with self._conn_lock:
                self._active_conns.discard(sock)
            try:
                sock.close()
            except OSError:
                pass

    def lan_beacon(self):
        return {
            "magic": "AVP2P_LAN",
            "id": self.share_id,
            "host": socket.gethostname(),
            "port": self.port,
            "n": len(self.items),
            "sz": sum(int(i["size"]) for i in self.items),
            "ticket": self.ticket,
        }

    def stop(self):
        self._stop.set()
        for srv in (self._srv_v4, self._srv_v6):
            if srv is not None:
                try:
                    srv.close()
                except OSError:
                    pass
        self._srv_v4 = self._srv_v6 = None
        with self._conn_lock:
            for cs in list(self._active_conns):
                try:
                    cs.close()
                except OSError:
                    pass
            self._active_conns.clear()
        if self.upnp_mapping is not None:
            upnp_del_port(self.upnp_mapping)
            self.upnp_mapping = None


def p2p_receive_files(
    ticket_or_obj,
    pin: str,
    dest_dir: Path,
    prog=None,
    cancel=None,
    sas_cb=None,
    sas_confirm_cb=None,
    relay_auth: str = "",
    tls_ca: str = "",
):
    """P2P alici: Direct (IPv4/IPv6) dener, basarisizsa Relay uzerinden E2EE indirir ve SHA-256 dogrular."""
    t = decode_p2p_ticket(ticket_or_obj) if isinstance(ticket_or_obj, str) else dict(ticket_or_obj)
    sock = None
    last_err = None
    tried_eps = set()
    for ip, port in t.get("ep", []):
        key = (str(ip), int(port))
        if key in tried_eps:
            continue
        tried_eps.add(key)
        if cancel is not None and cancel.is_set():
            raise Cancelled()
        try:
            sock = socket.create_connection(key, timeout=2.0)
            break
        except OSError as exc:
            last_err = exc
            sock = None
    relay_cands = []
    for r in (t.get("relays") or []):
        for norm in _parse_relay_list(r):
            if norm not in relay_cands:
                relay_cands.append(norm)
    if t.get("relay"):
        for norm in _parse_relay_list(t["relay"]):
            if norm not in relay_cands:
                relay_cands.append(norm)
    if sock is None and relay_cands:
        for r_addr in relay_cands:
            if cancel is not None and cancel.is_set():
                raise Cancelled()
            s = None
            try:
                s = _connect_relay_sock(r_addr, timeout=5.0, tls_ca=tls_ca)
                if s is None:
                    continue
                room_id = hashlib.sha256(str(t["id"]).encode("utf-8")).digest()
                _send_relay_hello(s, room_id, b"R", secrets.token_bytes(32), relay_auth)
                s.settimeout(1.0)
                ack = _recv_exact_cancel(s, 8, cancel=cancel, deadline=time.monotonic() + 10.0)
                if ack == b"AVRLY_OK":
                    sock = s
                    break
            except Cancelled:
                raise
            except (OSError, ssl.SSLError, EOFError, ConnectionError, TimeoutError) as exc:
                last_err = exc
            finally:
                if s is not None and sock is not s:
                    try:
                        s.close()
                    except OSError:
                        pass
    if sock is None:
        hint = " (If across the internet behind NAT/CGNAT, set a Relay Server or Public Endpoint/Tunnel.)" if not relay_cands else ""
        raise VaultError(f"Could not connect to peer: {last_err}{hint}")

    saved = []
    try:
        sock.settimeout(1.0 if cancel is not None else 30.0)
        ch = p2p_handshake_receiver(sock, pin, cancel=cancel)
        sock.settimeout(1.0 if cancel is not None else 120.0)
        if sas_cb:
            sas_cb(ch.sas)
        if sas_confirm_cb is not None and not sas_confirm_cb(ch.sas):
            raise VaultError("SAS verification rejected")
        manifest = ch.recv_json()
        files = manifest.get("files", [])
        total_bytes = sum(int(f.get("size", 0)) for f in files)
        if prog is not None:
            prog.set_total(total_bytes)
        dest_root = Path(dest_dir).resolve()
        dest_root.mkdir(parents=True, exist_ok=True)
        for exp in files:
            if cancel is not None and cancel.is_set():
                raise Cancelled()
            meta = ch.recv_json()
            raw_rel = str(meta["rel"])
            exp_rel = str(exp.get("rel", ""))
            exp_size = int(exp.get("size", -1))
            exp_sha = str(exp.get("sha", ""))
            if raw_rel != exp_rel or int(meta.get("size", -1)) != exp_size or str(meta.get("sha", "")) != exp_sha or exp_size < 0:
                raise VaultError(f"Manifest mismatch: {raw_rel}")
            if not raw_rel or raw_rel.startswith(("/", "\\")) or ":" in raw_rel or ".." in raw_rel.replace("\\", "/").split("/"):
                raise VaultError("Path traversal rejected")
            clean_rel = safe_rel(raw_rel)
            if not clean_rel.parts:
                raise VaultError("Invalid incoming path")
            target = unique_path((dest_root / clean_rel).resolve())
            if dest_root not in target.parents:
                raise VaultError("Path traversal rejected")
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(f"{target.name}.{secrets.token_hex(4)}.p2p")
            if prog is not None:
                prog.set_label(raw_rel)
            sha = hashlib.sha256()
            got_sz = 0
            try:
                with open(tmp, "wb") as out:
                    while True:
                        if cancel is not None and cancel.is_set():
                            raise Cancelled()
                        chunk = ch.recv_enc()
                        if not chunk:
                            break
                        if got_sz + len(chunk) > exp_size:
                            raise VaultError(f"Size overflow: {raw_rel}")
                        out.write(chunk)
                        sha.update(chunk)
                        got_sz += len(chunk)
                        if prog is not None:
                            prog.add(len(chunk))
                if got_sz != exp_size or sha.hexdigest() != exp_sha:
                    raise VaultError(f"Integrity mismatch: {raw_rel}")
                retry(lambda: os.replace(tmp, target))
                saved.append(target)
            except BaseException:
                tmp.unlink(missing_ok=True)
                raise
        fin = ch.recv_json()
        if not fin.get("done"):
            raise VaultError("Incomplete P2P transfer")
        ch.send_json({"ack": True})
        return saved, ch.sas
    finally:
        try:
            sock.close()
        except OSError:
            pass

