"""Hashing helpers."""

import hashlib


def sha256_bytes(data: bytes) -> str:
    """Return the hex SHA-256 digest of ``data`` (used to identify uploads)."""
    return hashlib.sha256(data).hexdigest()
