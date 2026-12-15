"""Headless round-trip tests for password encryption and open validation (no GUI)."""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from viewer.app import check_open_password, validate_password
from viewer.crypto import CryptoError, decrypt_bytes, encrypt_text, is_encrypted_file


def main() -> None:
    sample = "id:helloworld, pw:no_matter_WHAT^^"
    good = "@Marceline12"
    bad = "wrong-password"

    assert validate_password("") is not None
    assert validate_password("abc") is not None  # below MIN_PASSWORD_LEN
    assert validate_password(good) is None

    blob = encrypt_text(sample, good)
    assert decrypt_bytes(blob, good) == sample, "correct password must decrypt"

    # Open-flow check: wrong password returns error (dialog stays open); correct passes.
    assert check_open_password(blob, bad) is not None
    assert check_open_password(blob, "abc") is not None
    assert check_open_password(blob, good) is None

    try:
        decrypt_bytes(blob, bad)
        raise AssertionError("wrong password must fail")
    except CryptoError:
        pass

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "note.rsav")
        with open(path, "wb") as fh:
            fh.write(encrypt_text(sample, good))

        assert is_encrypted_file(path)
        plain_path = os.path.join(tmp, "plain.txt")
        with open(plain_path, "w", encoding="utf-8") as fh:
            fh.write("not encrypted")
        assert not is_encrypted_file(plain_path)

        with open(path, "rb") as fh:
            data = fh.read()
        assert decrypt_bytes(data, good) == sample
        try:
            decrypt_bytes(data, bad)
            raise AssertionError("file reopen with wrong password must fail")
        except CryptoError:
            pass

        edited = sample + "\nedited line"
        with open(path, "wb") as fh:
            fh.write(encrypt_text(edited, good))
        with open(path, "rb") as fh:
            assert decrypt_bytes(fh.read(), good) == edited

    print("PASS: crypto + .rsav validation + password rules OK.")


if __name__ == "__main__":
    main()
