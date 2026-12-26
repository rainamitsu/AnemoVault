# Security Policy

## Cryptographic Design Summary

AnemoVault (`AVLT4`) protects stored data and transfers with standard, well-vetted primitives:

- **Symmetric Encryption & AAD Binding:** AES-256-GCM AEAD with unique random 96-bit nonces per record.
  - In `AVLT4`, Additional Authenticated Data (AAD) binds:
    - **Master-key slot:** `b"AVLT4-MK" || vsalt || uint16(len(meta_bytes)) || meta_bytes`
    - **Encrypted index:** `MAGIC_V4 || vsalt || b"INDEX4"`
    - **File chunks:** `MAGIC_V4 || vsalt || uint64(entry_id) || uint64(chunk_index) || uint8(last_flag)`
- **Key Derivation & Password Changes:** `scrypt` (default `log_n=17`, `r=8`, `p=1`) + HKDF-SHA256 derives a key-encryption key (KEK) wrapping a random 256-bit master key (`AVLT4`). By default, `change_password(..., rotate_master_key=True)` generates a fresh random master key and `vsalt` and re-encrypts all file payloads and the index. Fast header-only password changes (re-wrapping the existing master key without re-encrypting payloads) are available when `rotate_master_key=False` is explicitly passed.
- **Integrity Verification:** SHA-256 content hashes verified on extraction and via explicit vault verification.
- **P2P Transport (`AVP2P-v2`):** X25519 + RFC 3526 Group-14 SPAKE2 PAKE authenticated by a single-use numeric PIN, followed by HKDF-SHA256 session keys, Short Authentication String (SAS) verification, and AES-256-GCM framing.
- **Memory & Temp Handling (and Python Limitations):** Master keys and session keys are stored in mutable `bytearray` buffers and wiped on lock/close via best-effort in-place `secure_zero()`. Because CPython strings (`str`) and immutable `bytes` objects (including password inputs, intermediate derived keys, and key material passed into `cryptography.hazmat.primitives.ciphers.aead.AESGCM`) cannot be deterministically zeroized in place, and `cryptography.AESGCM` does not expose a `.wipe()` method, so residual key copies may remain in process memory until reclaimed by the runtime or OS. The OpenSSL `ctypes` fallback backend holds its AES-GCM key in a mutable `ctypes` buffer and clears it via `.wipe()`. Temporary extractions go through encrypted streams or tracked `Stash` directories securely overwritten/removed upon locking.
- **Local Web Server:** Bound strictly to `127.0.0.1` on an ephemeral port and gated by a per-launch 256-bit URL token with `Cache-Control: no-store`.

## Supported Versions

| Version | Supported |
| --- | --- |
| `0.7.x` (`AVLT4`) | Yes |
| `< 0.7.0` | No |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for suspected security vulnerabilities. Instead:

1. Use GitHub's **Private Vulnerability Reporting** ("Report a vulnerability" under the repository's **Security** tab), or contact the repository maintainer directly.
2. Include the AnemoVault version, platform, affected module, minimal reproduction steps, and security impact.
3. Allow reasonable time for triage, patch verification, and coordinated disclosure.
