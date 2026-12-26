"""Package-wide AnemoVault self-test suite."""
from __future__ import annotations

import ast
import ctypes
import hashlib
import hmac
import os
import re
import secrets
import stat
import struct
import sys
import tempfile
import threading
import time
import zipfile
import zlib
from pathlib import Path

from .cli import _parse_cli_args
from .config import APP_VER
from .gui.server import LocalWebServer
from .gui.theme import THEMES, media_bg_color, set_theme_globals
from .crypto import AESGCM, HKDF, _x25519_scalarmult, hashes
from .exceptions import WrongPassword, VaultError
from .i18n import CUR, S, T, _ORDER
from .os_integration import IPCManager
from .p2p import P2PSenderSession, p2p_receive_files
from .recovery import RecoveryEngine, _get_zip_crc_table
from .vault_io import (
    HDR4_TOTAL,
    Progress,
    Stash,
    Vault,
    VaultSession,
    VaultStream,
    _unpack_v4_header_meta,
    auto_filter_vault_folder,
    embed_vault_into_file,
    extract_vault_from_carrier,
    open_any_vault,
    repair_vault,
    scan_auto_filter_files,
    secure_delete,
)

def run_selftest():
    print(f"Running {APP_VER} self-test...")

    # 1) 15-dil cevirisi ve format yer tutucu tutarliligi
    expected_len = len(_ORDER)
    assert expected_len == 15, f"Expected 15 languages, got {expected_len}"
    ph_re = re.compile(r"\{[a-zA-Z0-9_]+\}")
    for key, tup in S.items():
        assert isinstance(tup, tuple) and len(tup) == expected_len, f"S[{key!r}] length != 15 ({len(tup)})"
        en_ph = set(ph_re.findall(tup[2]))
        for idx, lang_code in enumerate(_ORDER):
            val = tup[idx]
            assert isinstance(val, str) and val.strip(), f"Empty translation S[{key!r}][{lang_code}]"
            cur_ph = set(ph_re.findall(val))
            assert cur_ph == en_ph, f"Placeholder mismatch S[{key!r}][{lang_code}]: {cur_ph} != {en_ph}"

    used_keys = set()
    pkg_dir = Path(__file__).resolve().parent
    for pyf in pkg_dir.rglob("*.py"):
        if pyf.name == "selftest.py":
            continue
        tree = ast.parse(pyf.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "T":
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    used_keys.add(node.args[0].value)
    js_path = pkg_dir / "gui" / "web" / "app.js"
    if js_path.is_file():
        js_txt = js_path.read_text(encoding="utf-8")
        used_keys.update(re.findall(r'\b[tT]\(\s*["\']([^"\']+)["\']', js_txt))
    missing_t = sorted(used_keys - set(S.keys()))
    assert not missing_t, f"Missing S keys used in T(): {missing_t}"
    print("[PASS] 15-language translation table & placeholders")

    # 2) Kripto test vektorleri (AES-256-GCM NIST, HKDF RFC 5869, X25519 RFC 7748)
    k = bytes(32)
    n = bytes(12)
    pt = b"AnemoVault v0.7 vector check"
    aad = b"aad-header"
    ct = AESGCM(k).encrypt(n, pt, aad)
    assert AESGCM(k).decrypt(n, ct, aad) == pt
    h_okm = HKDF(
        algorithm=hashes.SHA256(),
        length=42,
        salt=bytes.fromhex("000102030405060708090a0b0c"),
        info=bytes.fromhex("f0f1f2f3f4f5f6f7f8f9"),
    ).derive(b"\x0b" * 22)
    assert h_okm == bytes.fromhex("3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865")
    alice_priv = bytes.fromhex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a")
    bob_pub = bytes.fromhex("de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f")
    shared_exp = bytes.fromhex("4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742")
    assert _x25519_scalarmult(alice_priv, bob_pub) == shared_exp
    print("[PASS] Crypto primitives (AES-256-GCM, HKDF-SHA256, X25519 RFC 7748)")

    with tempfile.TemporaryDirectory(prefix="av_test_") as td:
        td_p = Path(td)

        # 3) AVLT4 olusturma, parola ipucu, aninda parola degistirme, dosya tasima, verify
        src_dir = td_p / "src"
        src_dir.mkdir()
        f1 = src_dir / "hello.txt"
        f2 = src_dir / "bin.dat"
        sub = src_dir / "nested"
        sub.mkdir()
        f3 = sub / "deep.bin"
        f1.write_text("hello anemovault v0.7!", encoding="utf-8")
        f2.write_bytes(os.urandom(300_000))
        f3.write_bytes(os.urandom(120_000))

        vp = td_p / "test.vault"
        v = Vault.create(vp, "Pass123!", log_n=12, hint="first car")
        new_ents = v.plan_add([f1, f2, sub], "")
        v._commit(new_ents)
        v.wipe()

        info = Vault.peek_info(vp)
        assert info["kind"] == "avlt4" and info["hint"] == "first car", info

        try:
            Vault.open(vp, "WrongPass")
            raise AssertionError("Expected WrongPassword")
        except WrongPassword:
            pass

        v = Vault.open(vp, "Pass123!")
        assert len(v.entries) >= 4
        # Dosya & klasor tasima testi
        assert v.move_entries(["hello.txt"], "nested")
        assert any(e.path == "nested/hello.txt" for e in v.entries)
        # Aninda AVLT4 parola degistirme + yeni ipucu
        v.change_password("Pass123!", "NewPass456#", new_hint="second car")
        v.wipe()

        info2 = Vault.peek_info(vp)
        assert info2["hint"] == "second car", info2
        assert _unpack_v4_header_meta(vp.read_bytes()[:HDR4_TOTAL])["log_n"] == 12
        try:
            Vault.open(vp, "Pass123!")
            raise AssertionError("Old password still unlocked AVLT4")
        except WrongPassword:
            pass
        v = Vault.open(vp, "NewPass456#")
        rep = v.verify([e for e in v.entries if not e.is_dir], Progress(), threading.Event())
        assert rep and all(r["status"] == "ok" for r in rep)

        # 4) EncryptedTempStream diska duz metin yazmamali
        stash = Stash()
        hello_ent = next(e for e in v.entries if e.path == "nested/hello.txt")
        with stash.open_encrypted_temp_stream(v, hello_ent) as ets:
            enc_path, _ = stash._enc_map[hello_ent.id]
            assert b"hello anemovault" not in enc_path.read_bytes()
            assert ets.read() == b"hello anemovault v0.7!"
            ets.seek(6)
            assert ets.read(5) == b"anemo"
        stash.purge()
        assert not enc_path.exists()
        v.wipe()
        print("[PASS] AVLT4 lifecycle, hint peek, instant change_password, move_entries, EncryptedTempStream")

        # 5) Legacy AVLT3 header must be cleanly rejected
        fake_v3 = td_p / "legacy3.avlt"
        fake_v3.write_bytes(b"AVLT3\x00\x00\x00" + b"\x00" * 128 + b"AVLTEND3")
        assert Vault.peek_info(fake_v3)["kind"] is None
        v3_rejected = False
        try:
            Vault.open(fake_v3, "Old3Pass!")
        except VaultError:
            v3_rejected = True
        assert v3_rejected
        print("[PASS] Legacy AVLT3 cleanly rejected (AVLT4-only)")

        # 6) Polyglot gomme + normal baslik korunumu + iceride duzenleme + cikarma
        carrier = td_p / "photo.png"
        fake_png = b"\x89PNG\r\n\x1a\nFAKEPNG_BODY_" * 50
        carrier.write_bytes(fake_png)
        emb_out = td_p / "photo_emb.png"
        emb_ret = embed_vault_into_file(vp, carrier, emb_out, method="polyglot")
        assert emb_ret == str(emb_out)
        assert emb_out.read_bytes().startswith(fake_png)
        pinfo = Vault.peek_info(emb_out)
        assert pinfo["kind"] == "avlt4" and pinfo["carrier_mode"] == "polyglot" and pinfo["hint"] == "second car"
        ve = Vault.open(emb_out, "NewPass456#")
        extra = td_p / "extra.txt"
        extra.write_text("inside polyglot!", encoding="utf-8")
        ve._commit(ve.entries + ve.plan_add([extra], ""))
        ve.wipe()
        assert emb_out.read_bytes().startswith(fake_png)
        ve2 = Vault.open(emb_out, "NewPass456#")
        assert any(e.path == "extra.txt" for e in ve2.entries)
        ve2.wipe()
        ext_v = td_p / "extracted.vault"
        extract_vault_from_carrier(emb_out, ext_v)
        v_ext = Vault.open(ext_v, "NewPass456#")
        assert any(e.path == "extra.txt" for e in v_ext.entries)
        v_ext.wipe()
        print("[PASS] Polyglot embedding, in-carrier edit persistence & extraction")

        # 7) ArchiveVault (.zip) okuma ve duzenleme
        zp = td_p / "arc.zip"
        with zipfile.ZipFile(zp, "w") as zf:
            zf.writestr("a/doc.txt", b"zip content")
        av = open_any_vault(zp, None)
        assert any(e.path == "a/doc.txt" for e in av.entries)
        added_z = av.plan_add([extra], "")
        av._commit(av.entries + added_z)
        av.wipe()
        av2 = open_any_vault(zp, None)
        assert any(e.path == "extra.txt" for e in av2.entries)
        av2.wipe()
        print("[PASS] ArchiveVault (.zip) read & edit")

        # 8) Klasor Tarama (Include/Exclude/Embedded) + Klasor Oto-Filtre Kasalama + Guvenli Silme
        ro_file = td_p / "ro.txt"
        ro_file.write_bytes(b"secret bytes" * 20)
        os.chmod(ro_file, stat.S_IREAD)
        secure_delete(ro_file)
        assert not ro_file.exists()

        af_dir = td_p / "autofolder"
        (af_dir / "sub").mkdir(parents=True)
        m1 = af_dir / "keep.jpg"
        m2 = af_dir / "sub" / "vid.mp4"
        u1 = af_dir / "stay.txt"
        m1.write_bytes(b"JPGDATA1")
        m2.write_bytes(b"MP4DATA2")
        u1.write_bytes(b"UNTOUCHED")
        af_vp = td_p / "autofilter.vault"
        vaf = Vault.create(af_vp, "FilterPw1!", log_n=12)
        try:
            matches, untouched = scan_auto_filter_files(af_dir, ".jpg,.mp4", include_sub=True, exclude_path=af_vp)
            assert len(matches) == 2 and len(untouched) == 1
            deleted, skipped = auto_filter_vault_folder(af_dir, vaf, matches)
            assert deleted == 2 and skipped == 0
            assert not m1.exists() and not m2.exists() and u1.exists() and u1.read_bytes() == b"UNTOUCHED"
            if sys.platform.startswith("win"):
                from ctypes import wintypes as _wt
                _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
                _k32.CreateFileW.argtypes = [_wt.LPCWSTR, _wt.DWORD, _wt.DWORD, ctypes.c_void_p, _wt.DWORD, _wt.DWORD, _wt.HANDLE]
                _k32.CreateFileW.restype = ctypes.c_void_p
                _k32.CloseHandle.argtypes = [ctypes.c_void_p]
                _k32.CloseHandle.restype = _wt.BOOL
                locked_p = af_dir / "locked.jpg"
                locked_p.write_bytes(b"LOCKEDJPG")
                h_lock = _k32.CreateFileW(str(locked_p), 0x80000000, 0x00000001, None, 3, 0x80, None)
                invalid_h = ctypes.c_void_p(-1).value
                assert h_lock not in (None, 0, invalid_h)
                try:
                    m_lk, _ = scan_auto_filter_files(af_dir, ".jpg", include_sub=False, exclude_path=af_vp)
                    del_lk, sk_lk = auto_filter_vault_folder(af_dir, vaf, m_lk)
                    assert del_lk == 0 and sk_lk == 1
                    assert any(e.name == "locked.jpg" for e in vaf.entries)
                finally:
                    _k32.CloseHandle(h_lock)
        finally:
            vaf.wipe()

        assert Vault.peek_info(vp)["kind"] == "avlt4"
        assert Vault.peek_info(emb_out)["carrier_mode"] == "polyglot"
        print("[PASS] secure_delete (read-only), Auto-Filter Folder Vaulting & Embedded Peek")

        # 9) P2P E2EE loopback + yanlis PIN reddi + path traversal korumasi
        p2p_src = td_p / "p2p_in.bin"
        p2p_src.write_bytes(os.urandom(150_000))
        p2p_out = td_p / "p2p_out"
        p2p_out.mkdir()
        sender = P2PSenderSession([p2p_src], pin="987654")
        ticket = sender.start(try_upnp=False)
        try:
            try:
                p2p_receive_files(ticket, "000000", p2p_out)
                raise AssertionError("Wrong PIN should fail P2P handshake")
            except VaultError:
                pass
            saved, sas = p2p_receive_files(ticket, "987654", p2p_out)
            assert len(saved) == 1 and saved[0].read_bytes() == p2p_src.read_bytes() and len(sas) >= 6
        finally:
            sender.stop()
        # Archive-sourced P2P + concurrent VaultStream vs _commit
        av_p2p = open_any_vault(zp, None)
        try:
            a_ent = next(e for e in av_p2p.entries if not e.is_dir)
            s_arch = P2PSenderSession([{"rel": a_ent.path, "vault": av_p2p, "entry": a_ent, "size": a_ent.size, "sha": ""}], pin="246810")
            t_arch = s_arch.start(try_upnp=False)
            try:
                p2p_arch_out = td_p / "p2p_arch_out"
                saved_a, _ = p2p_receive_files(t_arch, "246810", p2p_arch_out)
                assert len(saved_a) == 1 and saved_a[0].read_bytes() == av_p2p.read_entry_bytes(a_ent)
            finally:
                s_arch.stop()
        finally:
            av_p2p.wipe()
        conc_v = Vault.open(vp, "NewPass456#")
        conc_sess = VaultSession(None, conc_v)
        conc_sid = "selftest_conc"

        class _StubApi:
            _app = type("_StubApp", (), {"settings": {"media_mode": "ram"}})()

            def _get_session(self, sid_arg):
                return conc_sess if sid_arg == conc_sid else None

        lws_conc = LocalWebServer(lambda: _StubApi())
        lws_conc.start()
        try:
            e0 = next(e for e in conc_v.entries if not e.is_dir)
            with VaultStream(conc_v, e0) as vs_open:
                _ = vs_open.read(4)
                extra2 = td_p / "extra2.txt"
                extra2.write_text("concurrent commit!", encoding="utf-8")
                conc_v._commit(conc_v.entries + conc_v.plan_add([extra2], ""))
                vs_open.seek(0)
                assert len(vs_open.read()) == e0.size

            # Silinen ogede VaultStream ve LocalWebServer bayat veri dondurmemeli
            del_e = next(e for e in conc_v.entries if not e.is_dir and e.name == "extra2.txt")
            with VaultStream(conc_v, del_e) as vs_del:
                assert vs_del.read() == b"concurrent commit!"
                assert lws_conc._get_ram_chunk(conc_sid, conc_v, del_e, 0) == b"concurrent commit!"
                assert (conc_sid, del_e.id, conc_v._rev, 0) in lws_conc._ram_cache
                rev_before = conc_v._rev
                conc_v._commit([e for e in conc_v.entries if e.id != del_e.id])
                lws_conc.invalidate_session(conc_sid)
                assert conc_v._rev > rev_before
                try:
                    vs_del._chunk(0)
                    raise AssertionError("Expected VaultError on deleted entry VaultStream._chunk")
                except VaultError as exc:
                    assert str(exc) == T("corrupt"), str(exc)
                vs_del.seek(0)
                try:
                    vs_del.read()
                    raise AssertionError("Expected VaultError on deleted entry VaultStream.read")
                except VaultError as exc:
                    assert str(exc) == T("corrupt"), str(exc)
                try:
                    lws_conc._get_ram_chunk(conc_sid, conc_v, del_e, 0)
                    raise AssertionError("Expected VaultError on deleted entry LocalWebServer._get_ram_chunk")
                except VaultError as exc:
                    assert str(exc) in ("Corrupt entry", T("corrupt")), str(exc)
                assert (conc_sid, del_e.id, rev_before, 0) not in lws_conc._ram_cache
        finally:
            lws_conc.stop()
            rev_pre_wipe = conc_v._rev
            conc_sess.lock_all()
            assert conc_v._rev > rev_pre_wipe
        print("[PASS] P2P E2EE transfer, Archive P2P, concurrent VaultStream+_commit & wrong-PIN rejection")

        # 10) IPC loopback testi
        got_ipc = []
        ev_ipc = threading.Event()
        old_info = IPCManager.INFO_PATH
        IPCManager.INFO_PATH = td_p / "ipc_test.json"
        ipc = IPCManager(on_message=lambda act, ps: (got_ipc.append((act, ps)), ev_ipc.set()))
        try:
            ipc.start_server()
            assert IPCManager.try_send_to_existing("ctx_add", ["a.txt", "b.txt"])
            assert ev_ipc.wait(2.0) and got_ipc == [("ctx_add", ["a.txt", "b.txt"])]
        finally:
            ipc.stop()
            IPCManager.INFO_PATH = old_info
        print("[PASS] IPC multi-file transport")

        # 11) Tema, medya arkaplani ve --ctx-open arguman ayristirma
        req_tokens = {"bg", "panel", "card", "field", "fg", "dim", "green", "sel", "hover",
                      "accent", "accent_fg", "accent_hover", "accent_press", "border", "media_bg", "red", "yellow"}
        for th_k, th_v in THEMES.items():
            assert req_tokens.issubset(set(th_v.keys())), f"Missing tokens in theme {th_k}"
            assert th_v["accent_hover"] != th_v["card"]
            assert th_v["accent"] != th_v["hover"]
        prev_th = CUR["theme"]
        try:
            set_theme_globals("dark")
            assert media_bg_color() != "#ffffff"
            set_theme_globals("light")
            assert media_bg_color() == "#ffffff"
            set_theme_globals("hacker")
            assert media_bg_color() == THEMES["hacker"]["media_bg"]
            set_theme_globals("sakura")
            assert media_bg_color() == THEMES["sakura"]["media_bg"]
            set_theme_globals("lunar")
            assert media_bg_color() == THEMES["lunar"]["media_bg"]
            set_theme_globals("bozkir")
            assert media_bg_color() == THEMES["bozkir"]["media_bg"]
        finally:
            set_theme_globals(prev_th)
        assert _parse_cli_args(["--ctx-open", "x.vault"]) == ("ctx_open", ["x.vault"])
        print("[PASS] Themes, media_bg_color, and --ctx-open parsing")

        # 12) RecoveryEngine: AVLT4, ZipCrypto, WinZip AES, Salvage
        # a) AVLT4 Smart Clue + Leet kurtarma & Mask kurtarma
        rv4 = td_p / "rec_v4.vault"
        v4r = Vault.create(rv4, "V@ult2025", log_n=10, hint="vault word")
        v4r.wipe()
        ctx4 = RecoveryEngine.inspect_target(rv4)
        assert ctx4["ok"] and ctx4["encrypted"] and ctx4["verifier"] is not None
        assert not ctx4["verifier"]("DefinitelyWrong999!")
        pw_smart, att_smart = RecoveryEngine.run_recovery(
            ctx4["verifier"],
            RecoveryEngine.iter_smart_clues("vault", hint_text=ctx4["hint"], use_leet=True, include_common=False),
            workers=2,
        )
        assert pw_smart == "V@ult2025" and att_smart >= 1

        # 3-parcali hatirlanan sozcuk kombinasyonu testi
        c3_list = list(RecoveryEngine.iter_smart_clues("ali, ankara, 99", use_leet=True, include_common=False))
        assert "AliAnkara99!" in c3_list and "aliankara99" in c3_list

        rv4_m = td_p / "rec_mask.vault"
        v4m = Vault.create(rv4_m, "Ab42", log_n=10)
        v4m.wipe()
        ctx4m = RecoveryEngine.inspect_target(rv4_m)
        pw_mask, _ = RecoveryEngine.run_recovery(
            ctx4m["verifier"], RecoveryEngine.iter_mask("Ab?d?d"), workers=4
        )
        assert pw_mask == "Ab42"

        # b) ZipCrypto ZIP kurtarma
        def _make_zipcrypto(dst_zip: Path, fname: str, data_bytes: bytes, pw_s: str):
            crc = zlib.crc32(data_bytes) & 0xFFFFFFFF
            tbl = _get_zip_crc_table()
            k0, k1, k2 = 0x12345678, 0x23456789, 0x34567890
            def upd(ch):
                nonlocal k0, k1, k2
                k0 = tbl[(k0 ^ ch) & 0xFF] ^ (k0 >> 8)
                k1 = (k1 + (k0 & 0xFF)) & 0xFFFFFFFF
                k1 = (k1 * 134775813 + 1) & 0xFFFFFFFF
                k2 = tbl[(k2 ^ (k1 >> 24)) & 0xFF] ^ (k2 >> 8)
            def enc_byte(pb):
                t = (k2 | 2) & 0xFFFF
                c = pb ^ (((t * (t ^ 1)) >> 8) & 0xFF)
                upd(pb)
                return c
            for pb in pw_s.encode("utf-8"):
                upd(pb)
            hdr12 = bytearray(b"A" * 11 + bytes([(crc >> 24) & 0xFF]))
            enc_all = bytearray()
            for b in bytes(hdr12) + data_bytes:
                enc_all.append(enc_byte(b))
            fn_b = fname.encode("utf-8")
            lfh = struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0x01, 0, 0, 0, crc, len(enc_all), len(data_bytes), len(fn_b), 0)
            cdh = struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 20, 20, 0x01, 0, 0, 0, crc, len(enc_all), len(data_bytes), len(fn_b), 0, 0, 0, 0, 0, 0)
            cd_off = len(lfh) + len(fn_b) + len(enc_all)
            eocd = struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, 1, 1, len(cdh) + len(fn_b), cd_off, 0)
            dst_zip.write_bytes(lfh + fn_b + bytes(enc_all) + cdh + fn_b + eocd)

        zc_path = td_p / "zipcrypto_test.zip"
        _make_zipcrypto(zc_path, "secret.txt", b"zipcrypto recovery payload", "Pin99")
        ctx_zc = RecoveryEngine.inspect_target(zc_path)
        assert ctx_zc["ok"] and ctx_zc["encrypted"] and not ctx_zc["verifier"]("bad")
        pw_zc, _ = RecoveryEngine.run_recovery(ctx_zc["verifier"], RecoveryEngine.iter_mask("Pin?d?d"), workers=2)
        assert pw_zc == "Pin99"

        # d) WinZip AES-256 ZIP kurtarma
        aes_zip = td_p / "aes256_test.zip"
        salt_w = os.urandom(16)
        dk_w = hashlib.pbkdf2_hmac("sha1", b"AesPass7", salt_w, 1000, 66)
        pvv_w = dk_w[-2:]
        enc_body = os.urandom(24)
        tag10 = hmac.new(dk_w[32:64], enc_body, hashlib.sha1).digest()[:10]
        comp_w = salt_w + pvv_w + enc_body + tag10
        fn_w = b"aes.txt"
        # Construct proper 11-byte WinZip AE-2 extra field: id(2)=0x9901, sz(2)=7, ver(2)=2, vendor(2)=b"AE", mode(1)=3, method(2)=8
        ax = struct.pack("<HHH2sBH", 0x9901, 7, 2, b"AE", 3, 8)
        lfh_w = struct.pack("<IHHHHHIIIHH", 0x04034B50, 51, 0x01, 99, 0, 0, 0, len(comp_w), 24, len(fn_w), len(ax))
        cdh_w = struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 51, 51, 0x01, 99, 0, 0, 0, len(comp_w), 24, len(fn_w), len(ax), 0, 0, 0, 0, 0)
        cd_off_w = len(lfh_w) + len(fn_w) + len(ax) + len(comp_w)
        eocd_w = struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, 1, 1, len(cdh_w) + len(fn_w) + len(ax), cd_off_w, 0)
        aes_zip.write_bytes(lfh_w + fn_w + ax + comp_w + cdh_w + fn_w + ax + eocd_w)
        ctx_wa = RecoveryEngine.inspect_target(aes_zip)
        assert ctx_wa["ok"] and ctx_wa["encrypted"] and not ctx_wa["verifier"]("AesPass0")
        pw_wa, _ = RecoveryEngine.run_recovery(ctx_wa["verifier"], RecoveryEngine.iter_mask("AesPass?d"), workers=2)
        assert pw_wa == "AesPass7"

        # e) Bozuk baslik / carving & polyglot salvage kurtarma
        carve_in = td_p / "damaged_prefix.bin"
        carve_in.write_bytes(b"GARBAGE_CORRUPTED_HEADER_" + rv4.read_bytes())
        salv_dir = td_p / "salv_out"
        sn, spaths = RecoveryEngine.salvage_file(carve_in, salv_dir)
        assert sn == 1 and Path(spaths[0]).exists()
        v_salv = Vault.open(spaths[0], "V@ult2025")
        v_salv.wipe()

        # f) Central Directory bozuk .zip LFH carving + sahte/bozuk .rar reddi
        good_zip = td_p / "cd_broken.zip"
        with zipfile.ZipFile(good_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("hello.txt", b"Salvageable ZIP payload 12345!")
        raw_z = good_zip.read_bytes()
        cd_idx = raw_z.rfind(b"PK\x01\x02")
        assert cd_idx > 0
        good_zip.write_bytes(raw_z[:cd_idx] + b"\x00" * (len(raw_z) - cd_idx))
        salv_zip_dir = td_p / "salv_zip_out"
        zn, zpaths = RecoveryEngine.salvage_file(good_zip, salv_zip_dir)
        assert zn == 1 and Path(zpaths[0]).read_bytes() == b"Salvageable ZIP payload 12345!"

        bad_rar = td_p / "corrupt.rar"
        bad_rar.write_bytes(b"NOT_A_REAL_RAR_ARCHIVE_0000")
        ctx_bad_rar = RecoveryEngine.inspect_target(bad_rar)
        assert not ctx_bad_rar["ok"]

        print("[PASS] RecoveryEngine (AVLT4 clue/mask, ZipCrypto, WinZip AES-256, Salvage/LFH, Corrupt RAR)")


        # 13) Red-Team Security + WebView GUI checks
        import socket as _sock
        import urllib.error as _uerr
        import urllib.request as _ureq
        from .p2p import P2PRelayServer, _PAKE_P, _PAKE_Q
        from .vault_io import ArchiveVault, is_vault_locked

        # a) RFC 3526 Group 14 prime/subgroup check
        assert pow(2, _PAKE_Q, _PAKE_P) == 1
        assert pow(3, _PAKE_P - 1, _PAKE_P) == 1
        assert pow(3, _PAKE_Q - 1, _PAKE_Q) == 1

        # b) Empty password rejection, AVLT4 master-key rotation, read_only enforcement, self-overwrite, ArchiveVault lock check
        try:
            Vault.create(td_p / "empty_pw.vault", "", log_n=10)
            raise AssertionError("Empty password should be rejected")
        except VaultError:
            pass
        mk_v = Vault.open(vp, "NewPass456#")
        old_mk = bytes(mk_v.master_key)
        mk_v.change_password("NewPass456#", "NewPass789$")
        assert bytes(mk_v.master_key) != old_mk
        mk_v.read_only = True
        for ro_fn in (
            lambda: mk_v._commit(list(mk_v.entries)),
            lambda: mk_v.change_password("NewPass789$", "Another1!"),
            lambda: mk_v.move_entries(["nested/hello.txt"], ""),
        ):
            try:
                ro_fn()
                raise AssertionError("Expected read_only VaultError")
            except VaultError:
                pass
        mk_v.read_only = False
        mk_v.change_password("NewPass789$", "NewPass456#")
        mk_v.wipe()

        try:
            embed_vault_into_file(vp, vp, vp, method="polyglot")
            raise AssertionError("Self-overwrite should be rejected")
        except VaultError:
            pass

        av_lk = ArchiveVault.open(zp)
        assert not is_vault_locked(av_lk)
        av_lk.wipe()
        assert is_vault_locked(av_lk)

        # d) LocalWebServer token-gated RAM stream, byte-range & lock invalidation
        ms_v = Vault.open(vp, "NewPass456#")
        ms_sess = VaultSession(None, ms_v)
        ms_sid = "selftest_ms"

        class _MediaStubApi:
            _app = type("_MediaStubApp", (), {"settings": {"media_mode": "ram"}})()

            def _get_session(self, sid_arg):
                return ms_sess if sid_arg == ms_sid else None

        ms_srv = LocalWebServer(lambda: _MediaStubApi())
        ms_srv.start()
        try:
            ms_ents = [e for e in ms_v.entries if not e.is_dir]
            assert len(ms_ents) >= 1
            m_url = f"{ms_srv.base_url}/media/{ms_sid}/{ms_ents[0].id}"
            with _ureq.urlopen(m_url) as r_sc:
                data_sc = r_sc.read()
                assert r_sc.status == 200 and len(data_sc) == ms_ents[0].size
            req_rng = _ureq.Request(m_url, headers={"Range": "bytes=0-3"})
            with _ureq.urlopen(req_rng) as r_rng:
                assert r_rng.status == 206 and r_rng.read() == data_sc[:4]
            bad_tok_url = f"http://127.0.0.1:{ms_srv.port}/s/invalid-token/media/{ms_sid}/{ms_ents[0].id}"
            try:
                _ureq.urlopen(bad_tok_url)
                raise AssertionError("Invalid LocalWebServer token must fail")
            except _uerr.HTTPError as he:
                assert he.code in (403, 404)
            ms_sess.lock_all()
            ms_srv.invalidate_session(ms_sid)
            try:
                _ureq.urlopen(m_url)
                raise AssertionError("Locked session media request must fail")
            except _uerr.HTTPError as he:
                assert he.code in (403, 404)
        finally:
            ms_srv.stop()
            ms_sess.lock_all()

        # e) P2PRelayServer AVRLY2 owner-token eviction protection + AVP2P-v2 PAKE relay transfer
        rly = P2PRelayServer(host="127.0.0.1", port=0)
        rly_port = rly.start()
        try:
            s_rly = P2PSenderSession([p2p_src], pin="73591248", relay_addr=f"127.0.0.1:{rly_port}")
            t_rly = s_rly.start(try_upnp=False)
            try:
                time.sleep(0.15)
                room_id = hashlib.sha256(s_rly.share_id.encode("utf-8")).digest()
                with _sock.create_connection(("127.0.0.1", rly_port), timeout=2.0) as ev_sock:
                    ev_sock.sendall(b"AVRLY2" + room_id + b"S" + secrets.token_bytes(32) + (b"\x00" * 32))
                    assert ev_sock.recv(16) == b""
                rly_ticket_only = {"v": 1, "id": s_rly.share_id, "ep": [], "relay": f"127.0.0.1:{rly_port}", "relays": [f"127.0.0.1:{rly_port}"]}
                try:
                    p2p_receive_files(rly_ticket_only, "00000000", td_p / "p2p_rly_bad")
                    raise AssertionError("Wrong PIN over relay must fail")
                except VaultError:
                    pass
                saved_r, _ = p2p_receive_files(rly_ticket_only, "73591248", td_p / "p2p_rly_out")
                assert len(saved_r) == 1 and saved_r[0].read_bytes() == p2p_src.read_bytes()
            finally:
                s_rly.stop()
        finally:
            rly.stop()

        # j) RecoveryEngine zip-bomb cap check
        from .recovery import MAX_SALVAGE_ENTRY
        zb_zip = td_p / "zipbomb.zip"
        with zipfile.ZipFile(zb_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("big.bin", b"\x00" * (MAX_SALVAGE_ENTRY + 1024))
        zn_b, zpaths_b = RecoveryEngine.salvage_file(zb_zip, td_p / "zb_out")
        assert zn_b == 0 and not zpaths_b

        # k) Noise-wrapped damaged AVLT4 repair
        dmg_p = td_p / "damaged_avlt4.avlt"
        dmg_p.write_bytes(b"PREFIX_NOISE" + vp.read_bytes() + b"SUFFIX_NOISE")
        rep_p = td_p / "repaired_avlt4.avlt"
        rep_res = repair_vault(dmg_p, "NewPass456#", out_path=rep_p)
        assert rep_res["repaired"] and rep_res["to_kind"] == "avlt4"
        v_rep = open_any_vault(rep_p, "NewPass456#")
        try:
            assert any(e.path == "nested/hello.txt" for e in v_rep.entries)
        finally:
            v_rep.wipe()

        # l) Tkinter-free HTML/CSS/JS GUI modules & web assets verification
        from .gui import api as _g_api, app as _g_app, server as _g_srv, theme as _g_th
        assert "tkinter" not in sys.modules
        assert hasattr(_g_app, "App") and hasattr(_g_api, "VaultApi") and hasattr(_g_srv, "LocalWebServer")
        assert set(_g_th.THEMES.keys()) == {"dark", "light", "hacker", "sakura", "lunar", "bozkir"}
        web_dir = Path(__file__).resolve().parent / "gui" / "web"
        for fn in ("index.html", "style.css", "app.js"):
            fp = web_dir / fn
            assert fp.is_file()
            txt = fp.read_text(encoding="utf-8")
            assert not re.search(r"\b(alert|confirm|prompt)\s*\(", txt), f"Browser popup found in {fn}"

        print("[PASS] Red-Team Security + WebView GUI checks")

    print("ALL SELF-TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_selftest())
