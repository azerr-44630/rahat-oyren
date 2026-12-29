import base64
import hashlib
import hmac
import json
import time
from typing import Iterator, Sequence
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app import db as db_module
from app.config import Settings
from app.models import ClassMember, Classroom, Organization, OrganizationMembership, User

bearer_scheme = HTTPBearer(auto_error=False)


def _secret_key(settings: Settings) -> str:
    secret = settings.jwt_secret_key
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY təyin edilməyib")
    return secret


_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    if not isinstance(stored_hash, str):
        return False
    if stored_hash.startswith("$argon2"):
        try:
            return _password_hasher.verify(stored_hash, password)
        except VerificationError:
            return False

    try:
        algo, salt, digest_hex = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            120_000,
        )
        return hmac.compare_digest(dk.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def needs_password_rehash(stored_hash: str) -> bool:
    if not isinstance(stored_hash, str):
        return True
    if not stored_hash.startswith("$argon2"):
        return True

    try:
        return _password_hasher.check_needs_rehash(stored_hash)
    except VerificationError:
        return True


def create_access_token(
    user_id: uuid.UUID,
    role: str,
    settings: Settings,
    token_version: int = 0,
) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "ver": token_version,
        "exp": int(time.time()) + settings.access_token_expire_minutes * 60,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(
        _secret_key(settings).encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload_b64}.{sig}"


def decode_access_token(token: str, settings: Settings) -> dict:
    try:
        payload_b64, sig = token.split(".", 1)

        expected_sig = hmac.new(
            _secret_key(settings).encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(sig, expected_sig):
            raise ValueError("Invalid signature")

        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(
            base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        )

        if not isinstance(payload, dict):
            raise ValueError("Invalid payload format")

        subject = payload.get("sub")
        if not isinstance(subject, str):
            raise ValueError("Invalid subject")

        uuid.UUID(subject)

        expiry = payload.get("exp")
        if isinstance(expiry, bool) or not isinstance(expiry, int) or expiry <= 0:
            raise ValueError("Invalid expiration")

        if expiry <= int(time.time()):
            raise ValueError("Token expired")

        return payload

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Etibarsız və ya vaxtı bitmiş token",
        ) from exc


def get_db(request: Request) -> Iterator[Session]:
    yield from db_module.get_db(request)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autentifikasiya tələb olunur",
        )
    payload = decode_access_token(
        credentials.credentials,
        request.app.state.settings,
    )
    try:
        user_id = uuid.UUID(str(payload.get("sub", "")))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Etibarsız token sub sahəsi",
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="İstifadəçi tapılmadı və ya aktiv deyil",
        )

    token_version = payload.get("ver", 0)
    if (
        isinstance(token_version, bool)
        or not isinstance(token_version, int)
        or token_version != user.auth_version
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessiya etibarsızdır. Yenidən daxil olun.",
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu əməliyyat yalnız adminlər üçündür",
        )
    return current_user


def require_teacher(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "teacher":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu əməliyyat yalnız müəllimlər üçündür",
        )
    return current_user


def get_active_org_roles(
    user_id: uuid.UUID,
    organization_id: uuid.UUID,
    db: Session,
) -> set[str]:
    rows = db.scalars(
        select(OrganizationMembership.role)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            or_(
                and_(
                    User.role == "teacher",
                    OrganizationMembership.role.in_(("director", "deputy", "teacher", "psychologist")),
                ),
                and_(
                    User.role == "student",
                    OrganizationMembership.role == "student",
                ),
            ),
        )
    ).all()
    return set(rows)


def get_active_organization(organization_id: uuid.UUID, db: Session) -> Organization:
    org = db.get(Organization, organization_id)
    if org is None or not org.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Təşkilat tapılmadı və ya aktiv deyil",
        )
    return org


def require_org_role(
    organization_id: uuid.UUID,
    allowed_roles: Sequence[str],
    current_user: User,
    db: Session,
) -> set[str]:
    get_active_organization(organization_id, db)
    if current_user.role == "admin":
        return {"admin"}
    roles = get_active_org_roles(current_user.id, organization_id, db)
    if not roles.intersection(allowed_roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu təşkilatda kifayət qədər səlahiyyətiniz yoxdur",
        )
    return roles


def is_class_teacher(classroom: Classroom, current_user: User, db: Session) -> bool:
    if current_user.role != "teacher":
        return False

    if classroom.organization_id is not None:
        org_roles = get_active_org_roles(current_user.id, classroom.organization_id, db)
        if "teacher" not in org_roles:
            return False

    if classroom.teacher_id == current_user.id:
        return True

    teacher_member = db.scalar(
        select(ClassMember).where(
            ClassMember.class_id == classroom.id,
            ClassMember.user_id == current_user.id,
            ClassMember.role == "teacher",
        )
    )
    return teacher_member is not None


def get_class_for_user(class_id: uuid.UUID, current_user: User, db: Session) -> Classroom:
    classroom = db.get(Classroom, class_id)
    if classroom is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sinif tapılmadı")

    if current_user.role == "admin":
        return classroom

    if classroom.organization_id is not None:
        org_roles = get_active_org_roles(current_user.id, classroom.organization_id, db)
        if not org_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bu sinfin təşkilatına giriş icazəniz yoxdur",
            )
        if org_roles.intersection({"director", "deputy"}):
            return classroom

    if is_class_teacher(classroom, current_user, db):
        return classroom

    is_member = db.scalar(
        select(ClassMember).where(
            ClassMember.class_id == class_id,
            ClassMember.user_id == current_user.id,
        )
    )
    if is_member is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu sinfə giriş icazəniz yoxdur",
        )
    return classroom


def require_class_teacher(class_id: uuid.UUID, current_user: User, db: Session) -> Classroom:
    classroom = db.get(Classroom, class_id)
    if classroom is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sinif tapılmadı")
    if not is_class_teacher(classroom, current_user, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu sinifdə müəllim səlahiyyətiniz yoxdur",
        )
    return classroom


def require_class_manager(class_id: uuid.UUID, current_user: User, db: Session) -> Classroom:
    classroom = db.get(Classroom, class_id)
    if classroom is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sinif tapılmadı")

    if current_user.role == "admin":
        return classroom

    if classroom.organization_id is not None:
        org_roles = get_active_org_roles(current_user.id, classroom.organization_id, db)
        if org_roles.intersection({"director", "deputy"}):
            return classroom

    if is_class_teacher(classroom, current_user, db):
        return classroom

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Bu sinif üzvlərini idarə etmək icazəniz yoxdur",
    )
