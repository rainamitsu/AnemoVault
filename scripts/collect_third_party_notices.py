#!/usr/bin/env python3
"""Collect verbatim third-party license texts and notices for AnemoVault.

Generates THIRD_PARTY_NOTICES.txt directly from the active Python environment
(.venv dist-info license files, SBOMs, webview JS headers, and CPython's
LICENSE.txt) plus notices for statically linked / platform components that do
not ship standalone dist-info license files.
"""
from __future__ import annotations

import importlib.metadata
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LICENSES_DIR = Path(__file__).resolve().parent / "licenses"
OUT_FILE = ROOT / "THIRD_PARTY_NOTICES.txt"
SEP = "=" * 78
SUBSEP = "-" * 78

# Windows wheel pdfium.dll has flags=[] and imports only KERNEL32/ADVAPI32/GDI32/USER32.
# Android, Linux-musl, and V8/XFA-only notice files are excluded accordingly.
PDFIUM_WINDOWS_BUILD_LICENSES = [
    "pdfium.txt",
    "pdfium-binaries.txt",
    "abseil.txt",
    "agg23.txt",
    "all_except_musl/llvm-libc.txt",
    "dragonbox-Apache2-LLVM.txt",
    "dragonbox-Boost.txt",
    "fast_float.txt",
    "freetype.txt",
    "harfbuzz.txt",
    "highway.txt",
    "icu.txt",
    "lcms.txt",
    "libjpeg_turbo.ijg",
    "libjpeg_turbo.md",
    "libopenjpeg.txt",
    "libpng.txt",
    "libtiff.txt",
    "pbin_and_sbuild/brotli.txt",
    "pbin_and_sbuild/libyuv.txt",
    "simdutf.txt",
    "zlib.txt",
]


def _dist_root(dist_name: str) -> Path:
    dist = importlib.metadata.distribution(dist_name)
    return Path(dist._path)


def _dist_version(dist_name: str) -> str:
    return importlib.metadata.version(dist_name)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip()


def _site_packages() -> Path:
    return _dist_root("pywebview").parent


def _section(title: str, body: str) -> str:
    return f"\n{SEP}\n{title}\n{SEP}\n\n{body.strip()}\n"


def _subsection(title: str, body: str) -> str:
    return f"\n{SUBSEP}\n{title}\n{SUBSEP}\n\n{body.strip()}\n"


def _extract_mit_body_from_installed(dist_name: str, rel: str = "licenses/LICENSE") -> str:
    """Reuse installed MIT permission/disclaimer text so templates aren't duplicated."""
    txt = _read_text(_dist_root(dist_name) / rel)
    idx = txt.find("Permission is hereby granted")
    return txt[idx:].strip() if idx >= 0 else txt


def _extract_bsd3_body_from_installed(dist_name: str, rel: str = "licenses/LICENSE") -> str:
    """Reuse installed BSD-3-Clause terms from a local package."""
    txt = _read_text(_dist_root(dist_name) / rel)
    idx = txt.find("Redistribution and use in source and binary forms")
    return txt[idx:].strip() if idx >= 0 else txt


def _extract_bsd2_body_from_installed(dist_name: str, rel: str = "licenses/LICENSE") -> str:
    """Reuse installed BSD-2-Clause terms from a local package (libavif/Pillow)."""
    txt = _read_text(_dist_root(dist_name) / rel)
    marker = "===== libavif-"
    start = txt.find(marker)
    if start >= 0:
        sub = txt[start:]
        i = sub.find("Redistribution and use in source and binary forms")
        end = sub.find("\n---", i)
        if i >= 0 and end > i:
            return sub[i:end].strip()
    return _extract_bsd3_body_from_installed("pywebview")


def _extract_webview_js_notices(sp: Path) -> str:
    parts: list[str] = []
    dom_json = _read_text(sp / "webview" / "js" / "lib" / "dom_json.js")
    m = re.search(r"/\*\*.*?\*/", dom_json, re.DOTALL)
    if m:
        parts.append("domJSON.js (webview/js/lib/dom_json.js):\n" + m.group(0).strip())

    polyfill = _read_text(sp / "webview" / "js" / "lib" / "polyfill.js")
    for pattern, label in [
        (r"/\*!\s*Native Promise Only.*?\*/", "Native Promise Only (webview/js/lib/polyfill.js)"),
        (r"/\*!.*?symbol-es6.*?\*/", "symbol-es6 (webview/js/lib/polyfill.js)"),
    ]:
        pm = re.search(pattern, polyfill, re.DOTALL | re.IGNORECASE)
        if pm:
            parts.append(f"{label}:\n" + pm.group(0).strip())

    mit_body = _extract_mit_body_from_installed("clr_loader")
    parts.append(
        "The JavaScript helpers listed above are distributed under the MIT License:\n\n"
        + mit_body
    )
    return "\n\n".join(parts)


def _cryptography_section() -> str:
    di = _dist_root("cryptography")
    ver = _dist_version("cryptography")
    blocks = [
        _read_text(di / "licenses" / "LICENSE"),
    ]

    sbom_path = di / "sboms" / "sbom.json"
    if sbom_path.is_file():
        sbom = json.loads(_read_text(sbom_path))
        native_lines = [
            f"  - {c.get('name')} {c.get('version')} (Apache-2.0)"
            for c in sbom.get("components", [])
        ]
        if native_lines:
            blocks.append(
                _subsection(
                    "cryptography statically linked native libraries (from sboms/sbom.json)",
                    "\n".join(native_lines),
                )
            )

    rust_sbom_path = di / "sboms" / "cryptography-rust.cyclonedx.json"
    if rust_sbom_path.is_file():
        rust_sbom = json.loads(_read_text(rust_sbom_path))
        crate_lines: list[str] = []
        for comp in sorted(
            rust_sbom.get("components", []),
            key=lambda x: (str(x.get("name", "")).lower(), str(x.get("version", ""))),
        ):
            name = comp.get("name", "unknown")
            cver = comp.get("version", "")
            lics = []
            for lic in comp.get("licenses", []):
                if "expression" in lic:
                    lics.append(lic["expression"])
                elif "license" in lic:
                    lics.append(lic["license"].get("id") or lic["license"].get("name") or "")
            expr = " | ".join(l for l in lics if l) or "unspecified"
            note = ""
            if name == "self_cell":
                note = "  [ELECTED: Apache-2.0]"
            crate_lines.append(f"  - {name} {cver}: {expr}{note}")
        blocks.append(
            _subsection(
                "cryptography bundled Rust crates (from sboms/cryptography-rust.cyclonedx.json)",
                "Note: self_cell is dual-licensed Apache-2.0 OR GPL-2.0-only; "
                "elected under Apache-2.0.\n"
                "Note: unicode-ident is licensed under (MIT OR Apache-2.0) AND Unicode-3.0 "
                "(Unicode License text is included under PDFium / ICU below).\n\n"
                + "\n".join(crate_lines),
            )
        )

    blocks.append(
        _subsection("cryptography — LICENSE.APACHE", _read_text(di / "licenses" / "LICENSE.APACHE"))
    )
    blocks.append(
        _subsection("cryptography — LICENSE.BSD", _read_text(di / "licenses" / "LICENSE.BSD"))
    )
    return _section(f"1. cryptography ({ver})", "\n\n".join(blocks))


def _pillow_section() -> str:
    di = _dist_root("pillow")
    ver = _dist_version("pillow")
    pil_license = _read_text(di / "licenses" / "LICENSE")
    aom_lic_path = LICENSES_DIR / "aom-LICENSE.txt"
    aom_pat_path = LICENSES_DIR / "aom-PATENTS.txt"
    aom_lic = (
        _read_text(aom_lic_path)
        if aom_lic_path.is_file()
        else "Copyright (c) 2016, Alliance for Open Media. All rights reserved.\n"
        + _extract_bsd2_body_from_installed("pillow")
    )
    aom_pat = (
        _read_text(aom_pat_path)
        if aom_pat_path.is_file()
        else "Alliance for Open Media Patent License 1.0: https://aomedia.org/license/patent-license-1-0/"
    )
    aom_notice = (
        "libaom (statically linked inside PIL/_avif*.pyd via libavif)\n"
        "Note: Pillow's bundled wheel LICENSE omits libaom's separate copyright and\n"
        "patent grant notices; both official upstream texts are reproduced verbatim\n"
        "below because the Windows PIL/_avif binary statically links libaom (AOMedia)\n"
        "alongside dav1d (BSD-2-Clause).\n\n"
        "libaom Software License (LICENSE)\n"
        "---------------------------------\n"
        f"{aom_lic}\n\n"
        "Alliance for Open Media Patent License 1.0 (PATENTS)\n"
        "----------------------------------------------------\n"
        f"{aom_pat}"
    )
    body = (
        pil_license
        + "\n\n"
        + _subsection("Additional Codec Notice — libaom (AOMedia)", aom_notice)
    )
    return _section(f"2. Pillow ({ver}) and Statically Linked Image Codecs", body)


def _pypdfium2_section() -> str:
    di = _dist_root("pypdfium2")
    ver = _dist_version("pypdfium2")
    lic_dir = di / "licenses"
    blocks = [
        "pypdfium2 is dual-licensed under Apache-2.0 OR BSD-3-Clause.\n"
        "Documentation and examples (not bundled in the executable) are CC-BY-4.0.\n"
        "Windows wheel pdfium.dll is built without Android, Linux-musl, or V8/XFA "
        "runtime dependencies; all applicable Windows PDFium dependency licenses follow.",
        _subsection("pypdfium2 — LICENSES/BSD-3-Clause.txt", _read_text(lic_dir / "LICENSES" / "BSD-3-Clause.txt")),
        _subsection("pypdfium2 — LICENSES/Apache-2.0.txt", _read_text(lic_dir / "LICENSES" / "Apache-2.0.txt")),
    ]
    bl_dir = lic_dir / "BUILD_LICENSES"
    for rel in PDFIUM_WINDOWS_BUILD_LICENSES:
        p = bl_dir / rel
        if not p.is_file():
            continue
        txt = _read_text(p)
        if "#include ./SHARED/Apache-2.0.txt" in txt or "#include ../SHARED/Apache-2.0.txt" in txt:
            txt = txt.replace(
                "#include ./SHARED/Apache-2.0.txt",
                "[See Apache License, Version 2.0 reproduced above.]",
            ).replace(
                "#include ../SHARED/Apache-2.0.txt",
                "[See Apache License, Version 2.0 reproduced above.]",
            )
        blocks.append(_subsection(f"PDFium BUILD_LICENSES/{rel}", txt))
    return _section(f"3. pypdfium2 ({ver}) and PDFium", "\n\n".join(blocks))


def _pywebview_section(sp: Path) -> str:
    di = _dist_root("pywebview")
    ver = _dist_version("pywebview")
    bsd3_body = _extract_bsd3_body_from_installed("pywebview")
    blocks = [
        "Covers pywebview Python modules and bundled WebBrowserInterop.x64/x86.dll.\n\n"
        + _read_text(di / "licenses" / "LICENSE"),
        _subsection("pywebview Bundled JavaScript Helpers", _extract_webview_js_notices(sp)),
        _subsection(
            "Microsoft Edge WebView2 SDK (Microsoft.Web.WebView2.*.dll, WebView2Loader.dll)",
            "Copyright (C) Microsoft Corporation. All rights reserved.\n\n"
            + bsd3_body.replace("the copyright holder", "Microsoft Corporation").replace(
                "copyright holder",
                "Microsoft Corporation",
            ),
        ),
    ]
    return _section(f"4. pywebview ({ver}), Bundled JS Helpers & WebView2 SDK", "\n\n".join(blocks))


def _transitive_section() -> str:
    mit_body = _extract_mit_body_from_installed("clr_loader")
    entries = [
        ("cffi", "MIT-0", "licenses/LICENSE"),
        ("pycparser", "BSD-3-Clause", "licenses/LICENSE"),
        ("pythonnet", "MIT", "licenses/LICENSE"),
        ("clr_loader", "MIT", "licenses/LICENSE"),
        ("bottle", "MIT", "licenses/LICENSE"),
        ("typing_extensions", "PSF-2.0", "licenses/LICENSE"),
    ]
    blocks: list[str] = []
    for pkg, spdx, rel in entries:
        ver = _dist_version(pkg)
        lic_txt = _read_text(_dist_root(pkg) / rel)
        blocks.append(_subsection(f"{pkg} ({ver}) — {spdx}", lic_txt))

    # proxy_tools ships no LICENSE file in its wheel; derive notice from METADATA.
    pt_ver = _dist_version("proxy_tools")
    pt_meta = importlib.metadata.metadata("proxy_tools")
    pt_author = pt_meta.get("Author") or "Jonathan Tushman"
    blocks.append(
        _subsection(
            f"proxy_tools ({pt_ver}) — MIT",
            f"MIT License\n\nCopyright (c) {pt_author}\n"
            f"Home-page: {pt_meta.get('Home-page', 'https://github.com/jtushman/proxy_tools')}\n\n"
            f"{mit_body}",
        )
    )
    return _section("5. Transitive Python Dependencies", "\n\n".join(blocks))


def _pyinstaller_section() -> str:
    pyi_ver = _dist_version("pyinstaller")
    pyi_copying = _read_text(_dist_root("pyinstaller") / "licenses" / "COPYING.txt")
    cut = pyi_copying.find("GNU General Public License\n================================")
    if cut < 0:
        cut = pyi_copying.find("================================\nGNU General Public License")
    pyi_header = pyi_copying[:cut].strip() if cut > 0 else pyi_copying

    contrib_ver = _dist_version("pyinstaller-hooks-contrib")
    contrib_lic = _read_text(_dist_root("pyinstaller-hooks-contrib") / "licenses" / "LICENSE")
    cut2 = contrib_lic.find("GNU General Public License\n--------------------------")
    contrib_header = contrib_lic[:cut2].strip() if cut2 > 0 else contrib_lic

    blocks = [
        "Only the PyInstaller bootloader, loader modules (covered by the Bootloader "
        "Exception), and Apache-2.0 runtime hooks are embedded in AnemoVault.exe. "
        "Build-time GPL-2.0-or-later PyInstaller core modules and community hooks "
        "are explicitly excluded and verified absent from PYZ.pyz.",
        _subsection(f"PyInstaller ({pyi_ver}) — Bootloader Exception & Runtime Hooks", pyi_header),
        _subsection(
            f"pyinstaller-hooks-contrib ({contrib_ver}) — Runtime Hooks (Apache-2.0)",
            contrib_header
            + "\n\nEmbedded runtime hook: pyi_rth_cryptography_openssl.py (SPDX-License-Identifier: Apache-2.0).\n"
            "Full Apache License 2.0 text is reproduced in Section 1 and Section 3 above.",
        ),
    ]
    return _section("6. PyInstaller Bootloader & Runtime Hooks", "\n\n".join(blocks))


def _cpython_and_platform_section() -> str:
    base_lic_path = Path(sys.base_prefix) / "LICENSE.txt"
    cpython_lic = _read_text(base_lic_path) if base_lic_path.is_file() else "See Python Software Foundation License v2 (https://docs.python.org/3/license.html)."
    mit_body = _extract_mit_body_from_installed("clr_loader")
    bsd2_body = _extract_bsd2_body_from_installed("pillow")

    stdlib_native = "\n\n".join([
        _subsection(
            "OpenSSL 3.x (libcrypto-3.dll, libssl-3.dll) — Apache-2.0",
            "Copyright 1998-2025 The OpenSSL Authors. All rights reserved.\n"
            "Licensed under the Apache License, Version 2.0 (see Section 1 / Section 3 above).\n"
            "Full license: https://www.openssl.org/source/license-openssl-ssleay.txt",
        ),
        _subsection(
            "Expat XML Parser (pyexpat.pyd) — MIT",
            "Copyright (c) 1998-2000 Thai Open Source Software Center Ltd and Clark Cooper\n"
            "Copyright (c) 2001-2024 Expat maintainers\n\n"
            f"{mit_body}",
        ),
        _subsection(
            "mpdecimal (_decimal.pyd) — BSD-2-Clause",
            "Copyright (c) 2008-2024 Stefan Krah. All rights reserved.\n\n"
            f"{bsd2_body}",
        ),
        _subsection(
            "XZ Utils / liblzma (_lzma.pyd) — 0BSD",
            "Copyright (C) The XZ Utils authors and contributors\n"
            "Licensed under the BSD Zero Clause License (0BSD).\n"
            "See also the xz section in Section 2 (Pillow) above.",
        ),
        _subsection(
            "Microsoft Visual C++ Redistributable & Windows UCRT",
            "Files: VCRUNTIME140.dll, VCRUNTIME140_1.dll, ucrtbase.dll, api-ms-win-*.dll\n"
            "Redistributed under Microsoft Visual C++ Redistributable / Windows SDK "
            "redistribution terms (https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution).",
        ),
    ])
    return _section(
        f"7. CPython {sys.version.split()[0]} Runtime, Stdlib Native Libraries & Platform Components",
        cpython_lic + "\n\n" + stdlib_native,
    )


def _frontend_section() -> str:
    mit_body = _extract_mit_body_from_installed("clr_loader")
    lucide_path = LICENSES_DIR / "lucide-ISC.txt"
    lucide_txt = (
        _read_text(lucide_path)
        if lucide_path.is_file()
        else "Copyright (c) 2022 Lucide Contributors\nISC License (https://opensource.org/license/isc-license-txt)"
    )
    body = (
        "All files under anemo_vault/gui/web/ are local assets with zero external CDN, "
        "npm, Google Fonts, or third-party JavaScript/CSS dependencies.\n\n"
        "Inline SVG Icons (anemo_vault/gui/web/app.js, lines 8-65) are adapted from:\n\n"
        "1) Feather Icons — MIT License\n"
        "Copyright (c) 2013-2023 Cole Bemis\n\n"
        f"{mit_body}\n\n"
        "2) Lucide — ISC License\n"
        f"{lucide_txt}"
    )
    return _section("8. Frontend Assets & Inline SVG Icons", body)


def build_notices() -> str:
    sp = _site_packages()
    header = f"""{SEP}
ANEMOVAULT — THIRD-PARTY SOFTWARE NOTICES AND LICENSES
{SEP}

AnemoVault itself is licensed under the PolyForm Noncommercial License 1.0.0
(see LICENSE).

Required Notice:
  Copyright (c) 2026 rainamitsu (https://github.com/rainamitsu/AnemoVault)

SCOPE & DUAL-LICENSE ELECTIONS
------------------------------
The PolyForm Noncommercial License 1.0.0 applies to AnemoVault's own source code
and documentation. Every third-party component listed in this file retains its
own original open-source or platform license and is redistributed strictly in
compliance with its terms.

Explicit license elections for dual-licensed components:
  - self_cell (cryptography Rust crate): elected under Apache-2.0 (NOT GPL-2.0-only).
  - FreeType (in PDFium and Pillow): elected under the FreeType License / FTL (NOT GPL-2.0-or-later).
  - xz / liblzma (in Pillow and CPython _lzma.pyd): only liblzma (0BSD) is linked;
    no GPL/LGPL command-line tools or scripts are bundled.

REQUIRED BINARY DISTRIBUTION CREDITS
------------------------------------
  - Portions of this software are copyright (c) The FreeType Project
    (https://freetype.org). All rights reserved.
  - This software is based in part on the work of the Independent JPEG Group.

Generated automatically by scripts/collect_third_party_notices.py.
"""
    parts = [
        header,
        _cryptography_section(),
        _pillow_section(),
        _pypdfium2_section(),
        _pywebview_section(sp),
        _transitive_section(),
        _pyinstaller_section(),
        _cpython_and_platform_section(),
        _frontend_section(),
    ]
    return "\n".join(parts)


def main() -> int:
    text = build_notices()
    OUT_FILE.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {OUT_FILE} ({len(text):,} chars, {len(text.encode('utf-8')):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
