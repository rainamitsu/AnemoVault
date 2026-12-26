"""Comprehensive verification suite for AnemoVault (Crypto, Vault, CLI, WebView GUI)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from anemo_vault.config import HAS_PIL, Image
from anemo_vault.exceptions import VaultError
from anemo_vault.vault_io import (
    Vault,
    embed_vault_into_file,
    extract_vault_from_carrier,
    strip_vault_from_carrier,
)



class TestHeadlessCLI(unittest.TestCase):
    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory(prefix="av_cli_") as td:
            tdp = Path(td)
            vp = tdp / "cli.vault"
            src = tdp / "hello.txt"
            src.write_text("CLI round-trip payload", encoding="utf-8")
            ext_dir = tdp / "extracted"

            def run_c(*args: str) -> subprocess.CompletedProcess:
                return subprocess.run(
                    [sys.executable, str(ROOT / "run.py"), "cli", *args],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=True,
                )

            run_c("create", str(vp), "-p", "CliPass!1", "--hint", "cli test", "--log-n", "10")
            info = json.loads(run_c("info", str(vp)).stdout)
            self.assertEqual(info["hint"], "cli test")

            run_c("add", str(vp), str(src), "-p", "CliPass!1")
            listed = json.loads(run_c("list", str(vp), "-p", "CliPass!1").stdout)
            self.assertEqual(listed["entries"][0]["path"], "hello.txt")

            ver = json.loads(run_c("verify", str(vp), "-p", "CliPass!1").stdout)
            self.assertEqual(ver["verified_ok"], 1)
            self.assertEqual(ver["bad"], 0)

            run_c("extract", str(vp), str(ext_dir), "-p", "CliPass!1")
            self.assertEqual((ext_dir / "hello.txt").read_text(encoding="utf-8"), "CLI round-trip payload")

    def test_cli_recover_progress_quiet_wordlist_skip_and_interrupt(self):
        import contextlib, io, threading, time
        from anemo_vault.cli import run_cli
        from anemo_vault.recovery import RecoveryEngine

        with tempfile.TemporaryDirectory(prefix="av_cli_rec_") as td:
            tdp = Path(td)
            vp = tdp / "rec.vault"
            Vault.create(vp, "AlphaBeta99!", log_n=10, hint="alpha beta").wipe()

            # 1) Live progress goes to stderr, valid JSON goes to stdout
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = run_cli(["recover", str(vp), "--clue", "AlphaBeta99!", "--workers", "2"])
            self.assertEqual(rc, 0)
            payload = json.loads(out_buf.getvalue())
            self.assertEqual(payload["found"], "AlphaBeta99!")
            self.assertIn("[recover]", err_buf.getvalue())
            self.assertIn("Ctrl+C", err_buf.getvalue())

            # 2) --quiet suppresses stderr while preserving stdout JSON
            wl = tdp / "words.txt"
            wl.write_text("wrong1\nwrong2\nwrong3\nAlphaBeta99!\nwrong4\n", encoding="utf-8")
            q_out, q_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(q_out), contextlib.redirect_stderr(q_err):
                rc_q = run_cli(["recover", str(vp), "--wordlist", str(wl), "--skip", "2", "--workers", "2", "--quiet"])
            self.assertEqual(rc_q, 0)
            q_payload = json.loads(q_out.getvalue())
            self.assertEqual(q_payload["found"], "AlphaBeta99!")
            self.assertEqual(q_err.getvalue(), "")

            # 3) Cancellation stops run_recovery promptly without exhausting all candidates
            cancel_ev = threading.Event()
            seen_cb = []

            def slow_verifier(_pw: str) -> bool:
                time.sleep(0.03)
                cancel_ev.set()
                return False

            def cb(attempts, total, rate, elapsed, last_pw):
                seen_cb.append((attempts, total, last_pw))

            candidates = (f"cand_{i}" for i in range(500))
            found_pw, attempts = RecoveryEngine.run_recovery(
                slow_verifier, candidates, total_est=500, workers=2, cancel_event=cancel_ev, progress_cb=cb
            )
            self.assertIsNone(found_pw)
            self.assertLess(attempts, 50)
            self.assertGreaterEqual(len(seen_cb), 1)

    def test_recover_combined_mask_and_clue_and_wordlist(self):
        import contextlib, io
        from anemo_vault.cli import run_cli
        from anemo_vault.recovery import RecoveryEngine

        # 1) Token count & expansion checks (?w, ?W, escaped ??w)
        _p, tot_w = RecoveryEngine.parse_mask("?w?d?d", clues_text="luna")
        self.assertEqual(tot_w, 300)
        it_w, tot_w2 = RecoveryEngine.iter_mask_with_clues("?w?d?d", clues_text="luna")
        self.assertEqual(tot_w2, 300)
        self.assertIn("Luna42", list(it_w))

        it_W, tot_W = RecoveryEngine.iter_mask_with_clues("?W?d", clues_text="kasa")
        self.assertGreater(tot_W, 30)
        self.assertIn("K4s47", list(it_W))

        _pe, tot_esc = RecoveryEngine.parse_mask("??w?d", clues_text="luna")
        self.assertEqual(tot_esc, 10)
        self.assertIn("?w0", list(RecoveryEngine.iter_mask("??w?d")))

        with tempfile.TemporaryDirectory(prefix="av_hyb_") as td:
            tdp = Path(td)
            vp_suf = tdp / "suf.vault"
            Vault.create(vp_suf, "Luna42!", log_n=10).wipe()

            # 2) CLI ?w token with --clue
            out1 = io.StringIO()
            with contextlib.redirect_stdout(out1), contextlib.redirect_stderr(io.StringIO()):
                rc1 = run_cli(["recover", str(vp_suf), "--clue", "luna,kedi", "--mask", "?w?d?d!", "--workers", "2", "--quiet"])
            self.assertEqual(rc1, 0)
            self.assertEqual(json.loads(out1.getvalue())["found"], "Luna42!")

            # 3) CLI automatic hybrid mode (--clue + pure --mask without ?w): suffix & prefix
            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2), contextlib.redirect_stderr(io.StringIO()):
                rc2 = run_cli(["recover", str(vp_suf), "--clue", "luna,kedi", "--mask", "?d?d!", "--workers", "2", "--quiet"])
            self.assertEqual(rc2, 0)
            self.assertEqual(json.loads(out2.getvalue())["found"], "Luna42!")

            vp_pre = tdp / "pre.vault"
            Vault.create(vp_pre, "42!luna", log_n=10).wipe()
            out3 = io.StringIO()
            with contextlib.redirect_stdout(out3), contextlib.redirect_stderr(io.StringIO()):
                rc3 = run_cli(["recover", str(vp_pre), "--clue", "luna,kedi", "--mask", "?d?d!", "--workers", "2", "--quiet"])
            self.assertEqual(rc3, 0)
            self.assertEqual(json.loads(out3.getvalue())["found"], "42!luna")

            # 4) CLI --wordlist + --mask '?w?d?d'
            wl = tdp / "wl.txt"
            wl.write_text("alpha\nsecret\n", encoding="utf-8")
            vp_wl = tdp / "wl.vault"
            Vault.create(vp_wl, "Secret99", log_n=10).wipe()
            out4 = io.StringIO()
            with contextlib.redirect_stdout(out4), contextlib.redirect_stderr(io.StringIO()):
                rc4 = run_cli(["recover", str(vp_wl), "--wordlist", str(wl), "--mask", "?w?d?d", "--workers", "2", "--quiet"])
            self.assertEqual(rc4, 0)
            self.assertEqual(json.loads(out4.getvalue())["found"], "Secret99")

    def test_recover_background_job_status_stop_and_priority(self):
        import contextlib, io, time
        from anemo_vault.cli import run_cli
        from anemo_vault.recovery import restore_process_priority, set_process_priority

        prev_p = set_process_priority("below_normal")
        restore_process_priority(prev_p)

        with tempfile.TemporaryDirectory(prefix="av_bgrec_") as td:
            tdp = Path(td)
            vp1 = tdp / "bg_fast.vault"
            Vault.create(vp1, "BgPass99!", log_n=10).wipe()
            st1 = tdp / "fast.recover.json"

            out_start = io.StringIO()
            with contextlib.redirect_stdout(out_start), contextlib.redirect_stderr(io.StringIO()):
                rc_s = run_cli([
                    "recover", str(vp1), "--clue", "BgPass99!", "--mask", "?w",
                    "--bg", "--state-file", str(st1), "--workers", "2", "--priority", "below_normal", "--quiet",
                ])
            self.assertEqual(rc_s, 0)
            started_doc = json.loads(out_start.getvalue())
            self.assertEqual(started_doc["status"], "started")
            self.assertGreater(int(started_doc["pid"]), 0)

            try:
                status_doc = {}
                deadline = time.monotonic() + 25.0
                while time.monotonic() < deadline:
                    st_out = io.StringIO()
                    with contextlib.redirect_stdout(st_out), contextlib.redirect_stderr(io.StringIO()):
                        rc_st = run_cli(["recover", str(vp1), "--status", "--state-file", str(st1), "--quiet"])
                    self.assertEqual(rc_st, 0)
                    status_doc = json.loads(st_out.getvalue())
                    if status_doc.get("status") in ("found", "not_found", "error", "exited"):
                        break
                    time.sleep(0.1)
                self.assertEqual(status_doc.get("status"), "found", f"Unexpected status: {status_doc}")
                self.assertEqual(status_doc.get("found"), "BgPass99!")
            finally:
                if st1.is_file():
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        run_cli(["recover", str(vp1), "--stop", "--state-file", str(st1), "--quiet"])

            # Long job interrupted cleanly via --stop
            vp2 = tdp / "bg_long.vault"
            Vault.create(vp2, "999999", log_n=10).wipe()
            st2 = tdp / "long.recover.json"
            out_long = io.StringIO()
            with contextlib.redirect_stdout(out_long), contextlib.redirect_stderr(io.StringIO()):
                rc_l = run_cli([
                    "recover", str(vp2), "--mask", "?d?d?d?d?d?d",
                    "--bg", "--state-file", str(st2), "--workers", "1", "--priority", "idle", "--quiet",
                ])
            self.assertEqual(rc_l, 0)
            try:
                time.sleep(0.25)
                stop_out = io.StringIO()
                with contextlib.redirect_stdout(stop_out), contextlib.redirect_stderr(io.StringIO()):
                    rc_stop = run_cli(["recover", str(vp2), "--stop", "--state-file", str(st2), "--quiet"])
                self.assertEqual(rc_stop, 0)
                stop_doc = json.loads(stop_out.getvalue())
                self.assertIn(stop_doc.get("status"), ("stopped", "exited", "found"))
                self.assertGreaterEqual(int(stop_doc.get("resume_skip", 0)), 0)
                self.assertFalse(stop_doc.get("alive", False))
            finally:
                if st2.is_file():
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        run_cli(["recover", str(vp2), "--stop", "--state-file", str(st2), "--quiet"])


class TestRegressionFixes(unittest.TestCase):
    def test_vault_log_n_bounds_and_safe_extract_and_zip_compression(self):
        import zipfile
        from anemo_vault.vault_io import ArchiveVault, Progress

        with tempfile.TemporaryDirectory(prefix="av_reg_") as td:
            tdp = Path(td)
            with self.assertRaises(VaultError):
                Vault.create(tdp / "bad_low.vault", "Pass1!", log_n=5)
            with self.assertRaises(VaultError):
                Vault.create(tdp / "bad_high.vault", "Pass1!", log_n=25)

            vp = tdp / "ok.vault"
            src = tdp / "sample.txt"
            src.write_text("hello", encoding="utf-8")
            v = Vault.create(vp, "Pass1!", log_n=10)
            v._commit(v.plan_add([src], ""))
            ext_dir = tdp / "out"
            ext_dir.mkdir()
            ok, bad = v.extract([(v.entries[0], "..")], ext_dir, Progress(), threading.Event())
            self.assertEqual((ok, bad), (1, []))
            self.assertTrue((ext_dir / "sample.txt").is_file())
            v.wipe()

            zp = tdp / "comp.zip"
            with zipfile.ZipFile(zp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("keep.txt", b"A" * 5000)
            av = ArchiveVault.open(zp)
            extra = tdp / "extra.txt"
            extra.write_bytes(b"B" * 5000)
            av._commit(av.entries + av.plan_add([extra], ""))
            av.wipe()
            with zipfile.ZipFile(zp, "r") as zf:
                for zi in zf.infolist():
                    self.assertEqual(zi.compress_type, zipfile.ZIP_DEFLATED)

    def test_red_team_security_and_edge_case_fixes(self):
        import socket
        import zipfile
        from anemo_vault import i18n
        from anemo_vault.config import Settings
        from anemo_vault.crypto import gen_password
        from anemo_vault.p2p import P2PRelayServer, decode_p2p_ticket
        from anemo_vault.recovery import RecoveryEngine
        from anemo_vault.vault_io import _remap_moved_entries, Entry

        # 1) gen_password < 4 must not infinite-loop
        with self.assertRaises(ValueError):
            gen_password(3)

        # 2) Settings deduplicates managed_vaults and isolates custom path
        with tempfile.TemporaryDirectory(prefix="av_rt_") as td:
            tdp = Path(td)
            sp = tdp / "s.json"
            sp.write_text(json.dumps({"managed_vaults": [str(tdp / "a.vault"), str(tdp / "a.vault")]}), encoding="utf-8")
            s = Settings(path=sp)
            self.assertEqual(len(s.get("managed_vaults")), 1)
            self.assertNotIn("license_key", s.data)

            # 6) _remap_moved_entries parent+child move keeps child inside parent
            ents = [
                Entry(1, "dir", True),
                Entry(2, "dir/file.txt", False, 5),
                Entry(3, "target", True),
            ]
            remapped = _remap_moved_entries(ents, ["dir", "dir/file.txt"], "target")
            paths_after = {e.path for e in remapped}
            self.assertIn("target/dir", paths_after)
            self.assertIn("target/dir/file.txt", paths_after)
            self.assertNotIn("target/file.txt", paths_after)

            # 7) salvage_file never writes outside dest on '..' entry name
            evil_zip = tdp / "evil.zip"
            with zipfile.ZipFile(evil_zip, "w") as zf:
                zf.writestr("..", b"escape-attempt")
            salv_out = tdp / "salv"
            cnt, saved = RecoveryEngine.salvage_file(evil_zip, salv_out)
            self.assertEqual(cnt, 1)
            self.assertEqual(Path(saved[0]).resolve().parent, salv_out.resolve())

            # 8) P2P decode_p2p_ticket & relay early disconnect
            with self.assertRaises(VaultError):
                decode_p2p_ticket("AVP2P1:!!!not-base64!!!")
            relay = P2PRelayServer(host="127.0.0.1", port=0)
            rport = relay.start()
            try:
                with socket.create_connection(("127.0.0.1", rport), timeout=2) as cs:
                    cs.sendall(b"SHORT")
                time.sleep(0.05)
            finally:
                relay.stop()

            # 9) CLI add supports ArchiveVault (.zip)
            f = tdp / "f.txt"
            f.write_text("payload-123", encoding="utf-8")
            zp = tdp / "cli_arc.zip"
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("orig.txt", b"1")
            subprocess.run(
                [sys.executable, str(ROOT / "run.py"), "cli", "add", str(zp), str(f)],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                check=True,
            )
            with zipfile.ZipFile(zp, "r") as zf:
                self.assertIn("f.txt", zf.namelist())

    def test_steganography_extract_and_strip_cli_and_api(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            secret_file = tdp / "payload.txt"
            secret_file.write_bytes(b"hidden stego secret 123")
            vp = tdp / "src.vault"
            v = Vault.create(vp, "Stego-PW-1!", log_n=10, hint="stego-hint")
            v._commit(v.plan_add([secret_file], ""))
            v.wipe()
            orig_vault_bytes = vp.read_bytes()

            # 1) EOF Polyglot CLI embed + extract + strip clean carrier
            carrier_bin = tdp / "cover.bin"
            orig_carrier_bytes = b"CARRIER_HEADER_" + (b"X" * 512)
            carrier_bin.write_bytes(orig_carrier_bytes)
            poly_out = tdp / "cover_embedded.bin"

            subprocess.run(
                [sys.executable, str(ROOT / "run.py"), "cli", "stego-embed", str(vp), str(carrier_bin), str(poly_out), "--method", "polyglot"],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                check=True,
            )
            info_poly = Vault.peek_info(poly_out)
            self.assertEqual(info_poly["carrier_mode"], "polyglot")
            self.assertEqual(info_poly["hint"], "stego-hint")

            extracted_poly = tdp / "out_poly.vault"
            clean_poly = tdp / "clean_cover.bin"
            pr = subprocess.run(
                [sys.executable, str(ROOT / "run.py"), "cli", "stego-extract", str(poly_out), str(extracted_poly), "--strip-carrier", str(clean_poly)],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                check=True,
            )
            meta = json.loads(pr.stdout)
            self.assertEqual(meta["mode"], "polyglot")
            self.assertEqual(extracted_poly.read_bytes(), orig_vault_bytes)
            self.assertEqual(clean_poly.read_bytes(), orig_carrier_bytes)

            vo = Vault.open(extracted_poly, "Stego-PW-1!")
            try:
                self.assertEqual(b"".join(vo.iter_chunks(vo.entries[0])), b"hidden stego secret 123")
            finally:
                vo.wipe()

            with self.assertRaises(VaultError):
                extract_vault_from_carrier(clean_poly, tdp / "none.vault")

            # 2) PNG LSB embed + extract (when Pillow is available) + strip rejection
            if HAS_PIL and Image is not None:
                png_carrier = tdp / "cover.png"
                Image.new("RGB", (320, 320), (40, 80, 120)).save(png_carrier)
                png_embedded = tdp / "cover_lsb.png"
                embed_vault_into_file(vp, png_carrier, png_embedded, method="png_lsb")
                self.assertEqual(Vault.peek_info(png_embedded)["carrier_mode"], "png_lsb")

                extracted_lsb = tdp / "out_lsb.vault"
                mode_lsb = extract_vault_from_carrier(png_embedded, extracted_lsb)
                self.assertEqual(mode_lsb, "png_lsb")
                self.assertEqual(extracted_lsb.read_bytes(), orig_vault_bytes)

                with self.assertRaises(VaultError):
                    strip_vault_from_carrier(png_embedded, tdp / "clean.png")

    def test_web_gui_no_tkinter_and_no_pro(self):
        pkg_dir = ROOT / "anemo_vault"
        self.assertFalse((pkg_dir / "pro").exists())
        self.assertFalse((pkg_dir / "daemon.py").exists())
        for py in pkg_dir.rglob("*.py"):
            src = py.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(?m)^\s*(?:import|from)\s+.*(?:tkinter|customtkinter)", src), f"Tkinter import found in {py}")
            self.assertNotRegex(src, r"from\s+\.+pro\b|import\s+.*pro\.")

        web_dir = pkg_dir / "gui" / "web"
        for fn in ("index.html", "style.css", "app.js"):
            p = web_dir / fn
            self.assertTrue(p.is_file(), f"Missing {p}")
            txt = p.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\b(alert|confirm|prompt)\s*\(", txt), f"Browser popup found in {fn}")

        from anemo_vault.gui.app import App
        app = App()
        url = app.server.start()
        try:
            boot = app.api.get_bootstrap()
            self.assertEqual(set(boot["themes"].keys()), {"dark", "light", "hacker", "sakura", "lunar", "bozkir"})
            self.assertNotIn("license_key", boot["settings"])

            # Token-gated asset serving + 403 rejection without token
            with urllib.request.urlopen(url) as r:
                self.assertEqual(r.status, 200)
                self.assertIn(b"AnemoVault", r.read())
            with urllib.request.urlopen(f"{app.server.base_url}/assets/app.js") as r:
                self.assertEqual(r.status, 200)
            with self.assertRaises(urllib.error.HTTPError) as ctx_403:
                urllib.request.urlopen(f"http://127.0.0.1:{app.server.port}/s/bad-token/")
            self.assertEqual(ctx_403.exception.code, 403)
        finally:
            app._on_closing()


class VaultRepairTests(unittest.TestCase):
    def test_avlt4_header_repair_and_avlt3_rejected(self):
        from anemo_vault.cli import run_cli
        from anemo_vault.exceptions import VaultError, WrongPassword
        from anemo_vault.recovery import RecoveryEngine
        from anemo_vault.vault_io import Vault, repair_vault

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            pw = "RepairPw!9"

            # 1) Legacy AVLT3 header must be cleanly rejected
            fake_v3 = td_p / "legacy3.avlt"
            fake_v3.write_bytes(b"AVLT3\x00\x00\x00" + b"\x00" * 128 + b"AVLTEND3")
            self.assertIsNone(Vault.peek_info(fake_v3)["kind"])
            with self.assertRaises(VaultError):
                Vault.open(fake_v3, pw)

            # 2) Noise-wrapped / damaged AVLT4 repair via repair_vault, CLI repair & salvage_file
            src4 = td_p / "src4.avlt"
            v4 = Vault.create(src4, pw, log_n=10, hint="repair-hint")
            v4.add_bytes("secret.txt", b"repair-me-payload")
            v4.wipe()
            raw4 = src4.read_bytes()
            damaged = td_p / "damaged_avlt4.avlt"
            damaged.write_bytes(b"JUNK_PREFIX_0000" + raw4 + b"TRAILING_GARBAGE_999")
            with self.assertRaises(WrongPassword):
                repair_vault(damaged, "badpw", out_path=td_p / "never.avlt")
            salv_cnt, _ = RecoveryEngine.salvage_file(damaged, td_p / "salvage_out")
            self.assertGreaterEqual(salv_cnt, 1)
            rep_cli = td_p / "repaired_cli.avlt"
            self.assertEqual(run_cli(["repair", str(damaged), "-p", pw, "-o", str(rep_cli)]), 0)
            self.assertEqual(Vault.peek_info(rep_cli)["kind"], "avlt4")
            rep_out = td_p / "repaired4.avlt"
            rep_res = repair_vault(damaged, pw, out_path=rep_out)
            self.assertTrue(rep_res["repaired"])
            self.assertEqual(rep_res["to_kind"], "avlt4")
            v_rep = Vault.open(rep_out, pw)
            try:
                self.assertEqual(b"".join(v_rep.iter_chunks(v_rep.entries[0])), b"repair-me-payload")
            finally:
                v_rep.wipe()

    def test_track_recent_privacy_and_webview_filters_and_i18n(self):
        import json as _json
        import re as _re
        from webview.util import parse_file_type
        from anemo_vault import i18n
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import _sanitize_file_types

        # 1) Recent vaults privacy toggle & JSON persistence
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "settings.json"
            s = Settings(sp)
            s.add_recent(str(Path(td) / "alpha.vault"))
            self.assertEqual(len(s.get("recent")), 1)

            # Disabling track_recent clears saved recent entries
            s.set("track_recent", False)
            s.clear_recent()
            s.add_recent(str(Path(td) / "beta.vault"))
            self.assertEqual(s.get("recent"), [])
            persisted = _json.loads(sp.read_text(encoding="utf-8"))
            self.assertFalse(persisted["track_recent"])
            self.assertEqual(persisted["recent"], [])

            # Reloading Settings with track_recent=False keeps recent empty even if tampered
            persisted["recent"] = [str(Path(td) / "sneaky.vault")]
            sp.write_text(_json.dumps(persisted), encoding="utf-8")
            s2 = Settings(sp)
            self.assertEqual(s2.get("recent"), [])

        # 2) File dialog filter sanitization must satisfy pywebview.util.parse_file_type
        sanitized = _sanitize_file_types(["Vault & Archives (*.vault;*.zip;*.7z;*.rar;*.png;*.jpg)", "All files (*.*)"])
        self.assertGreaterEqual(len(sanitized), 1)
        for ft in sanitized:
            parse_file_type(ft)

        # 3) Every T("...") key and api().fn() in app.js must exist in Python backend
        root = Path(__file__).resolve().parent.parent
        js = (root / "anemo_vault" / "gui" / "web" / "app.js").read_text(encoding="utf-8")
        py_api = (root / "anemo_vault" / "gui" / "api.py").read_text(encoding="utf-8")
        t_keys = sorted(set(_re.findall(r'\bT\("([a-zA-Z0-9_]+)"', js)))
        missing_t = [k for k in t_keys if k not in i18n.S]
        self.assertEqual(missing_t, [], f"Missing i18n keys: {missing_t}")

        js_calls = sorted(set(_re.findall(r"api\(\)\.([a-zA-Z0-9_]+)\s*\(", js)))
        py_defs = set(_re.findall(r"^\s+def ([a-zA-Z0-9_]+)\(", py_api, _re.M))
        missing_api = [c for c in js_calls if c not in py_defs]
        self.assertEqual(missing_api, [], f"Missing VaultApi methods: {missing_api}")

    def test_vault_api_create_open_and_list(self):
        import types
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)
            vp = tdp / "api_test.avlt"

            # 1) Create vault via async task & poll
            created = api.create_vault(str(vp), "StrongPass!123", hint="test")
            self.assertTrue(created.get("ok"), created)
            tid = created["task_id"]
            st = None
            for _ in range(100):
                st = api.poll_task(tid)
                if st["status"] != "running":
                    break
                time.sleep(0.05)
            self.assertIsNotNone(st)
            self.assertEqual(st["status"], "done", st)
            sess = st["result"]["session"]
            self.assertEqual(sess["format_label"], "AVLT4")
            sid = sess["sid"]

            # 2) List entries and create folder
            listed = api.list_entries(sid)
            self.assertTrue(listed.get("ok"), listed)

            mk = api.create_folder(sid, "", "docs")
            self.assertTrue(mk.get("ok"), mk)
            mk_st = None
            for _ in range(100):
                mk_st = api.poll_task(mk["task_id"])
                if mk_st["status"] != "running":
                    break
                time.sleep(0.05)
            self.assertEqual(mk_st["status"], "done", mk_st)

            listed2 = api.list_entries(sid)
            self.assertTrue(any(it["name"] == "docs" and it["is_dir"] for it in listed2["items"]))

            # 3) Close and reopen
            self.assertTrue(api.close_session(sid).get("ok"))
            opened = api.open_vault(str(vp), "StrongPass!123")
            self.assertTrue(opened.get("ok"), opened)
            self.assertEqual(opened["session"]["format_label"], "AVLT4")

            # 4) Reopen while already open
            opened_again = api.open_vault(str(vp), "StrongPass!123")
            self.assertTrue(opened_again.get("ok"), opened_again)
            self.assertTrue(opened_again.get("already_open"))

            # 5) Bootstrap and clean shutdown
            boot = api.get_bootstrap()
            self.assertEqual(len(boot["open_sessions"]), 1)
            self.assertTrue(api.close_all_sessions().get("ok"))

    def test_media_preload_settings_and_custom_player_markup(self):
        import types
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            sp = tdp / "settings.json"
            s = Settings(sp)
            self.assertTrue(s.get("media_preload_enabled"))
            self.assertEqual(s.get("media_preload_count"), 3)
            self.assertTrue(s.get("bg_media_playback"))

            stub_app = types.SimpleNamespace(
                settings=s,
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)

            self.assertEqual(api.set_setting("media_preload_enabled", False)["value"], False)
            self.assertEqual(api.set_setting("bg_media_playback", False)["value"], False)
            self.assertEqual(api.set_setting("media_preload_count", 99)["value"], 12)
            self.assertEqual(api.set_setting("media_preload_count", 0)["value"], 1)
            self.assertEqual(api.set_setting("volume", 150)["value"], 100)
            self.assertEqual(api.set_setting("repeat", 5)["value"], 2)
            self.assertEqual(api.set_setting("viewer_open_mode", "inline")["value"], "inline")
            self.assertEqual(api.set_setting("viewer_open_mode", "window")["value"], "window")
            self.assertFalse(api.set_setting("viewer_open_mode", "bogus")["ok"])

            s2 = Settings(sp)
            self.assertFalse(s2.get("media_preload_enabled"))
            self.assertFalse(s2.get("bg_media_playback"))
            self.assertEqual(s2.get("media_preload_count"), 1)
            self.assertEqual(s2.get("volume"), 100)
            self.assertEqual(s2.get("repeat"), 2)
            self.assertEqual(s2.get("viewer_open_mode"), "window")

            # Verify tracked media windows are automatically closed when closing/locking sessions
            destroyed = []
            dummy_win = types.SimpleNamespace(
                on_top=True,
                destroy=lambda: destroyed.append(True),
                toggle_fullscreen=lambda: None,
            )
            api._media_windows["w1"] = {"sid": "sid_locked", "win": dummy_win, "payload": {"wid": "w1", "sid": "sid_locked", "items": [], "idx": 0}}
            api._fs_windows["w1"] = {"fallback": True}
            api.close_session("sid_locked")
            self.assertEqual(len(destroyed), 1)
            self.assertEqual(api._media_windows, {})
            self.assertNotIn("w1", api._fs_windows)

        js = (ROOT / "anemo_vault" / "gui" / "web" / "app.js").read_text(encoding="utf-8")
        html = (ROOT / "anemo_vault" / "gui" / "web" / "index.html").read_text(encoding="utf-8")
        css = (ROOT / "anemo_vault" / "gui" / "web" / "style.css").read_text(encoding="utf-8")
        self.assertNotIn("<audio controls", js)
        self.assertNotIn("<video controls", js)
        self.assertIsNone(re.search(r"\b(alert|confirm|prompt)\s*\(", js))
        self.assertIn('id="bg-media-host"', html)
        self.assertIn(".tab-pill-playing", css)
        for tok in ("bg_media_playback", "bgViewers", "updateTabPlayingIndicators", "hasAnyPlayingMedia", "st-bg-media"):
            self.assertIn(tok, js)

    def test_win32_fullscreen_struct_reuse(self):
        if not sys.platform.startswith("win"):
            self.skipTest("Windows-only Win32 fullscreen structs")
        import ctypes
        from anemo_vault.gui.api import _win32_exit_fullscreen, _win32_setup_u32

        u32_a, wt_a, wp_cls_a, mi_cls_a = _win32_setup_u32()
        u32_b, wt_b, wp_cls_b, mi_cls_b = _win32_setup_u32()
        self.assertIs(wp_cls_a, wp_cls_b)
        self.assertIs(mi_cls_a, mi_cls_b)

        wp = wp_cls_a()
        wp.length = ctypes.sizeof(wp_cls_a)
        rect = wt_a.RECT(0, 0, 800, 600)
        # Ensure SetWindowPlacement / SetWindowPos argtypes accept the saved structs without ArgumentError
        _win32_exit_fullscreen({"hwnd": 0, "style": 0, "ex_style": 0, "placement": wp, "rect": rect})
        self.assertEqual(len(u32_b.SetWindowPlacement.argtypes), 2)
        self.assertIs(u32_b.SetWindowPlacement.argtypes[1], ctypes.POINTER(wp_cls_b))


class ComprehensiveRegressionAndFeatureTests(unittest.TestCase):
    def _poll_task(self, api, tid: str, timeout: float = 15.0):
        deadline = time.monotonic() + timeout
        st = None
        while time.monotonic() < deadline:
            st = api.poll_task(tid)
            if st.get("status") != "running":
                return st
            time.sleep(0.05)
        self.fail(f"Async task timed out: {st}")

    def _poll_recovery(self, api, timeout: float = 15.0):
        deadline = time.monotonic() + timeout
        st = None
        while time.monotonic() < deadline:
            st = api.recovery_poll()
            if not st.get("running"):
                return st
            time.sleep(0.04)
        self.fail(f"Recovery task timed out: {st}")

    def test_vault_api_rename_delete_external_stash(self):
        import os
        import types
        from unittest import mock
        from anemo_vault.config import CHUNK, Settings
        from anemo_vault.gui.api import VaultApi

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)
            vp = tdp / "ops.vault"
            big = tdp / "big.bin"
            big_sz = CHUNK + 1024
            big.write_bytes(os.urandom(big_sz))

            v = Vault.create(vp, "OpsPw!123", log_n=10)
            v._commit(v.plan_add([big], ""))
            orig_nchunks = v.entries[0].nchunks
            self.assertGreaterEqual(orig_nchunks, 2)
            v.wipe()

            opened = api.open_vault(str(vp), "OpsPw!123")
            sid = opened["session"]["sid"]

            # Reject path-traversal / multi-segment rename
            self.assertFalse(api.rename_entry(sid, "big.bin", "../evil.bin")["ok"])
            self.assertFalse(api.rename_entry(sid, "big.bin", "sub/evil.bin")["ok"])

            # Valid rename preserves nchunks across task completion
            ren = api.rename_entry(sid, "big.bin", "renamed.bin")
            self.assertTrue(ren.get("ok"), ren)
            st_r = self._poll_task(api, ren["task_id"])
            self.assertEqual(st_r["status"], "done", st_r)
            sess = api._get_session(sid)
            ent_r = next(e for e in sess.vault.entries if e.path == "renamed.bin")
            self.assertEqual(ent_r.nchunks, orig_nchunks)
            self.assertEqual(len(b"".join(sess.vault.iter_chunks(ent_r))), big_sz)

            # open_external_entry extracts through sess.stash and close_session wipes it
            with mock.patch("anemo_vault.gui.api.open_with_system", return_value=None) as m_open:
                ext_res = api.open_external_entry(sid, ent_r.id)
            self.assertTrue(ext_res.get("ok"), ext_res)
            self.assertTrue(m_open.called)
            stash_path = Path(m_open.call_args[0][0])
            self.assertEqual(stash_path.parent.resolve(), sess.stash.dir.resolve())
            self.assertEqual(len(stash_path.read_bytes()), big_sz)

            # delete_entries returns exact deleted count
            del_res = api.delete_entries(sid, ["renamed.bin"])
            st_d = self._poll_task(api, del_res["task_id"])
            self.assertEqual(st_d["status"], "done", st_d)
            self.assertEqual(st_d["result"]["deleted"], 1)

            api.close_session(sid)
            self.assertFalse(stash_path.exists())

    def test_vault_api_recovery_all_modes_and_repair(self):
        import types
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)

            def _make_vault(name: str, pw: str) -> Path:
                p = tdp / name
                v = Vault.create(p, pw, log_n=10)
                v.add_bytes("note.txt", b"recover-ok")
                v.wipe()
                return p

            vp_smart = _make_vault("smart.vault", "luna2025")
            vp_dict = _make_vault("dict.vault", "secretword")
            vp_mask = _make_vault("mask.vault", "ab12")
            vp_brute = _make_vault("brute.vault", "42")

            # Analyze & Estimate
            an = api.recovery_analyze(str(vp_smart))
            self.assertTrue(an.get("ok") and an.get("encrypted"), an)
            est = api.recovery_estimate({"mode": "brute", "charset": "0123456789", "min_len": 2, "max_len": 2})
            self.assertEqual(est.get("total"), 100)

            # Smart mode (5-arg _prog_cb must succeed)
            self.assertTrue(api.recovery_start({"path": str(vp_smart), "mode": "smart", "clues": "luna", "use_leet": True, "use_common": False})["ok"])
            st = self._poll_recovery(api)
            self.assertFalse(st.get("error"), st)
            self.assertEqual(st.get("found"), "luna2025")

            # Dictionary mode
            wl = tdp / "words.txt"
            wl.write_text("alpha\nsecretword\nomega\n", encoding="utf-8")
            self.assertTrue(api.recovery_start({"path": str(vp_dict), "mode": "dict", "wordlist": str(wl), "mutate_dict": False})["ok"])
            st = self._poll_recovery(api)
            self.assertFalse(st.get("error"), st)
            self.assertEqual(st.get("found"), "secretword")

            # Mask mode (?l?l?d?d tuple unpacking)
            self.assertTrue(api.recovery_start({"path": str(vp_mask), "mode": "mask", "mask": "a?l1?d", "clues": ""})["ok"])
            st = self._poll_recovery(api)
            self.assertFalse(st.get("error"), st)
            self.assertEqual(st.get("found"), "ab12")

            # Brute-force mode
            self.assertTrue(api.recovery_start({"path": str(vp_brute), "mode": "brute", "charset": "0123456789", "min_len": 2, "max_len": 2})["ok"])
            st = self._poll_recovery(api)
            self.assertFalse(st.get("error"), st)
            self.assertEqual(st.get("found"), "42")

            # Repair via VaultApi
            dmg = tdp / "dmg.vault"
            dmg.write_bytes(b"NOISE123" + vp_brute.read_bytes() + b"NOISE456")
            rep_out = tdp / "repaired_gui.vault"
            rep_res = api.recovery_repair(str(dmg), "42", str(rep_out))
            self.assertTrue(rep_res.get("ok"), rep_res)
            st_rep = self._poll_task(api, rep_res["task_id"])
            self.assertEqual(st_rep["status"], "done", st_rep)
            self.assertTrue(rep_out.is_file())

    def test_vault_api_p2p_stun_loopback_relay_and_lan(self):
        import types
        from unittest import mock
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi
        from anemo_vault.p2p import P2PRelayServer, decode_p2p_ticket, encode_p2p_ticket

        def _wait_ticket(api_obj, timeout: float = 10.0) -> str:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                st = api_obj.p2p_poll_send()
                if st.get("error"):
                    self.fail(f"p2p_start_send error: {st['error']}")
                if st.get("ticket"):
                    return st["ticket"]
                time.sleep(0.05)
            self.fail("Timed out waiting for P2P ticket")

        def _wait_recv(api_obj, timeout: float = 15.0) -> dict:
            deadline = time.monotonic() + timeout
            st = None
            while time.monotonic() < deadline:
                st = api_obj.p2p_poll_recv()
                if st.get("status") != "running":
                    return st
                time.sleep(0.05)
            self.fail(f"Timed out waiting for P2P recv: {st}")

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)

            # 1) p2p_stun_check must handle dict return without KeyError: 0
            fake_stun = {"ip": "203.0.113.10", "port": 54321, "server": "stun.l.google.com:19302"}
            with mock.patch("anemo_vault.gui.api.stun_public_endpoint", return_value=fake_stun):
                stun_res = api.p2p_stun_check()
            self.assertTrue(stun_res.get("ok"), stun_res)
            self.assertEqual(stun_res["ip"], "203.0.113.10")
            self.assertEqual(stun_res["port"], 54321)

            # 2) Direct loopback send/recv via VaultApi
            src = tdp / "send_me.bin"
            src.write_bytes(b"P2P-GUI-PAYLOAD" * 512)
            out_direct = tdp / "recv_direct"
            out_direct.mkdir()
            snd = api.p2p_start_send([str(src)], "135790", relay_addr="", use_upnp=False)
            self.assertTrue(snd.get("ok"), snd)
            try:
                ticket = _wait_ticket(api)
                rcv = api.p2p_start_recv(ticket, "135790", str(out_direct))
                self.assertTrue(rcv.get("ok"), rcv)
                st_r = _wait_recv(api)
                self.assertEqual(st_r["status"], "done", st_r)
                self.assertEqual((out_direct / "send_me.bin").read_bytes(), src.read_bytes())
            finally:
                api.p2p_stop_send()

            # 3) Local P2PRelayServer transfer via VaultApi
            rly = P2PRelayServer(host="127.0.0.1", port=0)
            rport = rly.start()
            try:
                out_rly = tdp / "recv_relay"
                out_rly.mkdir()
                snd_r = api.p2p_start_send([str(src)], "246813", relay_addr=f"127.0.0.1:{rport}", use_upnp=False)
                self.assertTrue(snd_r.get("ok"), snd_r)
                try:
                    t_full = _wait_ticket(api)
                    info = decode_p2p_ticket(t_full)
                    time.sleep(0.15)
                    rly_only = encode_p2p_ticket({"v": 1, "id": info["id"], "ep": [], "relay": f"127.0.0.1:{rport}", "relays": [f"127.0.0.1:{rport}"]})
                    rcv_r = api.p2p_start_recv(rly_only, "246813", str(out_rly))
                    self.assertTrue(rcv_r.get("ok"), rcv_r)
                    st_rr = _wait_recv(api)
                    self.assertEqual(st_rr["status"], "done", st_rr)
                    self.assertEqual((out_rly / "send_me.bin").read_bytes(), src.read_bytes())
                finally:
                    api.p2p_stop_send()
            finally:
                rly.stop()

            # 4) LAN discovery start/peers/stop smoke check
            lan_on = api.p2p_lan_start()
            self.assertTrue(lan_on.get("ok"))
            peers_res = api.p2p_lan_peers()
            self.assertTrue(peers_res.get("ok") and isinstance(peers_res.get("peers"), list))
            self.assertTrue(api.p2p_lan_stop().get("ok"))

    def test_encrypted_vault_thumb_cache(self):
        import io
        import types
        from anemo_vault.config import HAS_PIL, Settings
        from anemo_vault.gui.api import VaultApi
        from anemo_vault.gui.server import LocalWebServer

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            sp = tdp / "settings.json"
            s = Settings(sp)
            self.assertFalse(s.get("vault_thumb_cache"))

            stub_app = types.SimpleNamespace(
                settings=s,
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)
            srv = LocalWebServer(lambda: api)
            stub_app.server = srv
            srv.start()
            try:
                self.assertEqual(api.set_setting("vault_thumb_cache", True)["value"], True)
                self.assertTrue(Settings(sp).get("vault_thumb_cache"))

                vp = tdp / "thumbs.vault"
                img_bytes = b"\x89PNG\r\n\x1a\nFAKE"
                if HAS_PIL:
                    from PIL import Image
                    buf = io.BytesIO()
                    Image.new("RGB", (64, 64), (120, 40, 200)).save(buf, format="PNG")
                    img_bytes = buf.getvalue()

                v = Vault.create(vp, "ThumbPw!1", log_n=10)
                v.add_bytes("pic.png", img_bytes)
                eid = v.entries[0].id
                v.wipe()

                opened = api.open_vault(str(vp), "ThumbPw!1")
                sid = opened["session"]["sid"]
                sess = api._get_session(sid)

                if HAS_PIL:
                    with urllib.request.urlopen(f"{srv.base_url}/thumb/{sid}/{eid}?size=128") as resp:
                        self.assertEqual(resp.status, 200)
                        served = resp.read()
                    self.assertTrue(len(served) > 0)
                else:
                    served = b"\x89PNG\r\n\x1a\nTESTTHUMB"
                    self.assertTrue(sess.vault.put_cached_thumb(eid, 128, served))

                # Locking session flushes encrypted thumbnail index into .vault
                self.assertTrue(api.close_session(sid)["ok"])
                raw_vault = vp.read_bytes()
                self.assertNotIn(b"\x89PNG\r\n\x1a\n", raw_vault)
                self.assertNotIn(b"WEBPVP8", raw_vault)

                # Reopening vault loads cached thumbnail from encrypted index
                v2 = Vault.open(vp, "ThumbPw!1")
                try:
                    cached = v2.get_cached_thumb(eid, 128)
                    self.assertEqual(cached, served)
                    # Deleting entry prunes stale cached thumbnail
                    v2._commit([e for e in v2.entries if e.id != eid])
                    self.assertIsNone(v2.get_cached_thumb(eid, 128))
                finally:
                    v2.wipe()
            finally:
                srv.stop()

    def test_lossless_zlib_compression_and_optimize(self):
        import hashlib
        import os
        import threading
        import types
        from anemo_vault.config import CHUNK, Settings
        from anemo_vault.gui.api import VaultApi
        from anemo_vault.gui.server import LocalWebServer
        from anemo_vault.vault_io import Progress, VaultStream

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            sp = tdp / "settings.json"
            s = Settings(sp)
            self.assertEqual(s.get("compression_mode"), "smart")

            stub_app = types.SimpleNamespace(
                settings=s,
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)
            srv = LocalWebServer(lambda: api)
            stub_app.server = srv
            srv.start()
            try:
                # 1) Smart compression shrinks multi-chunk text and skips .jpg
                vp1 = tdp / "smart_comp.avlt"
                txt_data = b"ANEMO_LOG_LINE_0123456789\n" * 60000  # ~1.56 MB (> CHUNK)
                self.assertGreater(len(txt_data), CHUNK)
                jpg_data = os.urandom(32768)

                v = Vault.create(vp1, "CompPw!1", log_n=10)
                v.compression_mode = "smart"
                v.add_bytes("big.log", txt_data)
                v.add_bytes("pic.jpg", jpg_data)
                log_ent = next(e for e in v.entries if e.path == "big.log")
                jpg_ent = next(e for e in v.entries if e.path == "pic.jpg")
                self.assertEqual(log_ent.comp, 1)
                self.assertEqual(len(log_ent.chunk_lens), log_ent.nchunks)
                self.assertLess(log_ent.length, log_ent.size // 4)
                self.assertEqual(log_ent.sha, hashlib.sha256(txt_data).hexdigest())
                self.assertEqual(jpg_ent.comp, 0)
                self.assertIsNone(jpg_ent.chunk_lens)

                # SHA-256 verification and cross-chunk VaultStream seek pass
                rep = v.verify(v.entries, Progress(), threading.Event())
                self.assertTrue(rep and all(r["status"] == "ok" for r in rep))
                with VaultStream(v, log_ent) as vs:
                    vs.seek(CHUNK - 10)
                    slice_bytes = vs.read(64)
                    self.assertEqual(slice_bytes, txt_data[CHUNK - 10:CHUNK - 10 + 64])
                v.wipe()

                # Open via VaultApi, stream via LocalWebServer (incl. Byte Range) and rename preserving chunk_lens
                opened = api.open_vault(str(vp1), "CompPw!1")
                sid = opened["session"]["sid"]
                sess = api._get_session(sid)
                with urllib.request.urlopen(f"{srv.base_url}/media/{sid}/{log_ent.id}") as r:
                    self.assertEqual(r.status, 200)
                    self.assertEqual(r.read(), txt_data)
                rng_req = urllib.request.Request(
                    f"{srv.base_url}/media/{sid}/{log_ent.id}",
                    headers={"Range": f"bytes={CHUNK - 5}-{CHUNK + 15}"},
                )
                with urllib.request.urlopen(rng_req) as r_rng:
                    self.assertEqual(r_rng.status, 206)
                    self.assertEqual(r_rng.read(), txt_data[CHUNK - 5:CHUNK + 16])

                ren = api.rename_entry(sid, "big.log", "archive.log")
                st_ren = self._poll_task(api, ren["task_id"])
                self.assertEqual(st_ren["status"], "done", st_ren)
                ren_ent = next(e for e in sess.vault.entries if e.path == "archive.log")
                self.assertEqual(ren_ent.comp, 1)
                self.assertEqual(b"".join(sess.vault.iter_chunks(ren_ent)), txt_data)
                api.close_session(sid)

                # 2) Creating vault with compression_mode='off', then optimize_vault shrinks it cleanly
                self.assertEqual(api.set_setting("compression_mode", "off")["value"], "off")
                vp2 = tdp / "opt_me.avlt"
                raw_cr = api.create_vault(str(vp2), "OptPw!123")
                st_c = self._poll_task(api, raw_cr["task_id"])
                sid2 = st_c["result"]["session"]["sid"]
                sess2 = api._get_session(sid2)
                sess2.vault.add_bytes("data.txt", txt_data)
                self.assertEqual(next(e for e in sess2.vault.entries if e.path == "data.txt").comp, 0)
                before_sz = vp2.stat().st_size

                self.assertEqual(api.set_setting("compression_mode", "smart")["value"], "smart")
                opt = api.optimize_vault(sid2)
                st_opt = self._poll_task(api, opt["task_id"])
                self.assertEqual(st_opt["status"], "done", st_opt)
                self.assertEqual(st_opt["result"]["compressed_files"], 1)
                self.assertGreater(st_opt["result"]["saved_bytes"], before_sz // 2)
                self.assertLess(vp2.stat().st_size, before_sz // 2)
                ent2 = next(e for e in sess2.vault.entries if e.path == "data.txt")
                self.assertEqual(ent2.comp, 1)
                self.assertEqual(b"".join(sess2.vault.iter_chunks(ent2)), txt_data)
                api.close_session(sid2)
            finally:
                srv.stop()

    def test_static_hygiene_no_cvlt_or_legacy_traces(self):
        forbidden = (
            "CVLT" + "3",
            "CVLT" + "4",
            "Cyber" + "Vault",
            "Open-" + "Core",
            "pro_theme_req",
            "pro_ent_tab",
            "HAS_PYGAME",
            "HAS_MFPLAY",
        )
        pkg_dir = ROOT / "anemo_vault"
        files = list(pkg_dir.rglob("*.py")) + list((pkg_dir / "gui" / "web").iterdir())
        for fp in files:
            if not fp.is_file():
                continue
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            for tok in forbidden:
                self.assertNotIn(tok, txt, f"Forbidden legacy token {tok!r} found in {fp}")

        import re
        app_js = (pkg_dir / "gui" / "web" / "app.js").read_text(encoding="utf-8")
        m_icons = re.search(r"const ICONS = \{([\s\S]*?)\n  \};", app_js)
        self.assertIsNotNone(m_icons, "ICONS map missing from app.js")
        defined_icons = set(re.findall(r"^\s+([a-zA-Z0-9_]+):", m_icons.group(1), re.M))
        used_icons = set(re.findall(r"ICONS\.([a-zA-Z0-9_]+)", app_js))
        self.assertEqual(sorted(used_icons - defined_icons), [], "Undefined ICONS referenced in app.js")
        self.assertNotIn("sess.is_archive", app_js)
        self.assertNotIn("refreshExplorer(", app_js)




class TestSecurityHardeningRegressions(unittest.TestCase):
    def test_local_web_server_security_headers_mime_host_secfetch_and_pdf_header(self):
        import http.client
        import types
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi
        from anemo_vault.gui.server import LocalWebServer
        from anemo_vault.vault_io import Vault

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            html_file = tdp / "payload.html"
            html_file.write_text("<html><script>alert(1)</script></html>", encoding="utf-8")
            vp = tdp / "sec.vault"
            v = Vault.create(vp, "SecPass!99", log_n=10)
            v._commit(v.entries + v.plan_add([html_file], ""))
            v.wipe()

            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)
            srv = LocalWebServer(lambda: api)
            srv.start()
            stub_app.server = srv
            try:
                opened = api.open_vault(str(vp), "SecPass!99")
                self.assertTrue(opened.get("ok"), opened)
                sid = opened["session"]["sid"]
                sess = api._get_session(sid)
                ent = next(e for e in sess.vault.entries if e.name == "payload.html")

                # 1) Invalid Host header (including localhost mismatch) must be rejected with 403
                for bad_host in ("evil.example.com", f"localhost:{srv.port}"):
                    conn = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
                    conn.putrequest("GET", "/", skip_host=True)
                    conn.putheader("Host", bad_host)
                    conn.endheaders()
                    resp = conn.getresponse()
                    resp.read()
                    self.assertEqual(resp.status, 403, f"Expected 403 for Host={bad_host}")
                    self.assertEqual(resp.getheader("X-Content-Type-Options"), "nosniff")
                    self.assertEqual(resp.getheader("Server") or "", "")
                    conn.close()

                # 2) Sec-Fetch-Site: cross-site must be rejected with 403
                conn = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
                conn.request("GET", f"/s/{srv.token}/", headers={"Sec-Fetch-Site": "cross-site"})
                resp = conn.getresponse()
                resp.read()
                self.assertEqual(resp.status, 403)
                conn.close()

                # 3) Active HTML media must be forced to octet-stream + attachment + security headers
                conn = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
                conn.request("GET", f"/s/{srv.token}/media/{sid}/{ent.id}", headers={"Sec-Fetch-Site": "same-origin"})
                resp = conn.getresponse()
                resp.read()
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.getheader("Content-Type"), "application/octet-stream")
                self.assertIn("attachment", (resp.getheader("Content-Disposition") or "").lower())
                self.assertEqual(resp.getheader("X-Content-Type-Options"), "nosniff")
                self.assertEqual(resp.getheader("X-Frame-Options"), "DENY")
                self.assertEqual(resp.getheader("Referrer-Policy"), "no-referrer")
                self.assertIn("default-src 'self'", resp.getheader("Content-Security-Policy") or "")
                self.assertEqual(resp.getheader("Server") or "", "")
                conn.close()

                # 4) FFmpeg / thumb-stream helpers are completely removed
                self.assertFalse(hasattr(srv, "_thumb_video"))
                self.assertFalse(hasattr(srv, "_verify_thumb_token"))
                api.close_session(sid)
            finally:
                srv.stop()

    def test_open_external_entry_blocks_executables_and_media_window_isolation(self):
        import types
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi, _MediaWindowApi
        from anemo_vault.vault_io import Vault

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            exe_file = tdp / "dropper.exe"
            exe_file.write_bytes(b"MZ_FAKE_BINARY")
            vp1 = tdp / "exec.vault"
            v1 = Vault.create(vp1, "SecPass!99", log_n=10)
            v1._commit(v1.entries + v1.plan_add([exe_file], ""))
            v1.wipe()

            txt_file = tdp / "other.txt"
            txt_file.write_text("other", encoding="utf-8")
            vp2 = tdp / "other.vault"
            v2 = Vault.create(vp2, "SecPass!99", log_n=10)
            v2._commit(v2.entries + v2.plan_add([txt_file], ""))
            v2.wipe()

            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)
            sid1 = api.open_vault(str(vp1), "SecPass!99")["session"]["sid"]
            sid2 = api.open_vault(str(vp2), "SecPass!99")["session"]["sid"]
            sess1 = api._get_session(sid1)
            ent = next(e for e in sess1.vault.entries if e.name == "dropper.exe")
            out = api.open_external_entry(sid1, ent.id)
            self.assertFalse(out.get("ok"), out)

            # _MediaWindowApi.get_bootstrap must only expose its own sid
            mw = _MediaWindowApi(api, "win-1", sid1)
            boot = mw.get_bootstrap()
            sids = [s.get("sid") for s in boot.get("open_sessions", [])]
            self.assertEqual(sids, [sid1])

            # open_external_url must reject unknown target
            bad_url = api.open_external_url("arbitrary")
            self.assertFalse(bad_url.get("ok"), bad_url)

            api.close_session(sid1)
            api.close_session(sid2)

    def test_self_inclusion_blocked_across_vault_api_and_cli(self):
        import os
        import types
        from anemo_vault.cli import run_cli
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi
        from anemo_vault.vault_io import ArchiveVault, Vault

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            sub = tdp / "parent_dir"
            sub.mkdir()
            sample = sub / "doc.txt"
            sample.write_text("secret", encoding="utf-8")
            vp = sub / "inside.avlt"
            v = Vault.create(vp, "SelfPass!1", log_n=10)
            v._commit(v.entries + v.plan_add([sample], ""))

            # 1) Direct self-inclusion & parent-folder inclusion must raise VaultError
            with self.assertRaises(VaultError):
                v.plan_add([vp], "")
            with self.assertRaises(VaultError):
                v.plan_add([sub], "")
            # Hardlink to vault must also raise VaultError
            hl = tdp / "hardlink.avlt"
            os.link(vp, hl)
            with self.assertRaises(VaultError):
                v.plan_add([hl], "")
            # Symlink to vault must also raise VaultError
            sl = tdp / "symlink.avlt"
            try:
                sl.symlink_to(vp)
                with self.assertRaises(VaultError):
                    v.plan_add([sl], "")
            except (OSError, NotImplementedError):
                pass
            v.wipe()

            # 2) ArchiveVault (.zip) self-inclusion must also raise VaultError
            import zipfile as _zf
            zp = sub / "inside.zip"
            with _zf.ZipFile(zp, "w") as _z:
                _z.write(sample, "doc.txt")
            av = ArchiveVault.open(zp, "SelfPass!1")
            with self.assertRaises(VaultError):
                av.plan_add([zp], "")
            with self.assertRaises(VaultError):
                av.plan_add([sub], "")
            av.wipe()

            # 3) VaultApi create_vault, add_items_to_vault & autofilter_run block self-inclusion & require shred confirmation
            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)

            # Unconfirmed secure_del must be rejected
            r_shred1 = api.create_vault(str(tdp / "new.avlt"), "SelfPass!1", "", [str(sample)], secure_del=True)
            self.assertFalse(r_shred1.get("ok"), r_shred1)
            self.assertTrue(vp.exists())

            # Creating vault over an existing selected file must be rejected
            r_self_create = api.create_vault(str(vp), "SelfPass!1", "", [str(vp)])
            self.assertFalse(r_self_create.get("ok"), r_self_create)
            r_parent_create = api.create_vault(str(vp), "SelfPass!1", "", [str(sub)])
            self.assertFalse(r_parent_create.get("ok"), r_parent_create)

            opened = api.open_vault(str(vp), "SelfPass!1")
            sid = opened["session"]["sid"]
            r_add_self = api.add_items_to_vault(sid, "", [str(vp)], secure_del=False)
            self.assertFalse(r_add_self.get("ok"), r_add_self)
            r_add_parent = api.add_items_to_vault(sid, "", [str(sub)], secure_del=False)
            self.assertFalse(r_add_parent.get("ok"), r_add_parent)
            r_add_shred = api.add_items_to_vault(sid, "", [str(tdp / "outside.txt")], secure_del=True, confirm_secure_del=False)
            self.assertFalse(r_add_shred.get("ok"), r_add_shred)
            r_af_shred = api.autofilter_run(str(sub), str(tdp / "af.avlt"), "SelfPass!1", ["doc"], create_new=True, confirm_secure_del=False)
            self.assertFalse(r_af_shred.get("ok"), r_af_shred)
            r_af_inside = api.autofilter_run(str(sub), str(sub / "af_inside.avlt"), "SelfPass!1", ["doc"], create_new=True, confirm_secure_del=True)
            self.assertFalse(r_af_inside.get("ok"), r_af_inside)
            api.close_session(sid)

            # 4) CLI add must reject self-inclusion with non-zero exit code
            rc = run_cli(["add", str(vp), str(vp), "-p", "SelfPass!1"])
            self.assertNotEqual(rc, 0)

    def test_p2p_ticket_bomb_and_recovery_mask(self):
        import base64
        import zlib
        from anemo_vault.p2p import decode_p2p_ticket
        from anemo_vault.recovery import RecoveryEngine

        # P2P ticket zlib decompression bomb (>64 KiB) must fail
        bomb_raw = zlib.compress(b"A" * (200 * 1024), level=9)
        bomb_ticket = "AVP2P1-" + base64.urlsafe_b64encode(bomb_raw).decode("ascii").rstrip("=")
        with self.assertRaises(Exception):
            decode_p2p_ticket(bomb_ticket)

        # parse_mask preserves unknown ?token instead of dropping '?'
        pools, _total = RecoveryEngine.parse_mask("?q?d")
        self.assertEqual(pools[0], ["?q"])
        self.assertEqual(len(pools[1]), 10)

        # run_recovery must not mutate caller-provided cancel_event
        cancel_ev = threading.Event()
        res = RecoveryEngine.run_recovery(
            lambda pw: pw == "42",
            RecoveryEngine.iter_bruteforce("0123456789", 2, 2),
            cancel_event=cancel_ev,
        )
        self.assertEqual(res[0], "42")
        self.assertFalse(cancel_ev.is_set())

    def test_nested_archive_browsing_and_convert_to_vault(self):
        import types
        import zipfile
        from anemo_vault.config import Settings, locate_unrar
        from anemo_vault.gui.api import VaultApi

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            zip_p = tdp / "bundle.zip"
            with zipfile.ZipFile(zip_p, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("notes/hello.txt", "nested-hello-world")
                zf.writestr("img/fake.png", b"\x89PNG\r\n\x1a\nPAYLOAD")

            vp = tdp / "outer.vault"
            v = Vault.create(vp, "OuterPass!1", log_n=10)
            v.add_bytes("archives/bundle.zip", zip_p.read_bytes())
            v.wipe()

            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)

            # 1) Open outer vault and locate nested zip entry
            op = api.open_vault(str(vp), "OuterPass!1")
            self.assertTrue(op["ok"], op)
            parent_sid = op["session"]["sid"]
            lst = api.list_entries(parent_sid, "archives")
            self.assertTrue(lst["ok"], lst)
            zip_ent = next(it for it in lst["items"] if it["name"] == "bundle.zip")
            self.assertEqual(zip_ent["kind"], "archive")

            # 2) Open nested archive inside vault, verify entries & reuse
            nop = api.open_nested_archive(parent_sid, zip_ent["id"])
            self.assertTrue(nop["ok"], nop)
            self.assertTrue(nop["session"]["is_nested"])
            self.assertTrue(nop["session"]["read_only"])
            self.assertEqual(nop["session"]["parent_sid"], parent_sid)
            child_sid = nop["session"]["sid"]

            nop2 = api.open_nested_archive(parent_sid, zip_ent["id"])
            self.assertTrue(nop2["ok"] and nop2.get("already_open"))
            self.assertEqual(nop2["session"]["sid"], child_sid)

            c_list = api.list_entries(child_sid, "notes")
            self.assertTrue(c_list["ok"], c_list)
            txt_ent = next(it for it in c_list["items"] if it["name"] == "hello.txt")
            tr = api.read_text_entry(child_sid, txt_ent["id"])
            self.assertTrue(tr["ok"], tr)
            self.assertEqual(tr["text"], "nested-hello-world")

            # 3) Convert nested archive to standalone .vault and verify contents
            conv_dst = tdp / "converted.avlt"
            conv = api.convert_archive_to_vault(child_sid, str(conv_dst), "ConvPass!9", hint="from-zip")
            self.assertTrue(conv["ok"], conv)
            st = None
            for _ in range(100):
                st = api.poll_task(conv["task_id"])
                if st["status"] != "running":
                    break
                time.sleep(0.05)
            self.assertEqual(st["status"], "done", st)
            self.assertEqual(st["result"]["count"], 2)
            cv = Vault.open(conv_dst, "ConvPass!9")
            try:
                by_path = {e.path: b"".join(cv.iter_chunks(e)) for e in cv.entries if not e.is_dir}
                self.assertEqual(by_path.get("notes/hello.txt"), b"nested-hello-world")
                self.assertEqual(by_path.get("img/fake.png"), b"\x89PNG\r\n\x1a\nPAYLOAD")
            finally:
                cv.wipe()

            # 4) Closing parent vault cascades and closes nested archive session
            api.close_session(parent_sid)
            self.assertFalse(api.list_entries(child_sid, "")["ok"])

        # 5) Sanity-check UnRAR detection when WinRAR is installed locally
        winrar_unrar = Path(r"C:\Program Files\WinRAR\UnRAR.exe")
        if winrar_unrar.is_file():
            self.assertIsNotNone(locate_unrar())

    def test_webview2_startup_hardening_and_request_counter(self):
        import urllib.request
        from anemo_vault.cli import _parse_cli_args
        from anemo_vault.gui.app import _build_browser_args, _detect_webview2_info
        from anemo_vault.gui.server import LocalWebServer

        # 1) --software-render and --debug-gui must not be treated as file paths
        act, paths = _parse_cli_args(["--software-render", "--debug-gui"])
        self.assertIsNone(act)
        self.assertEqual(paths, [])
        act2, paths2 = _parse_cli_args(["--no-gpu", "sample.vault"])
        self.assertEqual(act2, "open_vault")
        self.assertEqual(paths2, ["sample.vault"])

        # 2) Browser args helper adds --no-proxy-server and GPU disable flags cleanly without dupes
        args_default = _build_browser_args("", software_render=False)
        self.assertIn("--no-proxy-server", args_default.split())
        self.assertNotIn("--disable-gpu", args_default.split())
        args_sw = _build_browser_args("--no-proxy-server --foo=bar", software_render=True)
        toks = args_sw.split()
        self.assertEqual(toks.count("--no-proxy-server"), 1)
        self.assertIn("--disable-gpu", toks)
        self.assertIn("--disable-gpu-compositing", toks)
        self.assertIn("--foo=bar", toks)

        # 3) _detect_webview2_info returns (str | None, bool) without raising
        ver, inpriv = _detect_webview2_info()
        self.assertTrue(ver is None or isinstance(ver, str))
        self.assertIsInstance(inpriv, bool)

        # 4) LocalWebServer.request_count increments when serving index.html
        srv = LocalWebServer(lambda: None)
        url = srv.start()
        try:
            self.assertEqual(srv.request_count, 0)
            with urllib.request.urlopen(url, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                resp.read()
            self.assertGreaterEqual(srv.request_count, 1)
        finally:
            srv.stop()

    def test_http_rpc_bridge_and_browser_fallback_helpers(self):
        import json as _json
        import types
        import urllib.error
        import urllib.request
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi
        from anemo_vault.gui.app import _find_webview2_exe, _locate_app_browser
        from anemo_vault.gui.server import LocalWebServer

        # 1) Helpers must run cleanly without raising
        exe = _find_webview2_exe(None)
        self.assertTrue(exe is None or isinstance(exe, Path))
        brw = _locate_app_browser()
        self.assertTrue(brw is None or (isinstance(brw, tuple) and brw[0] in ("chromium", "firefox")))

        # 2) Default server (enable_http_api=False) must reject POST /api/... with 404
        srv_off = LocalWebServer(lambda: None, enable_http_api=False)
        url_off = srv_off.start()
        try:
            req = urllib.request.Request(
                f"{url_off}api/get_bootstrap",
                data=b'{"args":[]}',
                headers={
                    "Content-Type": "application/json",
                    "Origin": f"http://127.0.0.1:{srv_off.port}",
                    "X-Anemo-RPC": "1",
                },
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=5)
            self.assertEqual(ctx.exception.code, 404)
            with urllib.request.urlopen(url_off, timeout=5) as r:
                html_off = r.read().decode("utf-8")
            self.assertNotIn('name="anemo-bridge"', html_off)
        finally:
            srv_off.stop()

        # 3) Enabled server injects meta tag and enforces Origin, X-Anemo-RPC, and public method allowlist
        with tempfile.TemporaryDirectory() as td:
            stub_app = types.SimpleNamespace(
                settings=Settings(Path(td) / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)
            srv_on = LocalWebServer(lambda: api, enable_http_api=True)
            url_on = srv_on.start()
            origin = f"http://127.0.0.1:{srv_on.port}"
            try:
                with urllib.request.urlopen(url_on, timeout=5) as r:
                    html_on = r.read().decode("utf-8")
                self.assertIn('<meta name="anemo-bridge" content="http">', html_on)

                # Missing X-Anemo-RPC -> 403
                req_no_hdr = urllib.request.Request(
                    f"{url_on}api/check_password_strength",
                    data=b'{"args":["abc"]}',
                    headers={"Content-Type": "application/json", "Origin": origin},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req_no_hdr, timeout=5)
                self.assertEqual(ctx.exception.code, 403)

                # Private method _shutdown -> 403
                req_priv = urllib.request.Request(
                    f"{url_on}api/_shutdown",
                    data=b'{"args":[]}',
                    headers={"Content-Type": "application/json", "Origin": origin, "X-Anemo-RPC": "1"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req_priv, timeout=5)
                self.assertEqual(ctx.exception.code, 403)

                # Valid public method call -> 200
                req_ok = urllib.request.Request(
                    f"{url_on}api/check_password_strength",
                    data=b'{"args":["CorrectHorse!Battery9"]}',
                    headers={"Content-Type": "application/json", "Origin": origin, "X-Anemo-RPC": "1"},
                    method="POST",
                )
                with urllib.request.urlopen(req_ok, timeout=5) as r:
                    body = _json.loads(r.read().decode("utf-8"))
                self.assertTrue(body["ok"])
                self.assertIn("level", body["result"])

                # _heartbeat & _closing lifecycle
                req_hb = urllib.request.Request(
                    f"{url_on}api/_heartbeat",
                    data=b"{}",
                    headers={"Content-Type": "application/json", "Origin": origin, "X-Anemo-RPC": "1"},
                    method="POST",
                )
                with urllib.request.urlopen(req_hb, timeout=5) as r:
                    self.assertTrue(_json.loads(r.read().decode("utf-8"))["ok"])
                self.assertTrue(srv_on._has_seen_client)

                req_cl = urllib.request.Request(
                    f"{url_on}api/_closing",
                    data=b"{}",
                    headers={"Content-Type": "text/plain", "Origin": origin},
                    method="POST",
                )
                with urllib.request.urlopen(req_cl, timeout=5) as r:
                    self.assertTrue(_json.loads(r.read().decode("utf-8"))["ok"])
                self.assertTrue(srv_on.client_closed.is_set())
            finally:
                srv_on.stop()

        # 4) WebView2 fallback banner flag & external link allowlist
        with tempfile.TemporaryDirectory() as td:
            stub_app = types.SimpleNamespace(
                settings=Settings(Path(td) / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
                _browser_fallback_reason="",
            )
            api = VaultApi(stub_app)
            b_def = api.get_bootstrap()
            self.assertFalse(b_def.get("webview2_fallback"))
            self.assertTrue(b_def["links"]["webview2_download"].startswith("https://developer.microsoft.com/"))

            stub_app._browser_fallback_reason = "webview2_missing"
            self.assertTrue(api.get_bootstrap().get("webview2_fallback"))

            stub_app._browser_fallback_reason = "forced"
            self.assertFalse(api.get_bootstrap().get("webview2_fallback"))

        idx_html = (ROOT / "anemo_vault" / "gui" / "web" / "index.html").read_text(encoding="utf-8")
        app_js = (ROOT / "anemo_vault" / "gui" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="wv2-banner"', idx_html)
        self.assertIn("wv2_fallback_notice", app_js)
        self.assertIn("webview2_download", app_js)

    def test_window_closing_nonblocking_and_fast_profile_shred(self):
        import time
        from anemo_vault.gui.app import App, _shred_dir

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            prof = tdp / "anemovault_wv2_test"
            sub = prof / "EBWebView" / "Default"
            sub.mkdir(parents=True)
            unlocked = sub / "Cookies"
            unlocked.write_bytes(b"secret-session-data" * 16)
            locked = sub / "LOCKFILE"
            locked.write_bytes(b"locked-handle-bytes")

            # Hold an open file handle to simulate msedgewebview2.exe locking profile files on close
            with open(locked, "rb") as _fh:
                t0 = time.monotonic()
                _shred_dir(prof)
                dt = time.monotonic() - t0
            self.assertLess(dt, 0.5, f"_shred_dir stalled on locked file: {dt:.3f}s")
            self.assertFalse(unlocked.exists(), "Unlocked file should be removed immediately")

            # Remaining locked file can be cleaned once handle is released
            _shred_dir(prof)
            self.assertFalse(prof.exists())

            # App._on_window_closing() must be non-blocking and defer teardown/profile wipe to _on_closing()
            app = App()
            wv_dir = tdp / "anemovault_wv2_live"
            wv_dir.mkdir()
            (wv_dir / "state.db").write_bytes(b"1234")
            app._wv_storage_dir = str(wv_dir)

            t1 = time.monotonic()
            ret = app._on_window_closing()
            dt_close = time.monotonic() - t1
            self.assertIsNone(ret)
            self.assertLess(dt_close, 0.2, f"_on_window_closing took {dt_close:.3f}s")
            self.assertTrue(app._closing)
            self.assertFalse(app._closed)
            self.assertTrue(wv_dir.exists(), "Profile dir must not be deleted during FormClosing")

            # Finalizer _on_closing() completes teardown and removes profile dir
            app._on_closing()
            self.assertTrue(app._closed)
            self.assertFalse(wv_dir.exists())

    def test_browser_fallback_launcher_detach_and_sse_minimize_survival(self):
        import socket
        import threading
        import time
        import urllib.error
        import urllib.request
        from unittest import mock
        from anemo_vault.gui.app import App, _write_firefox_ephemeral_prefs
        from anemo_vault.gui.server import LocalWebServer

        # 1) /api/_events returns 404 when enable_http_api=False
        srv_off = LocalWebServer(lambda: None, enable_http_api=False)
        url_off = srv_off.start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"{url_off}api/_events", timeout=5)
            self.assertEqual(ctx.exception.code, 404)
        finally:
            srv_off.stop()

        # 2) _write_firefox_ephemeral_prefs writes required privacy & proxy prefs
        with tempfile.TemporaryDirectory() as td:
            _write_firefox_ephemeral_prefs(td)
            user_js = (Path(td) / "user.js").read_text(encoding="utf-8")
            self.assertIn('user_pref("browser.cache.disk.enable", false);', user_js)
            self.assertIn('user_pref("network.proxy.type", 0);', user_js)

        # 3) SSE keepalive tracks connected/disconnected sockets & clears client_closed
        def _open_sse(port: int, token: str) -> socket.socket:
            s = socket.create_connection(("127.0.0.1", port), timeout=5)
            req = (
                f"GET /s/{token}/api/_events HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{port}\r\n"
                f"Accept: text/event-stream\r\n"
                f"Connection: keep-alive\r\n\r\n"
            ).encode("ascii")
            s.sendall(req)
            buf = b""
            while b": connected\n\n" not in buf:
                chunk = s.recv(4096)
                if not chunk:
                    raise RuntimeError(f"SSE socket closed early: {buf!r}")
                buf += chunk
            return s

        srv = LocalWebServer(lambda: None, enable_http_api=True)
        srv.start()
        try:
            srv.client_closed.set()
            s1 = _open_sse(srv.port, srv.token)
            try:
                self.assertEqual(srv.active_sse_count, 1)
                self.assertTrue(srv._has_seen_client)
                self.assertTrue(srv._sse_ever_connected)
                self.assertFalse(srv.client_closed.is_set())
            finally:
                s1.close()
            deadline = time.monotonic() + 2.0
            while srv.active_sse_count != 0 and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertEqual(srv.active_sse_count, 0)
        finally:
            srv.stop()

        # 4) Fast-exiting launcher stub must NOT kill server while SSE is open (even with stale heartbeat)
        app = App(browser_mode=True)
        url = app.server.start()
        sse_sock = None
        fake_proc = mock.Mock()
        fake_proc.poll.return_value = 0  # simulates launcher stub exiting immediately

        try:
            with mock.patch("anemo_vault.gui.app._locate_app_browser", return_value=("firefox", "firefox.exe")), \
                 mock.patch("anemo_vault.gui.app.subprocess.Popen", return_value=fake_proc):
                t = threading.Thread(target=app._run_browser_app_mode, args=(url, "webview2_missing"), daemon=True)
                t.start()

                # Wait briefly for loop startup, then open SSE before stub check could kill it
                time.sleep(0.25)
                sse_sock = _open_sse(app.server.port, app.server.token)

                # Simulate minimized/backgrounded tab where JS setInterval was throttled for 60s
                app.server.last_heartbeat = time.monotonic() - 60.0
                # Simulate stray unload beacon while SSE is still active
                app.server.client_closed.set()

                # Wait past the old 4s proc-exit guard
                time.sleep(4.5)
                self.assertTrue(t.is_alive(), "Server exited prematurely while SSE stream was open")
                self.assertFalse(app._closed)

                # Closing SSE + keeping client_closed set should exit cleanly within ~4s
                sse_sock.close()
                sse_sock = None
                t.join(timeout=5.0)
                self.assertFalse(t.is_alive(), "Server did not exit after SSE disconnect + client_closed")
                self.assertTrue(app._closed)
        finally:
            if sse_sock is not None:
                sse_sock.close()
            app._on_closing()

        # 5) force_exit stops _run_browser_app_mode immediately even while SSE is open
        app2 = App(browser_mode=True)
        url2 = app2.server.start()
        sse_sock2 = None
        fake_proc2 = mock.Mock()
        fake_proc2.poll.return_value = None
        try:
            with mock.patch("anemo_vault.gui.app._locate_app_browser", return_value=("chromium", "chrome.exe")), \
                 mock.patch("anemo_vault.gui.app.subprocess.Popen", return_value=fake_proc2):
                t2 = threading.Thread(target=app2._run_browser_app_mode, args=(url2, "webview2_missing"), daemon=True)
                t2.start()
                time.sleep(0.25)
                sse_sock2 = _open_sse(app2.server.port, app2.server.token)
                app2.server.force_exit.set()
                t2.join(timeout=3.0)
                self.assertFalse(t2.is_alive(), "force_exit did not terminate browser fallback loop promptly")
                self.assertTrue(app2._closed)
        finally:
            if sse_sock2 is not None:
                sse_sock2.close()
            app2._on_closing()

    def test_avlt_default_extension_and_vault_converter_script(self):
        import importlib.util
        import json as _json
        import types
        import zipfile
        from anemo_vault.config import Settings, VAULT_EXT
        from anemo_vault.gui.api import VaultApi
        from anemo_vault.vault_io import Vault

        self.assertEqual(VAULT_EXT, ".avlt")

        # Load standalone converter script
        conv_path = ROOT / "scripts" / "convert_vault_to_avlt.py"
        spec = importlib.util.spec_from_file_location("convert_vault_to_avlt", conv_path)
        conv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(conv)

        def _poll_task(api_obj, tid: str, timeout: float = 15.0) -> dict:
            deadline = time.monotonic() + timeout
            st_local = None
            while time.monotonic() < deadline:
                st_local = api_obj.poll_task(tid)
                if st_local.get("status") != "running":
                    return st_local
                time.sleep(0.05)
            self.fail(f"Timed out waiting for task {tid}: {st_local}")

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            stub_app = types.SimpleNamespace(
                settings=Settings(tdp / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)

            # 1) create_vault defaults to .avlt when no extension is given
            src = tdp / "hello.txt"
            src.write_bytes(b"avlt-default-ext")
            r_def = api.create_vault(str(tdp / "my_new"), "ExtPass!1", "", [str(src)])
            self.assertTrue(r_def["ok"], r_def)
            st = _poll_task(api, r_def["task_id"])
            self.assertEqual(st["status"], "done", st)
            avlt_p = tdp / "my_new.avlt"
            self.assertTrue(avlt_p.is_file())
            self.assertFalse((tdp / "my_new.vault").exists())

            # 2) create_vault keeps explicit .avlt extension and normalizes .vault -> .vault.avlt (strict .avlt output)
            r_exp = api.create_vault(str(tdp / "explicit.avlt"), "ExtPass!1", "", [str(src)])
            self.assertTrue(r_exp["ok"], r_exp)
            st_e = _poll_task(api, r_exp["task_id"])
            self.assertEqual(st_e["status"], "done", st_e)
            self.assertTrue((tdp / "explicit.avlt").is_file())
            self.assertFalse((tdp / "explicit.avlt.avlt").exists())

            # Create an AVLT4 .vault fixture to test the standalone converter script
            leg_p = tdp / "legacy_ok.vault"
            Vault.create(leg_p, "ExtPass!1", log_n=10).wipe()

            # 3) convert_archive_to_vault appends .avlt when omitted
            zp = tdp / "arc.zip"
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("a.txt", b"zip-payload")
            op_z = api.open_vault(str(zp), None)
            self.assertTrue(op_z["ok"], op_z)
            r_cv = api.convert_archive_to_vault(op_z["session"]["sid"], str(tdp / "from_zip"), "ExtPass!1")
            self.assertTrue(r_cv["ok"], r_cv)
            st_cv = _poll_task(api, r_cv["task_id"])
            self.assertEqual(st_cv["status"], "done", st_cv)
            self.assertTrue((tdp / "from_zip.avlt").is_file())
            api.close_session(op_z["session"]["sid"])

            # 4) autofilter_run appends .avlt when create_new=True and no extension given
            af_src = tdp / "af_in"
            af_src.mkdir()
            (af_src / "pic.png").write_bytes(b"png-bytes")
            r_af = api.autofilter_run(str(af_src), str(tdp / "af_out"), "ExtPass!1", ["image"], create_new=True, confirm_secure_del=True)
            self.assertTrue(r_af["ok"], r_af)
            st_af = _poll_task(api, r_af["task_id"])
            self.assertEqual(st_af["status"], "done", st_af)
            self.assertTrue((tdp / "af_out.avlt").is_file())

            # 5) Converter script: detect AVLT4, reject fake & AVLT3, dry-run, copy w/ SHA-256, overwrite guard, rename, recursive
            self.assertEqual(conv.detect_anemovault_format(leg_p), "avlt4")
            fake = tdp / "not_ours.vault"
            fake.write_bytes(b"NOT_ANEMOVAULT_THIRD_PARTY_DATA" * 10)
            self.assertIsNone(conv.detect_anemovault_format(fake))
            self.assertEqual(conv.convert_file(fake)["status"], "skipped")
            self.assertTrue(fake.is_file())

            fake_v3 = tdp / "old_v3.vault"
            fake_v3.write_bytes(b"AVLT3\x00\x00\x00" + b"\x00" * 128 + b"AVLTEND3")
            self.assertIsNone(conv.detect_anemovault_format(fake_v3))
            self.assertEqual(conv.convert_file(fake_v3)["status"], "skipped")
            self.assertTrue(fake_v3.is_file())

            res_dry = conv.convert_file(leg_p, dry_run=True)
            self.assertEqual(res_dry["status"], "dry-run")
            self.assertTrue(leg_p.is_file())
            self.assertFalse((tdp / "legacy_ok.avlt").exists())

            res_cp = conv.convert_file(leg_p, copy=True)
            self.assertEqual(res_cp["status"], "ok")
            self.assertEqual(res_cp["action"], "copy")
            self.assertTrue(leg_p.is_file())
            leg_avlt = tdp / "legacy_ok.avlt"
            self.assertTrue(leg_avlt.is_file())
            v_cp = Vault.open(leg_avlt, "ExtPass!1")
            v_cp.wipe()

            # Overwrite guard protects existing .avlt
            res_prot = conv.convert_file(leg_p)
            self.assertEqual(res_prot["status"], "skipped")

            # Rename succeeds when overwrite=True
            res_rn = conv.convert_file(leg_p, overwrite=True)
            self.assertEqual(res_rn["status"], "ok")
            self.assertEqual(res_rn["action"], "rename")
            self.assertFalse(leg_p.exists())
            self.assertTrue(leg_avlt.is_file())

            # Recursive directory scan & settings rewrite
            nested = tdp / "sub" / "deep"
            nested.mkdir(parents=True)
            nv = nested / "deep.vault"
            Vault.create(nv, "DeepPw!1", log_n=10).wipe()
            targets = conv.collect_targets([tdp / "sub"], recursive=True)
            self.assertEqual(targets, [nv])
            settings_p = tdp / "mock_settings.json"
            settings_p.write_text(_json.dumps({"recent": [str(nv)], "managed_vaults": [{"path": str(nv)}]}), encoding="utf-8")
            rc = conv.main([str(tdp / "sub"), "-r", "--update-settings", "--settings-file", str(settings_p)])
            self.assertEqual(rc, 0)
            self.assertFalse(nv.exists())
            expected_dst = nested / "deep.avlt"
            self.assertTrue(expected_dst.is_file())
            upd = _json.loads(settings_p.read_text(encoding="utf-8"))
            self.assertEqual(upd["recent"][0], str(expected_dst.resolve()))
            self.assertEqual(upd["managed_vaults"][0]["path"], str(expected_dst.resolve()))

    def test_video_mp4_isobmff_free_box_steganography_lifecycle(self):
        import struct
        from anemo_vault.vault_io import (
            Vault,
            embed_vault_into_file,
            extract_vault_from_carrier,
            strip_vault_from_carrier,
        )

        def _box(btype: bytes, payload: bytes) -> bytes:
            return struct.pack(">I", 8 + len(payload)) + btype + payload

        def _parse_isobmff_boxes(data: bytes) -> list[tuple[bytes, int]]:
            boxes = []
            pos = 0
            total = len(data)
            while pos < total:
                self.assertGreaterEqual(total - pos, 8, f"Truncated box at {pos}/{total}")
                sz32 = struct.unpack(">I", data[pos:pos + 4])[0]
                btype = data[pos + 4:pos + 8]
                if sz32 == 1:
                    self.assertGreaterEqual(total - pos, 16)
                    box_sz = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
                    self.assertGreaterEqual(box_sz, 16)
                else:
                    box_sz = sz32
                    self.assertGreaterEqual(box_sz, 8)
                self.assertLessEqual(box_sz, total - pos, f"Box {btype!r} overflows EOF")
                boxes.append((btype, box_sz))
                pos += box_sz
            self.assertEqual(pos, total)
            return boxes

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            pw = "VideoStego!7"

            # 1) Minimal spec-valid ISO BMFF MP4 (ftyp + moov + mdat)
            orig_mp4 = _box(b"ftyp", b"isom\x00\x00\x02\x00isomiso2mp41") + _box(b"moov", b"\x00" * 32) + _box(b"mdat", b"VIDEO_FRAME_" * 64)
            mp4_p = tdp / "clip.mp4"
            mp4_p.write_bytes(orig_mp4)
            vp = tdp / "secret.avlt"
            v = Vault.create(vp, pw, log_n=10, hint="vid-hint")
            v.add_bytes("note.txt", b"hidden-in-mp4")
            v.wipe()

            stego_mp4 = tdp / "clip_stego.mp4"
            embed_vault_into_file(vp, mp4_p, stego_mp4, method="polyglot")

            # Verify valid ISO BMFF box stream ending in a 64-bit 'free' box
            boxes = _parse_isobmff_boxes(stego_mp4.read_bytes())
            self.assertEqual([b[0] for b in boxes], [b"ftyp", b"moov", b"mdat", b"free"])

            peek = Vault.peek_info(stego_mp4)
            self.assertEqual(peek["kind"], "avlt4")
            self.assertEqual(peek["carrier_mode"], "polyglot")
            self.assertEqual(peek["hint"], "vid-hint")

            # In-carrier edit + master-key rotation must keep ISO BMFF free box size valid
            vc = Vault.open(stego_mp4, pw)
            try:
                self.assertTrue(vc._mp4_free_carrier)
                vc.add_bytes("extra.txt", b"edited-inside-mp4-" * 20)
                vc.change_password(pw, "NewVidPw!8", new_hint="rotated", rotate_master_key=True)
            finally:
                vc.wipe()
            boxes_after = _parse_isobmff_boxes(stego_mp4.read_bytes())
            self.assertEqual([b[0] for b in boxes_after], [b"ftyp", b"moov", b"mdat", b"free"])
            self.assertNotEqual(boxes_after[-1][1], boxes[-1][1])

            # Extract vault & verify edited contents
            ext_v = tdp / "extracted.avlt"
            self.assertEqual(extract_vault_from_carrier(stego_mp4, ext_v), "polyglot")
            ve = Vault.open(ext_v, "NewVidPw!8")
            try:
                by_name = {e.path: b"".join(ve.iter_chunks(e)) for e in ve.entries if not e.is_dir}
                self.assertEqual(by_name["note.txt"], b"hidden-in-mp4")
                self.assertEqual(by_name["extra.txt"], b"edited-inside-mp4-" * 20)
            finally:
                ve.wipe()

            # Strip carrier restores exact byte-for-byte original MP4 (no leftover free box!)
            clean_mp4 = tdp / "clean.mp4"
            self.assertEqual(strip_vault_from_carrier(stego_mp4, clean_mp4), "polyglot")
            self.assertEqual(clean_mp4.read_bytes(), orig_mp4)

            # Re-embedding into an already-stego MP4 must not stack duplicate free boxes
            stego_mp4_2 = tdp / "clip_stego2.mp4"
            embed_vault_into_file(vp, stego_mp4, stego_mp4_2, method="polyglot")
            self.assertEqual([b[0] for b in _parse_isobmff_boxes(stego_mp4_2.read_bytes())], [b"ftyp", b"moov", b"mdat", b"free"])
            clean_mp4_2 = tdp / "clean2.mp4"
            strip_vault_from_carrier(stego_mp4_2, clean_mp4_2)
            self.assertEqual(clean_mp4_2.read_bytes(), orig_mp4)

            # 2) Non-MP4 video carrier (.mkv EBML header): universal EOF Polyglot + exact strip
            orig_mkv = b"\x1a\x45\xdf\xa3" + b"MATROSKA_BODY_" * 64
            mkv_p = tdp / "clip.mkv"
            mkv_p.write_bytes(orig_mkv)
            stego_mkv = tdp / "clip_stego.mkv"
            embed_vault_into_file(vp, mkv_p, stego_mkv, method="polyglot")
            self.assertEqual(Vault.peek_info(stego_mkv)["carrier_mode"], "polyglot")
            clean_mkv = tdp / "clean.mkv"
            strip_vault_from_carrier(stego_mkv, clean_mkv)
            self.assertEqual(clean_mkv.read_bytes(), orig_mkv)

    def test_generate_password_api_and_ui_wiring(self):
        import types
        from anemo_vault.config import Settings
        from anemo_vault.gui.api import VaultApi

        with tempfile.TemporaryDirectory() as td:
            stub_app = types.SimpleNamespace(
                settings=Settings(Path(td) / "settings.json"),
                server=None,
                window=None,
                get_hwnd=lambda: 0,
            )
            api = VaultApi(stub_app)

            r_def = api.generate_password()
            self.assertTrue(r_def["ok"])
            self.assertEqual(r_def["length"], 20)
            self.assertEqual(len(r_def["password"]), 20)
            self.assertTrue(any(c.islower() for c in r_def["password"]))
            self.assertTrue(any(c.isupper() for c in r_def["password"]))
            self.assertTrue(any(c.isdigit() for c in r_def["password"]))
            self.assertTrue(any(not c.isalnum() for c in r_def["password"]))
            self.assertEqual(r_def["level"], 4)
            self.assertGreater(r_def["bits"], 80)

            r_min = api.generate_password(4)
            self.assertEqual(r_min["length"], 8)
            self.assertEqual(len(r_min["password"]), 8)

            r_max = api.generate_password(200)
            self.assertEqual(r_max["length"], 128)
            self.assertEqual(len(r_max["password"]), 128)

            r_32 = api.generate_password(32)
            self.assertEqual(r_32["length"], 32)
            self.assertEqual(len(r_32["password"]), 32)

        js = (Path(__file__).resolve().parent.parent / "anemo_vault" / "gui" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("generate_password", js)
        self.assertIn('renderPwGenRow("m")', js)
        self.assertIn('renderPwGenRow("cv")', js)
        self.assertIn("copy_to_clipboard(pw1.value, true)", js)


if __name__ == "__main__":
    unittest.main()
