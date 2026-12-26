# Contributing to AnemoVault

Thank you for considering contributing to AnemoVault!

## Development Setup

```bash
git clone https://github.com/rainamitsu/AnemoVault.git
cd AnemoVault
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e .  # Or `pip install -e ".[full]"` for optional archive extras (note: pulls LGPL-2.1 py7zr)
```

## Required Checks Before Opening a Pull Request

All pull requests should pass the full verification suite cleanly:

```bash
# 1. Frontend JS syntax check (requires Node.js)
node --check anemo_vault/gui/web/app.js

# 2. Headless package self-test suite
python run.py --selftest

# 3. Full unit & regression test suite
python -m unittest tests/test_suite.py
```

## Guidelines

- **Clean Architecture:** Keep the codebase free of browser popups (`alert`/`confirm`/`prompt`) and artificial feature locks.
- **Translations:** Any new UI string key using `T("...")` must include all 15 language entries in `anemo_vault/i18n.py` matching `_ORDER` (`tr, th, en, ja, ko, zh_cn, zh_tw, fr, de, id, it, ms, mn, fa, ru`) with consistent format placeholders. The self-test suite verifies placeholder parity and missing/unused keys automatically.
- **Cryptographic Changes:** Changes to `crypto.py`, `vault_io.py`, `p2p.py`, or `recovery.py` require matching unit tests in `tests/test_suite.py`.
- **Windows EXE Build:** Verify standalone packaging when modifying imports or web assets:
  ```bash
  python scripts/build_exe.py
  .\dist\AnemoVault.exe --selftest
  ```

## Licensing of Contributions

By submitting a pull request or patch to AnemoVault, you agree that your contributions will be licensed under the project's [PolyForm Noncommercial License 1.0.0](LICENSE).
