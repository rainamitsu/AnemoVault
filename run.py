#!/usr/bin/env python3
"""Launcher script for AnemoVault (Desktop GUI, CLI, Selftest, Relay)."""
import sys

from anemo_vault.__main__ import main

if __name__ == "__main__":
    main(sys.argv[1:])
