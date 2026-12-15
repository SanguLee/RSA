"""Password-based file encryption for RSA Viewer (Fernet + PBKDF2)."""

from __future__ import annotations

import base64
import os
import struct

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC = b"RSAVIEW1"
SALT_LEN = 16
ITERATIONS = 390_000
_HEADER_FMT = f">{len(MAGIC)}s{SALT_LEN}sI"


class CryptoError(Exception):
    """Raised when encryption or decryption fails."""


def _derive_key(password: str, salt: bytes, iterations: int = ITERATIONS) -> bytes:
    if not password:
        raise CryptoError("Password is required.")
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))


def encrypt_text(plaintext: str, password: str) -> bytes:
    """Encrypt UTF-8 text with a password-derived Fernet key."""
    salt = os.urandom(SALT_LEN)
    key = _derive_key(password, salt)
    token = Fernet(key).encrypt(plaintext.encode("utf-8"))
    header = struct.pack(_HEADER_FMT, MAGIC, salt, ITERATIONS)
    return header + token


def decrypt_bytes(data: bytes, password: str) -> str:
    """Decrypt a file payload produced by encrypt_text."""
    header_size = struct.calcsize(_HEADER_FMT)
    if len(data) < header_size:
        raise CryptoError("File is too short or not an RSA Viewer file.")
    magic, salt, iterations = struct.unpack(_HEADER_FMT, data[:header_size])
    if magic != MAGIC:
        raise CryptoError("Not an RSA Viewer encrypted file.")
    if iterations < 100_000:
        raise CryptoError("File uses an unsupported KDF iteration count.")
    key = _derive_key(password, salt, iterations)
    try:
        plaintext = Fernet(key).decrypt(data[header_size:])
    except InvalidToken as exc:
        raise CryptoError("Wrong password or corrupted file.") from exc
    return plaintext.decode("utf-8")


def is_encrypted_file(path: str) -> bool:
    try:
        with open(path, "rb") as fh:
            magic = fh.read(len(MAGIC))
        return magic == MAGIC
    except OSError:
        return False
