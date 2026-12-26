#!/usr/bin/env python3
"""PyInstaller build & optional Windows Authenticode signing helper for AnemoVault."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def _verify_pyz_clean(root: Path, name: str) -> None:
    """Fail the build if non-loader GPL-2.0-or-later PyInstaller modules leaked into PYZ."""
    toc = root / "build" / name / "PYZ-00.toc"
    if toc.is_file():
        txt = toc.read_text(encoding="utf-8", errors="ignore")
        bad = [
            line.strip()
            for line in txt.splitlines()
            if "'PyInstaller." in line and "'PyInstaller.loader" not in line
        ]
        if bad:
            raise RuntimeError(
                f"License compliance check failed: {len(bad)} PyInstaller core module(s) "
                f"leaked into {toc}: {bad[:3]}"
            )

    exe_path = root / "dist" / f"{name}.exe"
    if exe_path.is_file():
        from PyInstaller.archive.readers import CArchiveReader

        c = CArchiveReader(str(exe_path))
        required_docs = ("LICENSE", "THIRD_PARTY_LICENSES.md", "THIRD_PARTY_NOTICES.txt")
        missing = [doc for doc in required_docs if doc not in c.toc]
        if missing:
            raise RuntimeError(
                f"License compliance check failed: missing bundled doc(s) in {exe_path}: {missing}"
            )
        if "PYZ.pyz" in c.toc:
            pyz = c.open_embedded_archive("PYZ.pyz")
            bad_mods = [
                mod
                for mod in pyz.toc
                if (mod.startswith("PyInstaller") and not mod.startswith("PyInstaller.loader"))
                or "__pyinstaller" in mod
            ]
            if bad_mods:
                raise RuntimeError(
                    f"License compliance check failed: forbidden module(s) inside {exe_path} PYZ.pyz: {bad_mods[:5]}"
                )


def main() -> int:
    ap = argparse.ArgumentParser(description="Build standalone AnemoVault executable via PyInstaller.")
    ap.add_argument("--name", default="AnemoVault")
    ap.add_argument("--onefile", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--windowed", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--sign-pfx", default=os.environ.get("AV_SIGN_PFX", ""))
    ap.add_argument("--sign-pass", default=os.environ.get("AV_SIGN_PASS", ""))
    ap.add_argument("--sign-sha1", default=os.environ.get("AV_SIGN_SHA1", ""),
                    help="Certificate SHA-1 thumbprint from Windows cert store (avoids CLI /p password)")
    ap.add_argument("--timestamp-url", default="https://timestamp.digicert.com")
    args = ap.parse_args()

    root = Path(__file__).resolve().parent.parent
    entry = root / "run.py"
    if not entry.is_file():
        print(f"Entry script not found: {entry}", file=sys.stderr)
        return 1

    collector = root / "scripts" / "collect_third_party_notices.py"
    if collector.is_file():
        print("Collecting third-party notices:", collector)
        subprocess.run([sys.executable, str(collector)], cwd=root, check=True)

    cmd = [sys.executable, "-m", "PyInstaller"]
    spec_file = root / "AnemoVault.spec"
    if args.name == "AnemoVault" and args.onefile and args.windowed and spec_file.is_file():
        cmd += ["--noconfirm", "--clean", str(spec_file)]
    else:
        sep = os.pathsep
        cmd += [
            "--noconfirm",
            "--clean",
            f"--name={args.name}",
            f"--icon={root / 'anemo_vault' / 'gui' / 'web' / 'anemovault.ico'}",
            "--collect-all=anemo_vault",
            "--collect-all=webview",
            f"--add-data={root / 'LICENSE'}{sep}.",
            f"--add-data={root / 'THIRD_PARTY_LICENSES.md'}{sep}.",
            f"--add-data={root / 'THIRD_PARTY_NOTICES.txt'}{sep}.",
            "--exclude-module=tkinter",
            "--exclude-module=_tkinter",
            "--exclude-module=tkinterdnd2",
            "--exclude-module=pygame",
            "--exclude-module=imageio_ffmpeg",
            "--exclude-module=py7zr",
            "--exclude-module=numpy",
            "--exclude-module=PyInstaller",
            "--exclude-module=webview.__pyinstaller",
            "--exclude-module=altgraph",
            "--exclude-module=pefile",
            "--exclude-module=ordlookup",
            "--exclude-module=win32ctypes",
            "--exclude-module=jinja2",
            "--exclude-module=markupsafe",
            "--exclude-module=setuptools",
            "--exclude-module=wheel",
            "--exclude-module=packaging",
            "--exclude-module=importlib_metadata",
            "--exclude-module=zipp",
        ]
        if args.onefile:
            cmd.append("--onefile")
        if args.windowed:
            cmd.append("--windowed")
        cmd.append(str(entry))

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=root, check=True)
    _verify_pyz_clean(root, args.name)

    exe_path = root / "dist" / f"{args.name}.exe"
    if (args.sign_sha1 or args.sign_pfx) and sys.platform.startswith("win") and exe_path.is_file():
        signtool = shutil.which("signtool")
        if not signtool:
            print("Warning: signtool.exe not found in PATH; skipping Authenticode signing.", file=sys.stderr)
        else:
            scmd = [signtool, "sign", "/fd", "SHA256"]
            if args.sign_sha1:
                scmd += ["/sha1", args.sign_sha1]
            else:
                scmd += ["/f", args.sign_pfx]
                if args.sign_pass:
                    scmd += ["/p", args.sign_pass]
            scmd += ["/tr", args.timestamp_url, "/td", "SHA256", str(exe_path)]
            masked_scmd = list(scmd)
            for idx, tok in enumerate(masked_scmd):
                if tok == "/p" and idx + 1 < len(masked_scmd):
                    masked_scmd[idx + 1] = "***"
            print("Signing:", " ".join(masked_scmd))
            subprocess.run(scmd, cwd=root, check=True)

    print("Build finished:", exe_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
