"""Unified CLI, Selftest, Context-Menu, and Desktop GUI entrypoint for AnemoVault."""
from __future__ import annotations

import ctypes
import sys
import time

from .cli import _parse_cli_args, run_cli
from .config import _suppress_console_if_standalone
from .os_integration import IPCManager

_CLI_SUBCOMMANDS = frozenset({
    "selftest", "licenses", "gui", "create", "info", "list", "add", "extract", "verify", "passwd", "repair",
    "recover", "p2p-send", "p2p-recv", "relay",
    "stego-embed", "stego-extract", "-h", "--help", "-V", "--version",
})


def _win32_leader_k32():
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.CloseHandle.restype = ctypes.c_int
    return k32


def _acquire_leader_mutex():
    if not sys.platform.startswith("win"):
        return None, True
    try:
        k32 = _win32_leader_k32()
        ctypes.set_last_error(0)
        h = k32.CreateMutexW(None, False, "Local\\AnemoVault_Primary_Leader")
        err = ctypes.get_last_error()
        return h, (bool(h) and err != 183)
    except Exception:
        return None, True


def main(argv: list[str] | None = None):
    args = list(sys.argv[1:] if argv is None else argv)

    # 1) Headless CLI subcommands (`cli ...` or direct subcommand)
    if args and args[0] == "cli":
        sys.exit(run_cli(args[1:]))
    if args and args[0] in _CLI_SUBCOMMANDS:
        sys.exit(run_cli(args))

    # 2) Legacy flags (`--selftest`, `--ctx-*`, bare file paths) or GUI
    _suppress_console_if_standalone()
    software_render = any(a in ("--software-render", "--no-gpu") for a in args)
    debug_gui = "--debug-gui" in args
    browser_mode = "--browser-mode" in args
    action, paths = _parse_cli_args(args)
    if action == "selftest":
        from .selftest import run_selftest
        sys.exit(run_selftest())

    if action and paths:
        if IPCManager.try_send_to_existing(action, paths):
            return
        leader_h, is_leader = _acquire_leader_mutex()
        if not is_leader:
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                if IPCManager.try_send_to_existing(action, paths):
                    return
                time.sleep(0.05)
    else:
        leader_h, _is_leader = _acquire_leader_mutex()

    from .gui.app import App
    app = App(
        initial_action=action,
        initial_paths=paths,
        software_render=software_render,
        debug_gui=debug_gui,
        browser_mode=browser_mode,
    )
    try:
        app.run()
    finally:
        if leader_h is not None and sys.platform.startswith("win"):
            try:
                _win32_leader_k32().CloseHandle(leader_h)
            except Exception:
                pass


if __name__ == "__main__":
    main()
