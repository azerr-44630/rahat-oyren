import hashlib

from app.deps import (
    hash_password,
    needs_password_rehash,
    verify_password,
)


def test_new_password_hash_uses_argon2id():
    hashed = hash_password("TestPassword123!")

    assert hashed.startswith("$argon2id$")
    assert verify_password("TestPassword123!", hashed)
    assert not verify_password("WrongPassword123!", hashed)


def test_legacy_pbkdf2_password_remains_valid():
    password = "TestPassword123!"
    salt = "0123456789abcdef0123456789abcdef"

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()

    legacy_hash = f"pbkdf2_sha256${salt}${digest}"

    assert verify_password(password, legacy_hash)
    assert not verify_password("WrongPassword123!", legacy_hash)
    assert needs_password_rehash(legacy_hash)


def test_argon2id_hash_does_not_need_rehash():
    hashed = hash_password("TestPassword123!")

    assert not needs_password_rehash(hashed)


def test_malformed_password_hash_is_rejected():
    assert not verify_password("TestPassword123!", "invalid-hash")
    assert needs_password_rehash("invalid-hash")


def test_non_string_password_hash_is_handled_safely():
    assert not verify_password("TestPassword123!", None)
    assert needs_password_rehash(None)
