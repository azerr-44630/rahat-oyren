"""TOTP (RFC 6238), secret encryption and one-time recovery codes."""

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time
import uuid

from cryptography.fernet import Fernet
from sqlalchemy import delete, func, update
from sqlalchemy.orm import Session

from app.models_mfa import MFARecoveryCode

STEP_SECONDS = 30
DIGITS = 6
RECOVERY_CODE_COUNT = 10


def load_cipher(key: str | None = None) -> Fernet:
    """Fail closed: a missing or malformed key raises instead of storing plaintext."""
    key = (key if key is not None else os.getenv("MFA_ENCRYPTION_KEY", "")).strip()
    if not key:
        raise RuntimeError("MFA_ENCRYPTION_KEY təyin edilməyib")
    try:
        return Fernet(key)
    except ValueError as exc:
        raise RuntimeError("MFA_ENCRYPTION_KEY etibarsızdır") from exc


def generate_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii")


def encrypt_secret(secret: str, cipher: Fernet) -> str:
    return cipher.encrypt(secret.encode("ascii")).decode("ascii")


def decrypt_secret(token: str, cipher: Fernet) -> str:
    return cipher.decrypt(token.encode("ascii")).decode("ascii")


def totp_code(secret: str, step: int) -> str:
    digest = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**DIGITS).zfill(DIGITS)


def verify_totp(
    secret: str, code: str, *, last_used_step: int | None = None, now: float | None = None
) -> int | None:
    """Return the matched time step, or None.

    The caller must persist the step atomically (only if it is greater than the
    stored one) so that the same code cannot be used twice.
    """
    if len(code) != DIGITS or not (code.isascii() and code.isdigit()):
        return None
    current = int((time.time() if now is None else now) // STEP_SECONDS)
    for step in (current - 1, current, current + 1):
        if last_used_step is not None and step <= last_used_step:
            continue
        if hmac.compare_digest(totp_code(secret, step), code):
            return step
    return None


def _digest(code: str) -> str:
    normalized = code.replace("-", "").strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def replace_recovery_codes(db: Session, user_id: uuid.UUID) -> list[str]:
    """Invalidate old codes and return new ones. Only digests are stored."""
    db.execute(delete(MFARecoveryCode).where(MFARecoveryCode.user_id == user_id))
    codes = []
    for _ in range(RECOVERY_CODE_COUNT):
        raw = secrets.token_hex(10)  # 80 random bits
        code = "-".join(raw[i : i + 5] for i in range(0, 20, 5))
        db.add(MFARecoveryCode(user_id=user_id, code_digest=_digest(code)))
        codes.append(code)
    db.flush()
    return codes


def consume_recovery_code(db: Session, user_id: uuid.UUID, code: str) -> bool:
    """Single conditional UPDATE, so two requests cannot both consume a code."""
    result = db.execute(
        update(MFARecoveryCode)
        .where(
            MFARecoveryCode.user_id == user_id,
            MFARecoveryCode.code_digest == _digest(code),
            MFARecoveryCode.consumed_at.is_(None),
        )
        .values(consumed_at=func.now())
    )
    return result.rowcount == 1
