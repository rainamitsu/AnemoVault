#!/usr/bin/env python3
"""Standalone converter from legacy `.vault` extension to AnemoVault's `.avlt` extension.

Verifies AnemoVault AVLT4 magic/trailer bytes (`AVLT4\\x00\\x00\\x00` / `AVLTEND4`)
and performs a fast, lossless rename without requiring the vault password.
Zero external dependencies are required.

Examples:
    python scripts/convert_vault_to_avlt.py my_secret.vault
    python scripts/convert_vault_to_avlt.py -r --dry-run D:\\Vaults
    python scripts/convert_vault_to_avlt.py --copy --update-settings D:\\Vaults
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

MAGIC_V4 = b"AVLT4\x00\x00\x00"
TRAILER_V4 = b"AVLTEND4"
MIN_V4_SIZE = 2048 + 16


def detect_anemovault_format(path: Path) -> str | None:
    """Return 'avlt4' or None if the file is not a valid standalone AnemoVault AVLT4 file."""
    p = Path(path)
    if not p.is_file():
        return None
    try:
        size = p.stat().st_size
        if size < MIN_V4_SIZE:
            return None
        with p.open("rb") as f:
            head = f.read(8)
            f.seek(-8, os.SEEK_END)
            tail = f.read(8)
    except OSError:
        return None
    if head == MAGIC_V4 and tail == TRAILER_V4:
        return "avlt4"
    return None


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def collect_targets(paths: list[str | Path], recursive: bool = False) -> list[Path]:
    """Expand files and directories into a deduplicated sorted list of `.vault` paths."""
    found: dict[str, Path] = {}
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            found[os.path.normcase(str(p.resolve()))] = p
        elif p.is_dir():
            it = p.rglob("*") if recursive else p.iterdir()
            for child in it:
                if child.is_file() and child.suffix.lower() == ".vault":
                    found[os.path.normcase(str(child.resolve()))] = child
        else:
            print(f"[WARN] Path not found: {p}", file=sys.stderr)
    return sorted(found.values(), key=lambda x: str(x).lower())


def _default_settings_candidates() -> list[Path]:
    cands: list[Path] = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        cands.append(Path(local) / "AnemoVault" / "anemo_vault_settings.json")
    appdata = os.environ.get("APPDATA")
    if appdata:
        cands.append(Path(appdata) / "AnemoVault" / "anemo_vault_settings.json")
    cands.append(Path.home() / ".anemo_vault_settings.json")
    return cands


def _update_settings_paths(mapping: dict[str, str], settings_path: Path | None = None, dry_run: bool = False) -> int:
    if not mapping:
        return 0
    norm_map = {os.path.normcase(str(Path(k).resolve())): str(Path(v).resolve()) for k, v in mapping.items()}
    targets = [settings_path] if settings_path is not None else [p for p in _default_settings_candidates() if p.is_file()]
    updated_total = 0
    for sp in targets:
        if sp is None or not sp.is_file():
            continue
        try:
            data = json.loads(sp.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[WARN] Could not read settings {sp}: {exc}", file=sys.stderr)
            continue
        changed = False

        recent = data.get("recent")
        if isinstance(recent, list):
            new_recent = []
            for item in recent:
                if isinstance(item, str):
                    key = os.path.normcase(str(Path(item).resolve())) if item else ""
                    if key in norm_map:
                        new_recent.append(norm_map[key])
                        updated_total += 1
                        changed = True
                        continue
                new_recent.append(item)
            data["recent"] = new_recent

        managed = data.get("managed_vaults")
        if isinstance(managed, list):
            for entry in managed:
                if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                    key = os.path.normcase(str(Path(entry["path"]).resolve()))
                    if key in norm_map:
                        entry["path"] = norm_map[key]
                        updated_total += 1
                        changed = True

        if changed:
            if dry_run:
                print(f"[DRY-RUN] Would update {updated_total} path reference(s) in {sp}")
            else:
                tmp = sp.with_suffix(sp.suffix + ".tmp")
                tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                os.replace(tmp, sp)
                print(f"[SETTINGS] Updated {sp}")
    return updated_total


def convert_file(
    src: Path,
    *,
    copy: bool = False,
    dry_run: bool = False,
    overwrite: bool = False,
    force: bool = False,
) -> dict:
    """Convert a single AVLT4 `.vault` file to `.avlt` and return a structured result dict."""
    src_p = Path(src)
    if not src_p.is_file():
        return {"status": "error", "src": str(src_p), "error": "File not found"}
    if src_p.suffix.lower() != ".vault":
        return {"status": "skipped", "src": str(src_p), "reason": "Not a .vault file"}

    fmt = detect_anemovault_format(src_p)
    if fmt is None and not force:
        return {
            "status": "skipped",
            "src": str(src_p),
            "reason": "Unrecognized format (not AVLT4); use --force to rename anyway",
        }

    dst_p = src_p.with_suffix(".avlt")
    if dst_p.exists() and not overwrite:
        return {
            "status": "skipped",
            "src": str(src_p),
            "dst": str(dst_p),
            "reason": "Destination .avlt already exists (use --overwrite to replace)",
        }

    if dry_run:
        return {
            "status": "dry-run",
            "action": "copy" if copy else "rename",
            "format": fmt or "unknown",
            "src": str(src_p),
            "dst": str(dst_p),
        }

    if copy:
        src_hash = _sha256_file(src_p)
        fd, tmp_name = tempfile.mkstemp(prefix=".avlt_conv_", suffix=".tmp", dir=str(dst_p.parent))
        os.close(fd)
        tmp_p = Path(tmp_name)
        try:
            shutil.copy2(src_p, tmp_p)
            tmp_hash = _sha256_file(tmp_p)
            if tmp_hash != src_hash:
                raise IOError("SHA-256 verification failed after copying")
            os.replace(tmp_p, dst_p)
        except Exception as exc:
            tmp_p.unlink(missing_ok=True)
            return {"status": "error", "src": str(src_p), "error": str(exc)}
        return {
            "status": "ok",
            "action": "copy",
            "format": fmt or "unknown",
            "src": str(src_p),
            "dst": str(dst_p),
            "sha256": src_hash,
        }

    try:
        os.replace(src_p, dst_p)
    except OSError as exc:
        return {"status": "error", "src": str(src_p), "error": str(exc)}
    return {
        "status": "ok",
        "action": "rename",
        "format": fmt or "unknown",
        "src": str(src_p),
        "dst": str(dst_p),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert legacy AnemoVault AVLT4 .vault files to the .avlt extension."
    )
    parser.add_argument("paths", nargs="+", help="One or more .vault files or directories.")
    parser.add_argument("-r", "--recursive", action="store_true", help="Recursively search directories for .vault files.")
    parser.add_argument("--copy", action="store_true", help="Copy to .avlt (with SHA-256 check) instead of renaming.")
    parser.add_argument("--dry-run", action="store_true", help="Show planned changes without modifying files.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing .avlt files if present.")
    parser.add_argument("--force", action="store_true", help="Convert .vault files even if magic bytes do not match AVLT4.")
    parser.add_argument("--update-settings", action="store_true", help="Also rewrite converted paths in AnemoVault settings.json.")
    parser.add_argument("--settings-file", default=None, help="Custom path to anemo_vault_settings.json for --update-settings.")
    args = parser.parse_args(argv)

    targets = collect_targets(args.paths, recursive=args.recursive)
    if not targets:
        print("No .vault files found.")
        return 0

    mapping: dict[str, str] = {}
    ok_cnt = 0
    skip_cnt = 0
    err_cnt = 0

    for src in targets:
        res = convert_file(
            src,
            copy=args.copy,
            dry_run=args.dry_run,
            overwrite=args.overwrite,
            force=args.force,
        )
        st = res["status"]
        if st == "ok":
            ok_cnt += 1
            extra = f" sha256={res['sha256'][:12]}..." if "sha256" in res else ""
            print(f"[OK:{res['action']}:{res['format']}] {res['src']} -> {res['dst']}{extra}")
            mapping[res["src"]] = res["dst"]
        elif st == "dry-run":
            ok_cnt += 1
            print(f"[DRY-RUN:{res['action']}:{res['format']}] {res['src']} -> {res['dst']}")
            mapping[res["src"]] = res["dst"]
        elif st == "skipped":
            skip_cnt += 1
            print(f"[SKIP] {res['src']} ({res['reason']})")
        else:
            err_cnt += 1
            print(f"[ERROR] {res['src']}: {res['error']}", file=sys.stderr)

    if args.update_settings and mapping:
        sp = Path(args.settings_file) if args.settings_file else None
        _update_settings_paths(mapping, settings_path=sp, dry_run=args.dry_run)

    print(f"Summary: converted={ok_cnt}, skipped={skip_cnt}, errors={err_cnt}")
    return 1 if err_cnt else 0


if __name__ == "__main__":
    raise SystemExit(main())
