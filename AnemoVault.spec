# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

if SPECPATH not in sys.path:
    sys.path.insert(0, SPECPATH)

datas = []
binaries = []
hiddenimports = []

# Collect AnemoVault package resources
tmp_av = collect_all('anemo_vault')
datas += tmp_av[0]
binaries += tmp_av[1]
hiddenimports += tmp_av[2]

# Collect pywebview while explicitly stripping its PyInstaller hook (which would
# otherwise pull GPL-2.0-or-later PyInstaller core modules into PYZ-00.pyz)
# and unused Android JAR assets.
tmp_wv = collect_all('webview')
for src_p, dst_p in tmp_wv[0]:
    s = str(src_p).replace('\\', '/').lower()
    if '__pyinstaller' in s or s.endswith('pywebview-android.jar'):
        continue
    datas.append((src_p, dst_p))
for src_p, dst_p in tmp_wv[1]:
    s = str(src_p).replace('\\', '/').lower()
    if '__pyinstaller' in s:
        continue
    binaries.append((src_p, dst_p))
for mod in tmp_wv[2]:
    if '__pyinstaller' in mod or mod.startswith('PyInstaller'):
        continue
    hiddenimports.append(mod)

_web_dir = Path(SPECPATH) / 'anemo_vault' / 'gui' / 'web'
if _web_dir.is_dir() and not any('gui' in str(d[1]) and 'web' in str(d[1]) for d in datas):
    datas.append((str(_web_dir), 'anemo_vault/gui/web'))

# Bundle project license and third-party notices into the distributed executable
for _doc in ('LICENSE', 'THIRD_PARTY_LICENSES.md', 'THIRD_PARTY_NOTICES.txt'):
    _doc_path = Path(SPECPATH) / _doc
    if _doc_path.is_file():
        datas.append((str(_doc_path), '.'))

# Bundle read-only UnRAR.exe (RARLAB UnRAR Freeware License: extraction/reading only)
# and optional Public Domain LZMA SDK 7zr.exe when available at build time.
import os as _os
_unrar_candidates = [Path(SPECPATH) / 'anemo_vault' / 'bin' / 'UnRAR.exe']
for _env in ('ProgramW6432', 'ProgramFiles', 'ProgramFiles(x86)'):
    _base = _os.environ.get(_env)
    if _base:
        _unrar_candidates.append(Path(_base) / 'WinRAR' / 'UnRAR.exe')
for _cand in _unrar_candidates:
    if _cand.is_file():
        binaries.append((str(_cand), 'bin'))
        break

_7zr_cand = Path(SPECPATH) / 'anemo_vault' / 'bin' / '7zr.exe'
if _7zr_cand.is_file():
    binaries.append((str(_7zr_cand), 'bin'))

_EXCLUDES = [
    # Optional / copyleft / unused heavy packages
    'tkinter', '_tkinter', 'tkinterdnd2', 'pygame', 'imageio_ffmpeg', 'py7zr', 'numpy',
    # Build-time tools & PyInstaller hooks (never bundle GPL-2.0-or-later PyInstaller core)
    'PyInstaller', 'webview.__pyinstaller',
    'altgraph', 'pefile', 'ordlookup', 'win32ctypes',
    'jinja2', 'markupsafe', 'setuptools', 'wheel', 'packaging',
    'importlib_metadata', 'zipp', '_distutils_hack', 'pkg_resources',
]

a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=_EXCLUDES,
    noarchive=False,
    optimize=0,
)
# Strip unused Android JAR and any __pyinstaller data re-added by webview's own hook
a.datas = [
    entry for entry in a.datas
    if not str(entry[0]).replace('\\', '/').lower().endswith('pywebview-android.jar')
    and '__pyinstaller' not in str(entry[0]).replace('\\', '/').lower()
]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='AnemoVault',
    icon='anemo_vault/gui/web/anemovault.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
