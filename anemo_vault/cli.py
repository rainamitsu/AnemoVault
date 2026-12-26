"""Headless CLI + legacy context-menu entrypoint for AnemoVault."""
from __future__ import annotations

import argparse
import ctypes
import getpass
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from .config import read_license_texts, APP_VER, CREATE_NO_WINDOW, LOG_N
from .exceptions import PasswordRequired, VaultError
from .p2p import P2PRelayServer, P2PSenderSession, p2p_receive_files
from .recovery import (
    RecoveryEngine,
    disable_win_console_quickedit,
    restore_process_priority,
    restore_win_console_mode,
    set_process_priority,
)
from .vault_io import (
    Progress,
    Vault,
    embed_vault_into_file,
    extract_vault_from_carrier,
    open_any_vault,
    repair_vault,
    safe_rel,
    strip_vault_from_carrier,
)


def _parse_cli_args(argv):
    action = None
    paths = []
    it = iter(argv)
    for a in it:
        if a == "--":
            paths.extend(str(x) for x in it)
            break
        if a == "--selftest":
            return "selftest", []
        elif a == "--ctx-open":
            action = "ctx_open"
        elif a == "--ctx-add":
            action = "ctx_add"
        elif a == "--ctx-new":
            action = "ctx_new"
        elif a == "--ctx-hash":
            action = "ctx_hash"
        elif str(a).startswith("--"):
            continue
        else:
            paths.append(str(a))
    if action is None and paths:
        action = "open_vault"
    return action, paths


def _prompt_pw(
    pw_arg: str | None,
    label: str = "Vault password: ",
    *,
    password_stdin: bool = False,
    password_file: str | None = None,
    confirm: bool = False,
    env_var: str | None = "ANEMOVAULT_PASSWORD",
) -> str:
    if pw_arg:
        return pw_arg
    if password_file:
        p = Path(password_file)
        if not p.is_file():
            raise VaultError(f"Password file not found: {p}")
        try:
            return p.read_text(encoding="utf-8").rstrip("\r\n")
        except OSError as exc:
            raise VaultError(f"Could not read password file: {exc}") from exc
    if password_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    if env_var:
        env_pw = os.environ.get(env_var, "")
        if env_pw:
            return env_pw
    pw = getpass.getpass(label)
    if confirm and getattr(sys.stdin, "isatty", lambda: False)():
        pw2 = getpass.getpass("Confirm password: ")
        if pw != pw2:
            raise VaultError("Passwords do not match.")
    return pw


def _open_cli_vault(
    vault_path: Path,
    pw_arg: str | None,
    *,
    password_stdin: bool = False,
    password_file: str | None = None,
):
    has_explicit = bool(pw_arg or password_stdin or password_file or os.environ.get("ANEMOVAULT_PASSWORD"))
    if has_explicit:
        pw = _prompt_pw(pw_arg, password_stdin=password_stdin, password_file=password_file)
        return open_any_vault(vault_path, pw)
    try:
        return open_any_vault(vault_path, None)
    except PasswordRequired:
        return open_any_vault(vault_path, _prompt_pw(None))


def _add_password_args(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("-p", "--password", default="")
    sp.add_argument("--password-stdin", action="store_true", help="Read password from standard input")
    sp.add_argument("--password-file", default="", help="Read password from a file")


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="anemovault", description=f"{APP_VER} Headless CLI & Automation")
    p.add_argument("-V", "--version", action="version", version=APP_VER)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("licenses", help="Display project license and third-party notices")
    sp.set_defaults(_fn=_cmd_licenses)

    sp = sub.add_parser("selftest", help="Run comprehensive self-test suite")
    sp.set_defaults(_fn=_cmd_selftest)

    sp = sub.add_parser("gui", help="Launch Desktop GUI")
    sp.add_argument("target", nargs="?", default="")
    sp.set_defaults(_fn=_cmd_gui)

    sp = sub.add_parser("create", help="Create an encrypted AVLT4 vault")
    sp.add_argument("vault")
    _add_password_args(sp)
    sp.add_argument("--hint", default="")
    sp.add_argument("--log-n", type=int, default=LOG_N)
    sp.set_defaults(_fn=_cmd_create)

    sp = sub.add_parser("info", help="Peek vault metadata without unlocking")
    sp.add_argument("vault")
    sp.set_defaults(_fn=_cmd_info)

    sp = sub.add_parser("list", help="List entries inside a vault")
    sp.add_argument("vault")
    _add_password_args(sp)
    sp.set_defaults(_fn=_cmd_list)

    sp = sub.add_parser("add", help="Add files/folders into an encrypted vault")
    sp.add_argument("vault")
    sp.add_argument("items", nargs="+")
    _add_password_args(sp)
    sp.add_argument("--dest", default="")
    sp.set_defaults(_fn=_cmd_add)

    sp = sub.add_parser("extract", help="Extract all entries from a vault")
    sp.add_argument("vault")
    sp.add_argument("dest_dir")
    _add_password_args(sp)
    sp.set_defaults(_fn=_cmd_extract)

    sp = sub.add_parser("verify", help="Verify vault cryptographic integrity")
    sp.add_argument("vault")
    _add_password_args(sp)
    sp.set_defaults(_fn=_cmd_verify)

    sp = sub.add_parser("passwd", help="Change vault password")
    sp.add_argument("vault")
    sp.add_argument("--old", default="")
    sp.add_argument("--new", default="")
    sp.add_argument("--password-stdin", action="store_true", help="Read new password from standard input")
    sp.add_argument("--password-file", default="", help="Read new password from a file")
    sp.add_argument("--hint", default=None)
    sp.set_defaults(_fn=_cmd_passwd)

    sp = sub.add_parser("repair", help="Repair a damaged or noise-wrapped AVLT4 vault")
    sp.add_argument("vault")
    _add_password_args(sp)
    sp.add_argument("-o", "--output", default="")
    sp.set_defaults(_fn=_cmd_repair)

    sp = sub.add_parser("recover", help="Run recovery against a locked vault/archive")
    sp.add_argument("target")
    sp.add_argument("--clue", default="")
    sp.add_argument("--mask", default="", help="Mask pattern (?l/?u/?d/?s/?a, ?w=clue/word, ?W=clue+leet); auto-combines with --clue/--wordlist")
    sp.add_argument("--wordlist", default="", help="Wordlist file path for dictionary recovery")
    sp.add_argument("--workers", type=int, default=4)
    sp.add_argument("--skip", type=int, default=0, help="Skip first N candidates to resume an interrupted run")
    sp.add_argument("--priority", choices=("idle", "below_normal", "normal"), default="below_normal",
                    help="CPU scheduling priority (default: below_normal so Alt-Tab stays responsive)")
    sp.add_argument("--bg", "--background", dest="bg", action="store_true",
                    help="Run recovery detached in background at low CPU priority")
    sp.add_argument("--state-file", default="", help="JSON state file for background recovery status/stop")
    sp.add_argument("--status", action="store_true", help="Check progress/result of a background recovery job")
    sp.add_argument("--stop", action="store_true", help="Cleanly stop a running background recovery job")
    sp.add_argument("--_bg-worker", dest="_bg_worker", action="store_true", help=argparse.SUPPRESS)
    sp.add_argument("-q", "--quiet", action="store_true", help="Suppress live progress output on stderr")
    sp.set_defaults(_fn=_cmd_recover)

    sp = sub.add_parser("p2p-send", help="Start a P2P encrypted file transfer session")
    sp.add_argument("items", nargs="+")
    sp.add_argument("--pin", default="")
    sp.add_argument("--relay", default="")
    sp.add_argument("--relay-auth", default="")
    sp.add_argument("--tls-ca", default="")
    sp.add_argument("--public", default="")
    sp.add_argument("--no-upnp", action="store_true", help="Skip UPnP discovery for fast local/relay startup")
    sp.set_defaults(_fn=_cmd_p2p_send)

    sp = sub.add_parser("p2p-recv", help="Receive files from a P2P ticket")
    sp.add_argument("ticket")
    sp.add_argument("dest_dir")
    sp.add_argument("--pin", default="")
    sp.add_argument("--relay-auth", default="")
    sp.add_argument("--tls-ca", default="")
    sp.set_defaults(_fn=_cmd_p2p_recv)

    sp = sub.add_parser("relay", help="Run a self-hosted P2P NAT-traversal relay server")
    sp.add_argument("--host", default="0.0.0.0")
    sp.add_argument("--port", type=int, default=47891)
    sp.add_argument("--auth-token", default=os.environ.get("AV_RELAY_AUTH_TOKEN", ""))
    sp.add_argument("--tls-cert", default="")
    sp.add_argument("--tls-key", default="")
    sp.set_defaults(_fn=_cmd_relay)

    sp = sub.add_parser("stego-embed", help="Embed an .avlt into a carrier file (polyglot or png_lsb)")
    sp.add_argument("vault")
    sp.add_argument("carrier")
    sp.add_argument("output")
    sp.add_argument("--method", choices=("polyglot", "png_lsb"), default="polyglot")
    sp.set_defaults(_fn=_cmd_stego_embed)

    sp = sub.add_parser("stego-extract", help="Extract an embedded .avlt from a polyglot or PNG LSB carrier")
    sp.add_argument("carrier")
    sp.add_argument("output")
    sp.add_argument("--strip-carrier", default="", help="Optional path to save clean carrier copy (EOF Polyglot only)")
    sp.set_defaults(_fn=_cmd_stego_extract)

    return p


def _cmd_licenses(_args) -> int:
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    texts = read_license_texts()
    print(texts["license"].rstrip())
    print("\n" + "=" * 60 + "\n")
    print(texts["third_party"].rstrip())
    return 0


def _cmd_selftest(_args) -> int:
    from .selftest import run_selftest
    return run_selftest()


def _cmd_gui(args) -> int:
    from .gui.app import App
    app = App(initial_action="open_vault" if args.target else None, initial_paths=[args.target] if args.target else [])
    app.run()
    return 0


def _cmd_create(args) -> int:
    pw = _prompt_pw(
        args.password,
        "New vault password: ",
        password_stdin=args.password_stdin,
        password_file=args.password_file,
        confirm=True,
    )
    v = Vault.create(Path(args.vault), pw, log_n=args.log_n, hint=args.hint)
    v.wipe()
    print(json.dumps({"created": str(Path(args.vault).resolve()), "kind": "avlt4"}))
    return 0


def _cmd_info(args) -> int:
    vp = Path(args.vault)
    if not vp.is_file():
        raise VaultError(f"File not found: {vp}")
    info = Vault.peek_info(vp)
    print(json.dumps(info, indent=2, ensure_ascii=False))
    return 0


def _cmd_list(args) -> int:
    v = _open_cli_vault(
        Path(args.vault),
        args.password,
        password_stdin=args.password_stdin,
        password_file=args.password_file,
    )
    try:
        items = [{"id": e.id, "path": e.path, "is_dir": e.is_dir, "size": e.size} for e in v.entries]
        print(json.dumps({"entries": items}, indent=2, ensure_ascii=False))
    finally:
        v.wipe()
    return 0


def _cmd_add(args) -> int:
    item_paths = [Path(x) for x in args.items]
    missing = [str(p) for p in item_paths if not p.exists()]
    if missing:
        raise VaultError(f"Path not found: {', '.join(missing)}")
    v = _open_cli_vault(
        Path(args.vault),
        args.password,
        password_stdin=args.password_stdin,
        password_file=args.password_file,
    )
    try:
        if getattr(v, "read_only", False):
            raise VaultError("Target vault/archive is read-only.")
        dest = safe_rel(args.dest).as_posix() if args.dest else ""
        new_ents = v.plan_add(item_paths, dest)
        if not new_ents:
            print(json.dumps({"added": 0, "skipped": int(v.skipped)}))
            return 0
        v._commit(list(v.entries) + new_ents)
        print(json.dumps({"added": len(new_ents), "total": len(v.entries)}))
    finally:
        v.wipe()
    return 0


def _cmd_extract(args) -> int:
    v = _open_cli_vault(
        Path(args.vault),
        args.password,
        password_stdin=args.password_stdin,
        password_file=args.password_file,
    )
    try:
        dest = Path(args.dest_dir)
        dest.mkdir(parents=True, exist_ok=True)
        pairs = [(e, e.path) for e in v.entries]
        ok_cnt, bad = v.extract(pairs, dest, Progress(), threading.Event())
        print(json.dumps({"extracted": ok_cnt, "bad": bad, "dest": str(dest.resolve())}))
        return 0 if not bad else 2
    finally:
        v.wipe()


def _cmd_verify(args) -> int:
    v = _open_cli_vault(
        Path(args.vault),
        args.password,
        password_stdin=args.password_stdin,
        password_file=args.password_file,
    )
    try:
        results = v.verify(v.entries, Progress(), threading.Event())
        ok_cnt = sum(1 for r in results if r.get("status") == "ok")
        bad = [r for r in results if r.get("status") != "ok"]
        print(json.dumps({"verified_ok": ok_cnt, "bad": len(bad), "failures": bad}))
        return 0 if not bad else 2
    finally:
        v.wipe()


def _cmd_passwd(args) -> int:
    old_pw = _prompt_pw(args.old, "Current password: ", env_var=None)
    new_pw = _prompt_pw(
        args.new,
        "New password: ",
        password_stdin=args.password_stdin,
        password_file=args.password_file,
        confirm=True,
    )
    v = Vault.open(Path(args.vault), old_pw)
    try:
        v.change_password(old_pw, new_pw, new_hint=args.hint)
        print(json.dumps({"status": "password_updated"}))
    finally:
        v.wipe()
    return 0


def _cmd_repair(args) -> int:
    pw = _prompt_pw(
        args.password,
        "Vault password: ",
        password_stdin=args.password_stdin,
        password_file=args.password_file,
    )
    out_p = Path(args.output) if args.output else None
    res = repair_vault(Path(args.vault), pw, out_path=out_p)
    print(json.dumps(res))
    return 0


def _fmt_dur(sec: float) -> str:
    s = max(0, int(sec))
    h, rem = divmod(s, 3600)
    m, sec_i = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec_i:02d}" if h else f"{m:02d}:{sec_i:02d}"


def _default_recover_state_path(target_p: Path) -> Path:
    cand = target_p.with_name(f"{target_p.name}.recover.json")
    try:
        if os.access(str(cand.parent if cand.parent.exists() else Path(".")), os.W_OK):
            return cand
    except OSError:
        pass
    return Path(tempfile.gettempdir()) / f"{target_p.name}.recover.json"


def _atomic_write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        if not sys.platform.startswith("win"):
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.fchmod(fd, 0o600)
            except (AttributeError, OSError):
                pass
            with os.fdopen(fd, "wb") as f:
                f.write(payload)
        else:
            tmp.write_bytes(payload)
        for attempt in range(5):
            try:
                os.replace(tmp, path)
                if not sys.platform.startswith("win"):
                    try:
                        os.chmod(path, 0o600)
                    except OSError:
                        pass
                return
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.015)
    finally:
        tmp.unlink(missing_ok=True)


def _read_json_safe(path: Path) -> dict:
    last_exc = None
    for _ in range(5):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            last_exc = exc
            time.sleep(0.015)
    raise VaultError(f"Could not read state file: {last_exc}")


def _pid_is_alive(pid: int) -> bool:
    try:
        pid_i = int(pid or 0)
    except (TypeError, ValueError):
        return False
    if pid_i <= 0:
        return False
    if sys.platform.startswith("win"):
        try:
            k32 = ctypes.windll.kernel32
            k32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
            k32.OpenProcess.restype = ctypes.c_void_p
            k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
            k32.GetExitCodeProcess.restype = ctypes.c_int
            k32.CloseHandle.argtypes = [ctypes.c_void_p]
            k32.CloseHandle.restype = ctypes.c_int
            h = k32.OpenProcess(0x1000, False, pid_i)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return False
            try:
                code = ctypes.c_uint32()
                if not k32.GetExitCodeProcess(h, ctypes.byref(code)):
                    return False
                return int(code.value) == 259  # STILL_ACTIVE
            finally:
                k32.CloseHandle(h)
        except Exception:
            return False
    try:
        reaped_pid, _ = os.waitpid(pid_i, os.WNOHANG)
        if reaped_pid == pid_i:
            return False
    except ChildProcessError:
        pass
    except OSError:
        pass
    try:
        os.kill(pid_i, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    try:
        stat_txt = Path(f"/proc/{pid_i}/stat").read_text(encoding="utf-8", errors="ignore")
        rparen = stat_txt.rfind(")")
        if rparen != -1:
            fields = stat_txt[rparen + 1:].strip().split()
            if fields and fields[0] == "Z":
                return False
    except OSError:
        pass
    return True


def _spawn_bg_recover(args, target_p: Path, state_p: Path, stop_p: Path) -> int:
    ctx = RecoveryEngine.inspect_target(target_p)
    if not ctx.get("ok"):
        print(json.dumps(ctx), file=sys.stderr)
        return 2
    if not ctx.get("encrypted"):
        print(json.dumps({"found": None, "attempts": 0, "encrypted": False}))
        return 0

    stop_p.unlink(missing_ok=True)
    state_res = state_p.resolve()
    target_res = target_p.resolve()
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")
    skip_n = max(0, int(args.skip))

    init_state = {
        "status": "starting",
        "pid": 0,
        "target": str(target_res),
        "state_file": str(state_res),
        "priority": args.priority,
        "workers": max(1, int(args.workers)),
        "attempts": skip_n,
        "total": 0,
        "pct": 0.0,
        "rate": 0.0,
        "elapsed": 0.0,
        "eta": None,
        "last_pw": "",
        "found": None,
        "resume_skip": skip_n,
        "started_at": now_iso,
        "updated_at": now_iso,
    }
    _atomic_write_json(state_res, init_state)

    pkg_root = str(Path(__file__).resolve().parent.parent)
    env = os.environ.copy()
    prev_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{pkg_root}{os.pathsep}{prev_pp}" if prev_pp else pkg_root

    base = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "anemo_vault"]
    cmd = base + [
        "recover",
        str(target_res),
        "--_bg-worker",
        "--state-file", str(state_res),
        "--workers", str(max(1, int(args.workers))),
        "--skip", str(skip_n),
        "--priority", args.priority,
        "--quiet",
    ]
    if args.clue:
        cmd += ["--clue", args.clue]
    if args.mask:
        cmd += ["--mask", args.mask]
    if args.wordlist:
        cmd += ["--wordlist", str(Path(args.wordlist).resolve())]

    popen_kw: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
        "env": env,
    }
    if sys.platform.startswith("win"):
        prio_flag = {
            "idle": 0x00000040,
            "below_normal": 0x00004000,
            "normal": 0x00000020,
        }.get(args.priority, 0x00004000)
        popen_kw["creationflags"] = CREATE_NO_WINDOW | 0x00000200 | prio_flag  # CREATE_NEW_PROCESS_GROUP
    else:
        popen_kw["start_new_session"] = True

    proc = subprocess.Popen(cmd, **popen_kw)
    try:
        cur = _read_json_safe(state_res)
        if cur.get("status") == "starting" and not cur.get("pid"):
            cur["pid"] = proc.pid
            _atomic_write_json(state_res, cur)
    except Exception:
        pass

    out_doc = {
        "status": "started",
        "pid": proc.pid,
        "state_file": str(state_res),
        "priority": args.priority,
    }
    if not args.quiet:
        inv = Path(sys.executable).name if getattr(sys, "frozen", False) else (Path(sys.argv[0]).name or "python run.py")
        if not getattr(sys, "frozen", False) and inv.endswith(".py"):
            inv = f"python {inv}"
        print(
            f"[recover] Started in background (PID={proc.pid}, priority={args.priority}).",
            file=sys.stderr,
        )
        print(f"  Status: {inv} recover \"{target_res}\" --status --state-file \"{state_res}\"", file=sys.stderr)
        print(f"  Stop:   {inv} recover \"{target_res}\" --stop --state-file \"{state_res}\"", file=sys.stderr)
    print(json.dumps(out_doc))
    return 0


def _cmd_recover(args) -> int:
    target_p = Path(args.target)
    state_p = Path(args.state_file) if args.state_file else _default_recover_state_path(target_p)
    stop_p = state_p.with_name(f"{state_p.name}.stop")

    if args.status:
        if not state_p.is_file():
            print(json.dumps({"error": f"State file not found: {state_p}"}), file=sys.stderr)
            return 2
        data = _read_json_safe(state_p)
        alive = _pid_is_alive(data.get("pid", 0))
        data["alive"] = alive
        if data.get("status") in ("starting", "running") and not alive:
            data["status"] = "exited"
        if not args.quiet:
            st = data.get("status", "?")
            att = int(data.get("attempts", 0))
            tot = int(data.get("total", 0))
            rate = float(data.get("rate", 0.0))
            cnt = f"{att:,}/{tot:,} ({data.get('pct', 0.0):.1f}%)" if tot > 0 else f"{att:,} tried"
            print(f"[recover:{st}] {cnt} | {rate:.1f}/s | found={data.get('found')!r} | alive={alive}", file=sys.stderr)
        print(json.dumps(data))
        return 0

    if args.stop:
        if not state_p.is_file():
            print(json.dumps({"error": f"State file not found: {state_p}"}), file=sys.stderr)
            return 2
        stop_p.write_text("stop", encoding="utf-8")
        deadline = time.monotonic() + 5.0
        data = _read_json_safe(state_p)
        while time.monotonic() < deadline:
            data = _read_json_safe(state_p)
            alive = _pid_is_alive(data.get("pid", 0))
            if not alive and int(data.get("pid", 0) or 0) > 0:
                break
            if data.get("status") not in ("starting", "running") and not alive:
                break
            time.sleep(0.05)
        data = _read_json_safe(state_p)
        alive = _pid_is_alive(data.get("pid", 0))
        data["alive"] = alive
        if data.get("status") in ("starting", "running") and not alive:
            data["status"] = "stopped"
        if not args.quiet:
            print(
                f"[recover] status={data.get('status')} | resume with --skip {data.get('resume_skip', data.get('attempts', 0))}",
                file=sys.stderr,
            )
        print(json.dumps(data))
        return 0

    if args.bg and not args._bg_worker:
        return _spawn_bg_recover(args, target_p, state_p, stop_p)

    bg_worker = bool(args._bg_worker)
    is_tty = (not bg_worker) and bool(getattr(sys.stderr, "isatty", lambda: False)())
    quiet = bool(args.quiet) or bg_worker
    skip_n = max(0, int(args.skip))

    def _write_bg_state(status: str, attempts: int, total: int, rate: float, elapsed: float, last_pw: str, found=None, error: str = ""):
        if not bg_worker:
            return
        pct = round(min(100.0, (attempts * 100.0) / total), 2) if total > 0 else 0.0
        eta = round((total - attempts) / rate, 1) if (total > 0 and rate > 0 and total > attempts) else None
        doc = {
            "status": status,
            "pid": os.getpid(),
            "target": str(target_p),
            "state_file": str(state_p),
            "priority": args.priority,
            "workers": max(1, int(args.workers)),
            "attempts": int(attempts),
            "total": int(total),
            "pct": pct,
            "rate": round(float(rate), 2),
            "elapsed": round(float(elapsed), 2),
            "eta": eta,
            "last_pw": str(last_pw or "")[:32],
            "found": found,
            "resume_skip": int(attempts),
            "error": error,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        try:
            _atomic_write_json(state_p, doc)
        except Exception:
            pass

    ctx = RecoveryEngine.inspect_target(target_p)
    if not ctx.get("ok"):
        _write_bg_state("error", skip_n, 0, 0.0, 0.0, "", error=ctx.get("error") or "Inspect failed")
        print(json.dumps(ctx), file=sys.stderr)
        return 2
    if not ctx.get("encrypted"):
        _write_bg_state("not_encrypted", 0, 0, 0.0, 0.0, "")
        print(json.dumps({"found": None, "attempts": 0, "encrypted": False}))
        return 0

    total_est = 0
    if args.mask:
        use_hint = ctx.get("hint", "") if (args.clue or RecoveryEngine._mask_has_word_token(args.mask)) else ""
        cand, total_est = RecoveryEngine.iter_mask_with_clues(
            args.mask,
            clues_text=args.clue,
            hint_text=use_hint,
            wordlist_path=args.wordlist or None,
        )
    elif args.wordlist:
        cand = RecoveryEngine.iter_wordlist(args.wordlist, mutate=False)
    else:
        cand = RecoveryEngine.iter_smart_clues(args.clue, hint_text=ctx.get("hint", ""), use_leet=True)

    cancel_ev = threading.Event()
    stop_watcher_done = threading.Event()
    state = {
        "interrupted": False,
        "last_line_len": 0,
        "last_non_tty": 0.0,
        "last_bg_write": 0.0,
        "attempts": skip_n,
        "wrote_inline": False,
        "rate": 0.0,
        "elapsed": 0.0,
        "last_pw": "",
    }

    if not quiet:
        hint_part = f" | hint={ctx['hint']}" if ctx.get("hint") else ""
        kdf_part = ctx.get("kdf_info") or "vault"
        print(
            f"[recover] {target_p.name} | {kdf_part}{hint_part} | workers={max(1, int(args.workers))} | priority={args.priority} | Press Ctrl+C to stop",
            file=sys.stderr,
            flush=True,
        )

    def progress_cb(attempts, total, rate, elapsed, last_pw):
        state["attempts"] = attempts
        state["rate"] = rate
        state["elapsed"] = elapsed
        state["last_pw"] = last_pw or ""
        now = time.monotonic()
        if bg_worker and (now - state["last_bg_write"] >= 0.4 or cancel_ev.is_set()):
            state["last_bg_write"] = now
            _write_bg_state("running", attempts, total, rate, elapsed, last_pw)
        if quiet:
            return
        if total > 0:
            pct = min(100.0, (attempts * 100.0) / total)
            eta_str = _fmt_dur((total - attempts) / rate) if rate > 0 and total > attempts else "00:00"
            count_part = f"{attempts:,}/{total:,} ({pct:5.1f}%)"
            eta_part = f" | ETA {eta_str}"
        else:
            count_part = f"{attempts:,} tried"
            eta_part = ""
        pw_preview = (last_pw or "").replace("\r", " ").replace("\n", " ")[:24]
        line = f"[recover] {count_part} | {rate:.1f}/s | {_fmt_dur(elapsed)}{eta_part} | trying: {pw_preview}"
        if is_tty:
            pad = max(0, state["last_line_len"] - len(line))
            sys.stderr.write("\r" + line + (" " * pad))
            sys.stderr.flush()
            state["last_line_len"] = len(line)
            state["wrote_inline"] = True
        else:
            if state["last_non_tty"] == 0.0 or (now - state["last_non_tty"]) >= 1.0:
                state["last_non_tty"] = now
                print(line, file=sys.stderr, flush=True)

    is_main = threading.current_thread() is threading.main_thread()
    prev_sigint = signal.getsignal(signal.SIGINT) if is_main else None

    def _on_sigint(signum, frame):
        if not state["interrupted"]:
            state["interrupted"] = True
            cancel_ev.set()
            if not quiet:
                prefix = "\n" if state["wrote_inline"] else ""
                state["wrote_inline"] = False
                state["last_line_len"] = 0
                sys.stderr.write(f"{prefix}[recover] Interrupt requested, stopping active checks (press Ctrl+C again to force)...\n")
                sys.stderr.flush()
        else:
            raise KeyboardInterrupt()

    if is_main:
        signal.signal(signal.SIGINT, _on_sigint)

    if bg_worker:
        _write_bg_state("running", skip_n, total_est, 0.0, 0.0, "")

        def _watch_stop():
            while not stop_watcher_done.wait(0.15):
                if stop_p.exists():
                    state["interrupted"] = True
                    cancel_ev.set()
                    break

        threading.Thread(target=_watch_stop, daemon=True).start()

    prev_prio = set_process_priority(args.priority)
    prev_cmode = disable_win_console_quickedit() if is_tty else None
    pw = None
    attempts = skip_n
    try:
        pw, attempts = RecoveryEngine.run_recovery(
            ctx["verifier"],
            cand,
            total_est=total_est,
            workers=args.workers,
            skip_count=skip_n,
            cancel_event=cancel_ev,
            progress_cb=progress_cb,
        )
    except KeyboardInterrupt:
        state["interrupted"] = True
        attempts = max(attempts, state["attempts"])
    except Exception as exc:
        _write_bg_state("error", state["attempts"], total_est, state["rate"], state["elapsed"], state["last_pw"], error=str(exc))
        raise
    finally:
        stop_watcher_done.set()
        restore_win_console_mode(prev_cmode)
        restore_process_priority(prev_prio)
        if bg_worker:
            stop_p.unlink(missing_ok=True)
        if is_main and prev_sigint is not None:
            signal.signal(signal.SIGINT, prev_sigint)

    if not quiet and state["wrote_inline"]:
        sys.stderr.write("\n")
        sys.stderr.flush()

    if pw is not None:
        _write_bg_state("found", attempts, total_est, state["rate"], state["elapsed"], pw, found=pw)
        print(json.dumps({"found": pw, "attempts": attempts}))
        return 0

    if state["interrupted"]:
        _write_bg_state("stopped", attempts, total_est, state["rate"], state["elapsed"], state["last_pw"], found=None)
        if not quiet:
            print(f"[recover] Stopped at {attempts} attempts (resume with --skip {attempts}).", file=sys.stderr, flush=True)
        print(json.dumps({"found": None, "attempts": attempts, "interrupted": True}))
        return 130

    _write_bg_state("not_found", attempts, total_est, state["rate"], state["elapsed"], state["last_pw"], found=None)
    print(json.dumps({"found": None, "attempts": attempts}))
    return 1


def _cmd_p2p_send(args) -> int:
    pin = _prompt_pw(args.pin, "P2P transfer PIN: ", env_var=None)
    sess = P2PSenderSession(
        [Path(x) for x in args.items],
        pin,
        relay_addr=args.relay,
        log_cb=lambda m: print(f"[p2p] {m}", file=sys.stderr, flush=True),
        public_ep=args.public,
        relay_auth=args.relay_auth,
        tls_ca=args.tls_ca,
    )
    ticket = sess.start(try_upnp=not getattr(args, "no_upnp", False))
    print(f"P2P Ticket:\n{ticket}\nPress Ctrl+C to stop...", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        sess.stop()
    return 0


def _cmd_p2p_recv(args) -> int:
    pin = _prompt_pw(args.pin, "P2P transfer PIN: ", env_var=None)
    saved, sas = p2p_receive_files(
        args.ticket,
        pin,
        Path(args.dest_dir),
        relay_auth=args.relay_auth,
        tls_ca=args.tls_ca,
    )
    print(json.dumps({"saved": [str(x) for x in saved], "sas": sas}))
    return 0


def _cmd_relay(args) -> int:
    srv = P2PRelayServer(
        host=args.host,
        port=args.port,
        auth_token=args.auth_token,
        tls_cert=args.tls_cert,
        tls_key=args.tls_key,
    )
    port = srv.start()
    print(f"AnemoVault P2P Relay listening on {args.host}:{port}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        srv.stop()
    return 0


def _cmd_stego_embed(args) -> int:
    out = embed_vault_into_file(args.vault, args.carrier, args.output, method=args.method)
    print(json.dumps({"method": args.method, "output": str(out)}))
    return 0


def _cmd_stego_extract(args) -> int:
    mode = extract_vault_from_carrier(args.carrier, args.output)
    res = {"mode": mode, "output": str(Path(args.output))}
    if args.strip_carrier:
        strip_vault_from_carrier(args.carrier, args.strip_carrier)
        res["clean_carrier"] = str(Path(args.strip_carrier))
    print(json.dumps(res))
    return 0


def run_cli(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    ns = parser.parse_args(args_list)
    try:
        return int(ns._fn(ns))
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except VaultError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
