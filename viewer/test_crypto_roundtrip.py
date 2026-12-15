"""Headless round-trip tests for password encryption (no GUI)."""

from __future__ import annotations

import os
import sys
import tempfile

# Allow running as script from repo root or viewer/
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from viewer.crypto import CryptoError, decrypt_bytes, encrypt_text


def main() -> None:
    sample = "id:helloworld, pw:no_matter_WHAT^^"
    good = "@Marceline12"
    bad = "wrong-password"

    blob = encrypt_text(sample, good)
    assert decrypt_bytes(blob, good) == sample, "correct password must decrypt"

    try:
        decrypt_bytes(blob, bad)
        raise AssertionError("wrong password must fail")
    except CryptoError:
        pass

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "note.rsav")
        with open(path, "wb") as fh:
            fh.write(encrypt_text(sample, good))
        with open(path, "rb") as fh:
            data = fh.read()
        assert decrypt_bytes(data, good) == sample
        try:
            decrypt_bytes(data, bad)
            raise AssertionError("file reopen with wrong password must fail")
        except CryptoError:
            pass

        # Re-save with same password, then reopen
        edited = sample + "\nedited line"
        with open(path, "wb") as fh:
            fh.write(encrypt_text(edited, good))
        with open(path, "rb") as fh:
            assert decrypt_bytes(fh.read(), good) == edited

    print("PASS: save/reopen with correct password works; wrong password fails.")


if __name__ == "__main__":
    main()
