"""Core AnemoVault exception hierarchy."""
from __future__ import annotations

class VaultError(Exception):
    pass


class WrongPassword(VaultError):
    pass


class PasswordRequired(VaultError):
    pass


class CarrierCapacityError(VaultError):
    pass


class Cancelled(Exception):
    pass

