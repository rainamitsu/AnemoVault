"""Embedded loopback HTTP server for HTML/CSS/JS assets, RAM-streamed media, thumbnails, and PDF rendering."""
from __future__ import annotations

import hmac
import io
import json
import mimetypes
import secrets
import select
import socket
import sys
import threading
import time
import urllib.parse
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..config import (
    CHUNK, HAS_PDF, HAS_PIL, IMAGE_EXT, PDF_EXT,
    Image, ImageOps, RES_BEST, pdfium,
)
from ..exceptions import VaultError
from ..vault_io import Entry, VaultStream, parse_byte_range

_WEB_DIR = Path(__file__).resolve().parent / "web"
_ASSET_MIMES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".json": "application/json; charset=utf-8",
    ".woff2": "font/woff2",
}
_MEDIA_MIMES = {
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".jfif": "image/jpeg",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".ico": "image/x-icon",
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".mkv": "video/x-matroska",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".avi": "video/x-msvideo",
    ".ogv": "video/ogg",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/opus",
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".pdf": "application/pdf",
}
_DANGEROUS_MEDIA_MIMES = frozenset({
    "text/html",
    "application/xhtml+xml",
    "image/svg+xml",
    "application/javascript",
    "text/javascript",
    "text/xml",
})
_DANGEROUS_MEDIA_EXTS = frozenset({
    ".html", ".htm", ".xhtml", ".svg", ".svgz", ".js", ".mjs", ".xml",
})
_CSP_HEADER = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' blob: data:; media-src 'self' blob:; "
    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)


def _thumb_mime(raw: bytes) -> str:
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return "image/png"


def _compress_thumb_for_vault(raw_png: bytes) -> bytes:
    if not HAS_PIL or Image is None:
        return raw_png
    try:
        with Image.open(io.BytesIO(raw_png)) as im:
            out = io.BytesIO()
            im.save(out, format="WEBP", quality=78, method=4)
            webp = out.getvalue()
            if 0 < len(webp) < len(raw_png):
                return webp
    except Exception:
        pass
    return raw_png


class _ExclusiveThreadingHTTPServer(ThreadingHTTPServer):
    """Loopback HTTP server with exclusive port binding on Windows to prevent port hijacking."""

    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        if sys.platform.startswith("win") and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class LocalWebServer:
    """Loopback-only token-gated HTTP server for the pywebview UI and RAM vault media."""

    def __init__(self, api_provider, enable_http_api: bool = False):
        self._api_provider = api_provider
        self.token = secrets.token_urlsafe(32)
        self._ram_cache: OrderedDict[tuple[str, int, int, int], bytes] = OrderedDict()
        self._thumb_cache: OrderedDict[tuple[str, int, int, int], bytes] = OrderedDict()
        self._pdf_cache: OrderedDict[tuple[str, int, int], bytes] = OrderedDict()
        self._thumb_flush_timers: dict[str, threading.Timer] = {}
        self._req_sem = threading.BoundedSemaphore(32)
        self._lock = threading.RLock()
        self.httpd: ThreadingHTTPServer | None = None
        self.port = 0
        self.request_count = 0
        self.enable_http_api = bool(enable_http_api)
        self.last_heartbeat = time.monotonic()
        self.client_closed = threading.Event()
        self.force_exit = threading.Event()
        self._stop_event = threading.Event()
        self._sse_clients = 0
        self._sse_ever_connected = False
        self.last_sse_disconnect = 0.0
        self._has_seen_client = False

    @property
    def active_sse_count(self) -> int:
        with self._lock:
            return int(self._sse_clients)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/s/{self.token}"

    @property
    def index_url(self) -> str:
        return f"{self.base_url}/"

    def _schedule_thumb_flush(self, sid: str) -> None:
        def _flush():
            with self._lock:
                self._thumb_flush_timers.pop(sid, None)
            api = self._api_provider()
            if api is None:
                return
            sess = api._get_session(sid)
            if sess is None or sess.locked or sess.is_mutating or sess.vault is None:
                return
            if hasattr(sess.vault, "flush_thumb_cache"):
                try:
                    sess.vault.flush_thumb_cache()
                except Exception:
                    pass

        with self._lock:
            old = self._thumb_flush_timers.pop(sid, None)
            if old is not None:
                old.cancel()
            t = threading.Timer(2.5, _flush)
            t.daemon = True
            self._thumb_flush_timers[sid] = t
            t.start()

    def invalidate_session(self, sid: str) -> None:
        with self._lock:
            t = self._thumb_flush_timers.pop(sid, None)
            if t is not None:
                t.cancel()
            for k in [k for k in self._ram_cache if k[0] == sid]:
                self._ram_cache.pop(k, None)
            for k in [k for k in self._thumb_cache if k[0] == sid]:
                self._thumb_cache.pop(k, None)
            for k in [k for k in self._pdf_cache if k[0] == sid]:
                self._pdf_cache.pop(k, None)

    def _get_pdf_bytes(self, sid: str, vault, ent: Entry) -> bytes:
        rev = getattr(vault, "_rev", 0)
        key = (sid, ent.id, rev)
        with self._lock:
            cached = self._pdf_cache.get(key)
            if cached is not None:
                self._pdf_cache.move_to_end(key)
                return cached
        raw = self._read_entry_bytes(vault, ent, max_bytes=128 * 1024 * 1024)
        with self._lock:
            if getattr(vault, "_rev", 0) == rev:
                self._pdf_cache[key] = raw
                while len(self._pdf_cache) > 2:
                    self._pdf_cache.popitem(last=False)
        return raw

    def start(self) -> str:
        self._stop_event.clear()
        self.force_exit.clear()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            timeout = 30
            server_version = ""
            sys_version = ""

            def version_string(self):
                return ""

            def log_message(self, *args):
                pass

            def _send_security_headers(self):
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", _CSP_HEADER)

            def send_error(self, code, message=None, explain=None):
                try:
                    shortmsg, _longmsg = self.responses[code]
                except KeyError:
                    shortmsg = "Error"
                if message is None:
                    message = shortmsg
                body = f"{code} {message}\n".encode("utf-8", "replace")
                self.send_response(code, message)
                self.send_header("Connection", "close")
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self._send_security_headers()
                self.end_headers()
                if self.command != "HEAD" and code >= 200 and code not in (204, 205, 304):
                    try:
                        self.wfile.write(body)
                    except OSError:
                        pass
                self.close_connection = True

            def _validate_host_origin(self) -> bool:
                allowed_hosts = {f"127.0.0.1:{outer.port}"}
                host = (self.headers.get("Host") or "").strip().lower()
                if host not in allowed_hosts:
                    self.send_error(403)
                    return False
                origin = (self.headers.get("Origin") or "").strip().lower()
                if origin:
                    allowed_origins = {f"http://127.0.0.1:{outer.port}"}
                    if origin not in allowed_origins:
                        self.send_error(403)
                        return False
                fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
                if fetch_site and fetch_site not in ("same-origin", "none"):
                    self.send_error(403)
                    return False
                return True

            def _extract_pdf_password(self, _qs: dict) -> str | None:
                hdr_pw = self.headers.get("X-Anemo-Pdf-Password")
                return hdr_pw or None

            def _send_bytes(self, code: int, body: bytes, ctype: str):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self._send_security_headers()
                self.end_headers()
                if self.command != "HEAD" and body:
                    self.wfile.write(body)

            def _send_json(self, code: int, obj: dict):
                self._send_bytes(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

            def _parse_route(self):
                parsed = urllib.parse.urlsplit(self.path)
                raw_path = parsed.path
                if not raw_path.startswith("/s/"):
                    return None, "", {}
                rest = raw_path[3:]
                tok, _, sub = rest.partition("/")
                if not hmac.compare_digest(tok, outer.token):
                    return None, "", {}
                qs = urllib.parse.parse_qs(parsed.query)
                return tok, sub, qs

            def _resolve_entry(self, sid: str, eid_str: str):
                api = outer._api_provider()
                if api is None:
                    return None, None
                try:
                    eid = int(eid_str)
                except ValueError:
                    return None, None
                sess = api._get_session(sid)
                if sess is None or sess.locked or sess.vault is None:
                    return None, None
                v = sess.vault
                with v._io_lock:
                    if sess.locked or (not getattr(v, "is_archive", False) and getattr(v, "aes", None) is None):
                        return None, None
                    ent = next((e for e in v.entries if e.id == eid and not e.is_dir), None)
                return sess, ent

            def _serve_asset(self, rel: str):
                name = rel or "index.html"
                if ".." in name or "/" in name or "\\" in name:
                    self.send_error(403)
                    return
                target = (_WEB_DIR / name).resolve()
                if not target.is_file() or target.parent != _WEB_DIR.resolve():
                    self.send_error(404)
                    return
                ctype = _ASSET_MIMES.get(target.suffix.lower(), "application/octet-stream")
                data = target.read_bytes()
                if name == "index.html" and outer.enable_http_api:
                    meta = b'<head>\n  <meta name="anemo-bridge" content="http">'
                    if b"<head>" in data:
                        data = data.replace(b"<head>", meta, 1)
                    with outer._lock:
                        outer.last_heartbeat = time.monotonic()
                    outer.client_closed.clear()
                self._send_bytes(200, data, ctype)

            def _serve_events(self):
                if not outer.enable_http_api:
                    self.send_error(404)
                    return
                if outer.active_sse_count >= 16:
                    self.send_error(503)
                    return
                if getattr(self, "_sem_held", False):
                    self._sem_held = False
                    outer._req_sem.release()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "keep-alive")
                self._send_security_headers()
                self.end_headers()
                with outer._lock:
                    outer._sse_clients += 1
                    outer._sse_ever_connected = True
                    outer._has_seen_client = True
                    outer.last_heartbeat = time.monotonic()
                outer.client_closed.clear()
                try:
                    self.wfile.write(b": connected\n\n")
                    self.wfile.flush()
                    last_ping = time.monotonic()
                    while not outer._stop_event.is_set():
                        try:
                            rlist, _, xlist = select.select([self.connection], [], [self.connection], 0.4)
                        except (OSError, ValueError):
                            break
                        if xlist:
                            break
                        if rlist:
                            try:
                                chunk = self.connection.recv(64)
                            except OSError:
                                break
                            if not chunk:
                                break
                        now_t = time.monotonic()
                        if now_t - last_ping >= 4.0:
                            try:
                                self.wfile.write(b": ping\n\n")
                                self.wfile.flush()
                            except OSError:
                                break
                            last_ping = now_t
                            with outer._lock:
                                outer.last_heartbeat = now_t
                except OSError:
                    pass
                finally:
                    with outer._lock:
                        outer._sse_clients = max(0, outer._sse_clients - 1)
                        outer.last_sse_disconnect = time.monotonic()
                        outer.last_heartbeat = time.monotonic()
                    self.close_connection = True

            def _serve_media(self, sid: str, eid_str: str, head: bool):
                sess, ent = self._resolve_entry(sid, eid_str)
                if sess is None or ent is None:
                    self.send_error(404)
                    return
                api = outer._api_provider()
                media_mode = api._app.settings.get("media_mode", "ram") if api else "ram"
                size = ent.size
                ext = Path(ent.name).suffix.lower()
                mime = _MEDIA_MIMES.get(ext) or mimetypes.guess_type(ent.name)[0] or "application/octet-stream"
                base_mime = mime.split(";", 1)[0].strip().lower()
                force_attachment = base_mime in _DANGEROUS_MEDIA_MIMES or ext in _DANGEROUS_MEDIA_EXTS
                if force_attachment:
                    mime = "application/octet-stream"
                start, end, code = 0, max(0, size - 1), 200
                parsed_rng = parse_byte_range(self.headers.get("Range") or "", size)
                if parsed_rng is not None:
                    start, end, valid_rng = parsed_rng
                    if not valid_rng:
                        self.send_response(416)
                        self.send_header("Content-Range", f"bytes */{size}")
                        self.send_header("Content-Length", "0")
                        self._send_security_headers()
                        self.end_headers()
                        return
                    code = 206
                length = max(end - start + 1, 0) if size > 0 else 0
                self.send_response(code)
                self.send_header("Content-Type", mime)
                if force_attachment:
                    self.send_header("Content-Disposition", "attachment")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(length))
                if code == 206:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Cache-Control", "no-store")
                self._send_security_headers()
                self.end_headers()
                if head or length == 0:
                    return
                stream = None
                try:
                    if media_mode == "disk" and sess.stash is not None and not getattr(sess.vault, "is_archive", False):
                        stream = sess.stash.open_encrypted_temp_stream(sess.vault, ent)
                        stream.seek(start)
                        left = length
                        while left > 0:
                            data = stream.read(min(left, 64 * 1024))
                            if not data:
                                break
                            self.wfile.write(data)
                            left -= len(data)
                    elif not getattr(sess.vault, "is_archive", False):
                        pos = start
                        left = length
                        while left > 0:
                            ci, coff = divmod(pos, CHUNK)
                            chunk_data = outer._get_ram_chunk(sid, sess.vault, ent, ci)
                            take = min(left, len(chunk_data) - coff)
                            if take <= 0:
                                break
                            self.wfile.write(chunk_data[coff:coff + take])
                            pos += take
                            left -= take
                    else:
                        stream = VaultStream(sess.vault, ent)
                        stream.seek(start)
                        left = length
                        while left > 0:
                            data = stream.read(min(left, 256 * 1024))
                            if not data:
                                break
                            self.wfile.write(data)
                            left -= len(data)
                except Exception:
                    self.close_connection = True
                finally:
                    if stream is not None:
                        stream.close()

            def _serve_thumb(self, sid: str, eid_str: str, qs: dict):
                sess, ent = self._resolve_entry(sid, eid_str)
                if sess is None or ent is None:
                    self.send_error(404)
                    return
                try:
                    px = max(48, min(320, int((qs.get("size") or ["160"])[0])))
                except ValueError:
                    px = 160
                rev = getattr(sess.vault, "_rev", 0)
                tkey = (sid, ent.id, rev, px)
                with outer._lock:
                    cached = outer._thumb_cache.get(tkey)
                    if cached is not None:
                        outer._thumb_cache.move_to_end(tkey)
                        self._send_bytes(200, cached, _thumb_mime(cached))
                        return
                v_cached = sess.vault.get_cached_thumb(ent.id, px) if hasattr(sess.vault, "get_cached_thumb") else None
                if v_cached:
                    with outer._lock:
                        outer._thumb_cache[tkey] = v_cached
                        while len(outer._thumb_cache) > 256:
                            outer._thumb_cache.popitem(last=False)
                    self._send_bytes(200, v_cached, _thumb_mime(v_cached))
                    return
                ext = ent.ext.lower()
                raw_png = None
                if ext in IMAGE_EXT and HAS_PIL and ent.size <= 40 * 1024 * 1024:
                    raw_png = outer._thumb_image(sess.vault, ent, px)
                elif ext in PDF_EXT and HAS_PDF and HAS_PIL and ent.size <= 64 * 1024 * 1024:
                    raw_png = outer._thumb_pdf(sess.vault, ent, px)
                if not raw_png:
                    self.send_error(404)
                    return
                stored = raw_png
                api = outer._api_provider()
                use_vcache = bool(api and api._app and api._app.settings.get("vault_thumb_cache", False))
                if use_vcache and hasattr(sess.vault, "put_cached_thumb") and not sess.is_mutating:
                    stored = _compress_thumb_for_vault(raw_png)
                    if sess.vault.put_cached_thumb(ent.id, px, stored):
                        outer._schedule_thumb_flush(sid)
                with outer._lock:
                    outer._thumb_cache[tkey] = stored
                    while len(outer._thumb_cache) > 256:
                        outer._thumb_cache.popitem(last=False)
                self._send_bytes(200, stored, _thumb_mime(stored))

            def _serve_pdfinfo(self, sid: str, eid_str: str, qs: dict):
                if not HAS_PDF:
                    self._send_json(200, {"ok": False, "error": "pypdfium2 missing"})
                    return
                sess, ent = self._resolve_entry(sid, eid_str)
                if sess is None or ent is None:
                    self.send_error(404)
                    return
                pw = self._extract_pdf_password(qs)
                try:
                    raw = outer._get_pdf_bytes(sid, sess.vault, ent)
                    doc = pdfium.PdfDocument(raw, password=pw) if pw else pdfium.PdfDocument(raw)
                    try:
                        n = len(doc)
                    finally:
                        doc.close()
                    self._send_json(200, {"ok": True, "pages": n})
                except Exception as exc:
                    msg = str(exc)
                    need_pw = "password" in msg.lower()
                    safe_msg = "Password required or incorrect" if need_pw else "Failed to open PDF document"
                    self._send_json(200, {"ok": False, "need_pw": need_pw, "error": safe_msg})

            def _serve_pdf_page(self, sid: str, eid_str: str, page_str: str, qs: dict):
                if not HAS_PDF or not HAS_PIL:
                    self.send_error(404)
                    return
                sess, ent = self._resolve_entry(sid, eid_str)
                if sess is None or ent is None:
                    self.send_error(404)
                    return
                try:
                    page_idx = max(0, int(page_str))
                    scale = max(0.5, min(3.5, float((qs.get("scale") or ["1.5"])[0])))
                except ValueError:
                    self.send_error(400)
                    return
                pw = self._extract_pdf_password(qs)
                try:
                    raw = outer._get_pdf_bytes(sid, sess.vault, ent)
                    doc = pdfium.PdfDocument(raw, password=pw) if pw else pdfium.PdfDocument(raw)
                    try:
                        if page_idx >= len(doc):
                            self.send_error(404)
                            return
                        page = doc[page_idx]
                        bmp = page.render(scale=scale)
                        pil_img = bmp.to_pil()
                        buf = io.BytesIO()
                        pil_img.save(buf, format="PNG")
                        self._send_bytes(200, buf.getvalue(), "image/png")
                    finally:
                        doc.close()
                except Exception:
                    self.send_error(500)

            def _handle_get(self):
                if not self._validate_host_origin():
                    return
                tok, sub, qs = self._parse_route()
                if tok is None:
                    self.send_error(403)
                    return
                if sub in ("", "index.html"):
                    self._serve_asset("index.html")
                    return
                if sub == "api/_events":
                    self._serve_events()
                    return
                if sub.startswith("assets/"):
                    self._serve_asset(sub[7:])
                    return
                parts = sub.split("/")
                if parts[0] == "media" and len(parts) >= 3:
                    self._serve_media(parts[1], parts[2], head=False)
                    return
                if parts[0] == "thumb" and len(parts) >= 3:
                    self._serve_thumb(parts[1], parts[2], qs)
                    return
                if parts[0] == "pdfinfo" and len(parts) >= 3:
                    self._serve_pdfinfo(parts[1], parts[2], qs)
                    return
                if parts[0] == "pdf" and len(parts) >= 4:
                    self._serve_pdf_page(parts[1], parts[2], parts[3], qs)
                    return
                self.send_error(404)

            def _handle_head(self):
                if not self._validate_host_origin():
                    return
                tok, sub, _qs = self._parse_route()
                if tok is None:
                    self.send_error(403)
                    return
                parts = sub.split("/")
                if parts[0] == "media" and len(parts) >= 3:
                    self._serve_media(parts[1], parts[2], head=True)
                    return
                self.send_error(404)

            def _handle_post(self):
                if not outer.enable_http_api:
                    self.send_error(404)
                    return
                if not self._validate_host_origin():
                    return
                origin = (self.headers.get("Origin") or "").strip().lower()
                if origin != f"http://127.0.0.1:{outer.port}":
                    self.send_error(403)
                    return
                fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
                if fetch_site and fetch_site != "same-origin":
                    self.send_error(403)
                    return
                tok, sub, _qs = self._parse_route()
                if tok is None:
                    self.send_error(403)
                    return
                if not sub.startswith("api/"):
                    self.send_error(404)
                    return
                method = sub[4:]
                if not method or "/" in method or "\\" in method:
                    self.send_error(404)
                    return
                try:
                    raw_len = int(self.headers.get("Content-Length") or "0")
                except ValueError:
                    self.send_error(400)
                    return
                if raw_len < 0 or raw_len > 4 * 1024 * 1024:
                    self.send_error(413)
                    return
                body_bytes = self.rfile.read(raw_len) if raw_len > 0 else b""
                if method == "_closing":
                    outer.client_closed.set()
                    self._send_json(200, {"ok": True})
                    return
                if (self.headers.get("X-Anemo-RPC") or "").strip() != "1":
                    self.send_error(403)
                    return
                if method == "_heartbeat":
                    with outer._lock:
                        outer.last_heartbeat = time.monotonic()
                        outer._has_seen_client = True
                    outer.client_closed.clear()
                    self._send_json(200, {"ok": True})
                    return
                if method.startswith("_"):
                    self.send_error(403)
                    return
                api = outer._api_provider()
                if api is None:
                    self.send_error(503)
                    return
                cls_attr = getattr(type(api), method, None)
                if cls_attr is None or not callable(cls_attr):
                    self.send_error(403)
                    return
                fn = getattr(api, method, None)
                if not callable(fn):
                    self.send_error(403)
                    return
                try:
                    payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
                except Exception:
                    self.send_error(400)
                    return
                if not isinstance(payload, dict):
                    self.send_error(400)
                    return
                args = payload.get("args", [])
                if not isinstance(args, list):
                    self.send_error(400)
                    return
                with outer._lock:
                    outer.last_heartbeat = time.monotonic()
                    outer._has_seen_client = True
                try:
                    res = fn(*args)
                    self._send_json(200, {"ok": True, "result": res})
                except Exception as exc:
                    self._send_json(200, {"ok": False, "error": str(exc) or type(exc).__name__})

            def do_GET(self):
                if not outer._req_sem.acquire(timeout=15.0):
                    self.send_error(503)
                    return
                self._sem_held = True
                try:
                    with outer._lock:
                        outer.request_count += 1
                    self._handle_get()
                finally:
                    if getattr(self, "_sem_held", False):
                        self._sem_held = False
                        outer._req_sem.release()

            def do_HEAD(self):
                if not outer._req_sem.acquire(timeout=15.0):
                    self.send_error(503)
                    return
                try:
                    with outer._lock:
                        outer.request_count += 1
                    self._handle_head()
                finally:
                    outer._req_sem.release()

            def do_POST(self):
                if not outer._req_sem.acquire(timeout=15.0):
                    self.send_error(503)
                    return
                try:
                    with outer._lock:
                        outer.request_count += 1
                    self._handle_post()
                finally:
                    outer._req_sem.release()

        last_err: OSError | None = None
        for _ in range(3):
            try:
                self.httpd = _ExclusiveThreadingHTTPServer(("127.0.0.1", 0), Handler)
                break
            except OSError as exc:
                last_err = exc
        else:
            raise RuntimeError(
                f"Failed to bind exclusive loopback HTTP server after 3 attempts: {last_err}"
            ) from last_err
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.2}, daemon=True).start()
        return self.index_url

    def _get_ram_chunk(self, sid: str, vault, ent: Entry, ci: int) -> bytes:
        rev = getattr(vault, "_rev", 0)
        key = (sid, ent.id, rev, ci)
        with self._lock:
            hit = self._ram_cache.get(key)
            if hit is not None and vault.aes is not None and any(x.id == ent.id for x in vault.entries):
                self._ram_cache.move_to_end(key)
                return hit
        with vault._io_lock:
            if vault.aes is None:
                raise VaultError("Vault is locked")
            cur_e = next((x for x in vault.entries if x.id == ent.id), None)
            if cur_e is None or not (0 <= ci < cur_e.nchunks):
                raise VaultError("Corrupt entry")
            v_off = vault.base_off if vault.carrier_mode == "polyglot" else 0
            with open(vault.backing_path, "rb") as f:
                f.seek(v_off + cur_e.chunk_offset(ci))
                data = vault._read_chunk(f, cur_e.id, ci, ci == cur_e.nchunks - 1, comp=cur_e.comp)
        with self._lock:
            if getattr(vault, "_rev", 0) == rev and vault.aes is not None:
                self._ram_cache[key] = data
                while len(self._ram_cache) > 16:
                    self._ram_cache.popitem(last=False)
        return data

    def _read_entry_bytes(self, vault, ent: Entry, max_bytes: int = 64 * 1024 * 1024) -> bytes:
        if ent.size > max_bytes:
            raise VaultError("File too large for in-memory preview")
        with VaultStream(vault, ent) as st:
            return st.readall()

    def _thumb_image(self, vault, ent: Entry, px: int) -> bytes | None:
        try:
            raw = self._read_entry_bytes(vault, ent, max_bytes=40 * 1024 * 1024)
            with Image.open(io.BytesIO(raw)) as im:
                im = ImageOps.exif_transpose(im)
                im.thumbnail((px, px), RES_BEST)
                if im.mode not in ("RGBA", "RGB"):
                    im = im.convert("RGBA")
                out = io.BytesIO()
                im.save(out, format="PNG")
                return out.getvalue()
        except Exception:
            return None

    def _thumb_pdf(self, vault, ent: Entry, px: int) -> bytes | None:
        try:
            raw = self._read_entry_bytes(vault, ent, max_bytes=64 * 1024 * 1024)
            doc = pdfium.PdfDocument(raw)
            try:
                if len(doc) == 0:
                    return None
                page = doc[0]
                bmp = page.render(scale=max(0.3, px / 220.0))
                pil_img = bmp.to_pil()
                pil_img.thumbnail((px, px), RES_BEST)
                out = io.BytesIO()
                pil_img.save(out, format="PNG")
                return out.getvalue()
            finally:
                doc.close()
        except Exception:
            return None

    def stop(self) -> None:
        self._stop_event.set()
        httpd = self.httpd
        self.httpd = None
        with self._lock:
            for t in self._thumb_flush_timers.values():
                t.cancel()
            self._thumb_flush_timers.clear()
            self._ram_cache.clear()
            self._thumb_cache.clear()
            self._pdf_cache.clear()
        if httpd is not None:
            def _stop():
                try:
                    httpd.shutdown()
                    httpd.server_close()
                except Exception:
                    pass
            threading.Thread(target=_stop, daemon=True).start()
