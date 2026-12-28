from datetime import datetime, timedelta, timezone
import hashlib
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import (
    create_access_token,
    get_db,
    hash_password,
    needs_password_rehash,
    verify_password,
)
from app.email_service import send_auth_email
from app.models import AuthToken, OrganizationMembership, User
from app.rate_limit import consume_rate_limit
from app.schemas import (
    EmailOnly,
    EmailVerificationRequest,
    PasswordResetRequest,
    TeacherInvitationAccept,
    TokenResponse,
    UserLogin,
    UserRead,
    UserRegister,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
logger = logging.getLogger("rahat_oyren.auth")

TOKEN_TTL_MINUTES = {
    "email_verification": 24 * 60,
    "password_reset": 60,
}

AUTH_RATE_LIMITS = {
    "register_global": (30, 60 * 60),
    "register_email": (4, 15 * 60),
    "login_global": (600, 10 * 60),
    "login_email": (12, 15 * 60),
    "email_global": (60, 10 * 60),
    "email_address": (3, 15 * 60),
    "token_global": (300, 10 * 60),
    "token_identity": (10, 15 * 60),
}


def _consume_or_raise(
    db: Session,
    *,
    scope: str,
    identity: str,
    limit_key: str,
) -> None:
    limit, window_seconds = AUTH_RATE_LIMITS[limit_key]
    if not consume_rate_limit(
        db,
        scope=scope,
        identity=identity,
        limit=limit,
        window_seconds=window_seconds,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Sorğu limiti tamamlandı. Bir qədər sonra yenidən cəhd edin.",
            headers={"Retry-After": str(window_seconds)},
        )


def _email_delivery_allowed(db: Session, *, scope: str, email: str) -> bool:
    global_limit, global_window = AUTH_RATE_LIMITS["email_global"]
    email_limit, email_window = AUTH_RATE_LIMITS["email_address"]
    if not consume_rate_limit(
        db,
        scope=f"{scope}:global",
        identity="all",
        limit=global_limit,
        window_seconds=global_window,
    ):
        return False
    return consume_rate_limit(
        db,
        scope=f"{scope}:email",
        identity=email,
        limit=email_limit,
        window_seconds=email_window,
    )


def _token_digest(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _issue_token(db: Session, user: User, purpose: str) -> str:
    now = datetime.now(timezone.utc)
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    raw_token = secrets.token_urlsafe(32)
    db.add(
        AuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=_token_digest(raw_token),
            expires_at=now + timedelta(minutes=TOKEN_TTL_MINUTES[purpose]),
        )
    )
    return raw_token


def _find_valid_token(db: Session, raw_token: str, purpose: str) -> AuthToken | None:
    now = datetime.now(timezone.utc)
    return db.scalar(
        select(AuthToken).where(
            AuthToken.token_hash == _token_digest(raw_token),
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
            AuthToken.expires_at > now,
        ).with_for_update()
    )


def _send_email(request: Request, kind: str, user: User, raw_token: str) -> None:
    sender = getattr(request.app.state, "email_sender", send_auth_email)
    sender(kind, user.email, user.display_name, raw_token)


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegister,
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    normalized_email = payload.email.strip().lower()
    _consume_or_raise(
        db,
        scope="register:global",
        identity="all",
        limit_key="register_global",
    )
    _consume_or_raise(
        db,
        scope="register:email",
        identity=normalized_email,
        limit_key="register_email",
    )
    display_name = payload.display_name.strip()
    if not display_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ad boş ola bilməz",
        )

    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu e-poçt ünvanı artıq qeydiyyatdan keçib",
        )

    user = User(
        email=normalized_email,
        # The registrant may not control this mailbox. The mailbox owner chooses
        # the real password only after presenting the single-use verification token.
        password_hash=hash_password(secrets.token_urlsafe(48)),
        display_name=display_name,
        role="student",
        email_verified=False,
    )
    db.add(user)
    db.flush()
    raw_token = _issue_token(db, user, "email_verification")
    db.commit()
    db.refresh(user)

    try:
        _send_email(request, "email_verification", user, raw_token)
    except Exception as exc:
        logger.warning("Verification email could not be sent for a new account: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Hesab yaradıldı, lakin təsdiq məktubu göndərilmədi. "
                "E-poçt xidməti sazlandıqdan sonra təsdiq məktubunu yenidən istəyə bilərsiniz."
            ),
        ) from exc
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    payload: UserLogin,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    # A shared global bucket may be exhausted by one abusive actor. Keep
    # counting both limits, but do not let an exhausted bucket lock out a user
    # who presents the correct credentials. Failed attempts remain throttled.
    exhausted_windows: list[int] = []
    for scope, identity, limit_key in (
        ("login:global", "all", "login_global"),
        ("login:email", normalized_email, "login_email"),
    ):
        limit, window_seconds = AUTH_RATE_LIMITS[limit_key]
        if not consume_rate_limit(
            db,
            scope=scope,
            identity=identity,
            limit=limit,
            window_seconds=window_seconds,
        ):
            exhausted_windows.append(window_seconds)

    user = db.scalar(select(User).where(User.email == normalized_email))
    credentials_valid = (
        user is not None
        and verify_password(payload.password, user.password_hash)
        and user.is_active
    )
    if not credentials_valid:
        if exhausted_windows:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Sorğu limiti tamamlandı. Bir qədər sonra yenidən cəhd edin.",
                headers={"Retry-After": str(max(exhausted_windows))},
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-poçt və ya şifrə yanlışdır",
        )

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Daxil olmaq üçün əvvəlcə e-poçt ünvanınızı təsdiqləyin",
        )

    if needs_password_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
        db.commit()
        db.refresh(user)

    token = create_access_token(
        user_id=user.id,
        role=user.role,
        settings=request.app.state.settings,
        token_version=user.auth_version,
    )
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


@router.post("/verify-email")
def verify_email(payload: EmailVerificationRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    _consume_or_raise(
        db,
        scope="verify-email:global",
        identity="all",
        limit_key="token_global",
    )
    _consume_or_raise(
        db,
        scope="verify-email:token",
        identity=_token_digest(payload.token),
        limit_key="token_identity",
    )
    token = _find_valid_token(db, payload.token, "email_verification")
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Təsdiq linki yanlışdır, istifadə olunub və ya vaxtı bitib",
        )

    user = db.get(User, token.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hesab tapılmadı")

    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)
    user.email_verified = True
    token.used_at = now
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "email_verification",
            AuthToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    db.commit()
    return {"message": "E-poçt ünvanı təsdiqləndi. İndi daxil ola bilərsiniz."}


@router.post("/resend-verification", status_code=status.HTTP_202_ACCEPTED)
def resend_verification(
    payload: EmailOnly,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    normalized_email = payload.email.strip().lower()
    email_allowed = _email_delivery_allowed(
        db,
        scope="resend-verification",
        email=normalized_email,
    )
    user = db.scalar(select(User).where(User.email == normalized_email))
    if email_allowed and user is not None and user.is_active and not user.email_verified:
        raw_token = _issue_token(db, user, "email_verification")
        db.commit()
        try:
            _send_email(request, "email_verification", user, raw_token)
        except Exception as exc:
            logger.warning("Verification resend failed: %s", type(exc).__name__)
    return {"message": "Əgər təsdiqlənməmiş hesab mövcuddursa, təsdiq məktubu göndəriləcək."}


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    payload: EmailOnly,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    normalized_email = payload.email.strip().lower()
    email_allowed = _email_delivery_allowed(
        db,
        scope="forgot-password",
        email=normalized_email,
    )
    user = db.scalar(select(User).where(User.email == normalized_email))
    if email_allowed and user is not None and user.is_active and user.email_verified:
        raw_token = _issue_token(db, user, "password_reset")
        db.commit()
        try:
            _send_email(request, "password_reset", user, raw_token)
        except Exception as exc:
            logger.warning("Password reset email could not be sent: %s", type(exc).__name__)
    return {"message": "Əgər təsdiqlənmiş hesab mövcuddursa, şifrə yeniləmə linki göndəriləcək."}


@router.post("/accept-teacher-invitation")
def accept_teacher_invitation(
    payload: TeacherInvitationAccept,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    _consume_or_raise(
        db,
        scope="teacher-invitation:global",
        identity="all",
        limit_key="token_global",
    )
    _consume_or_raise(
        db,
        scope="teacher-invitation:token",
        identity=_token_digest(payload.token),
        limit_key="token_identity",
    )
    token = _find_valid_token(db, payload.token, "teacher_invitation")
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Müəllim dəvəti yanlışdır, istifadə olunub və ya vaxtı bitib",
        )

    user = db.get(User, token.user_id)
    if user is None or not user.is_active or user.role != "teacher" or user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Müəllim dəvəti üçün aktiv gözləyən hesab tapılmadı",
        )

    membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.role == "teacher",
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Müəllim dəvəti üçün aktiv məktəb üzvlüyü tapılmadı",
        )

    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)
    user.email_verified = True
    user.auth_version += 1
    token.used_at = now
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "teacher_invitation",
            AuthToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    record_audit_log(
        db,
        actor_id=user.id,
        action="organization.teacher_invitation.accept",
        target_type="organization_membership",
        target_id=membership.id,
        organization_id=membership.organization_id,
        details={"user_id": str(user.id)},
    )
    db.commit()
    return {"message": "Müəllim hesabı aktivləşdirildi. İndi daxil ola bilərsiniz."}


@router.post("/reset-password")
def reset_password(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    _consume_or_raise(
        db,
        scope="reset-password:global",
        identity="all",
        limit_key="token_global",
    )
    _consume_or_raise(
        db,
        scope="reset-password:token",
        identity=_token_digest(payload.token),
        limit_key="token_identity",
    )
    token = _find_valid_token(db, payload.token, "password_reset")
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Şifrə yeniləmə linki yanlışdır, istifadə olunub və ya vaxtı bitib",
        )

    user = db.get(User, token.user_id)
    if user is None or not user.is_active or not user.email_verified:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hesab tapılmadı")

    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)
    user.auth_version += 1
    token.used_at = now
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "password_reset",
            AuthToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    db.commit()
    return {"message": "Şifrə uğurla yeniləndi. Yeni şifrə ilə daxil ola bilərsiniz."}
