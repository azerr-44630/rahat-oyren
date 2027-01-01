import base64

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import User
from app.models_mfa import MFARecoveryCode
from app.services import mfa

# RFC 6238 appendix B SHA-1 seed, truncated to six digits.
RFC_SECRET = base64.b32encode(b"12345678901234567890").decode("ascii")


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [(59, "287082"), (1111111109, "081804"), (1234567890, "005924"), (2000000000, "279037")],
)
def test_totp_matches_rfc_6238_vectors(timestamp, expected):
    assert mfa.totp_code(RFC_SECRET, timestamp // 30) == expected


def test_verify_totp_window_and_replay():
    now = 1_000_000.0
    step = int(now // 30)
    for offset in (-1, 0, 1):
        code = mfa.totp_code(RFC_SECRET, step + offset)
        assert mfa.verify_totp(RFC_SECRET, code, now=now) == step + offset
    assert mfa.verify_totp(RFC_SECRET, mfa.totp_code(RFC_SECRET, step - 2), now=now) is None
    code = mfa.totp_code(RFC_SECRET, step)
    assert mfa.verify_totp(RFC_SECRET, code, last_used_step=step, now=now) is None
    for bad in ("", "12345", "1234567", "abcdef", "١٢٣٤٥٦"):
        assert mfa.verify_totp(RFC_SECRET, bad, now=now) is None


def test_secret_is_encrypted_and_key_fails_closed(monkeypatch):
    cipher = mfa.load_cipher(Fernet.generate_key().decode())
    secret = mfa.generate_totp_secret()
    stored = mfa.encrypt_secret(secret, cipher)
    assert secret not in stored
    assert mfa.decrypt_secret(stored, cipher) == secret

    monkeypatch.delenv("MFA_ENCRYPTION_KEY", raising=False)
    with pytest.raises(RuntimeError):
        mfa.load_cipher()
    with pytest.raises(RuntimeError):
        mfa.load_cipher("not-a-key")


def test_recovery_codes_are_hashed_single_use_owner_scoped_and_rotatable(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'mfa.sqlite'}")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            users = [
                User(email=f"{n}@rahat.test", display_name=n, role="admin", password_hash="x")
                for n in ("owner", "other")
            ]
            db.add_all(users)
            db.flush()
            owner, other = users

            codes = mfa.replace_recovery_codes(db, owner.id)
            assert len(set(codes)) == 10
            digests = set(db.scalars(select(MFARecoveryCode.code_digest)))
            assert not digests & set(codes)

            assert not mfa.consume_recovery_code(db, other.id, codes[0])
            assert mfa.consume_recovery_code(db, owner.id, codes[0].upper())
            assert not mfa.consume_recovery_code(db, owner.id, codes[0])

            mfa.replace_recovery_codes(db, owner.id)
            assert not mfa.consume_recovery_code(db, owner.id, codes[1])
    finally:
        engine.dispose()
