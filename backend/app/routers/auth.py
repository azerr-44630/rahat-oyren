from datetime import datetime, timedelta, timezone
import hashlib
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.deps import (
    create_access_token,
    get_db,
    hash_password,
    needs_password_rehash,
    verify_password,
)
from app.email_service import send_auth_email
from app.models import AuthToken, User
from app.schemas import (
    AuthTokenRequest,
    EmailOnly,
    PasswordResetRequest,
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
        password_hash=hash_password(payload.password),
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
    user = db.scalar(select(User).where(User.email == normalized_email))
    if (
        user is None
        or not verify_password(payload.password, user.password_hash)
        or not user.is_active
    ):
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
    )
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


@router.post("/verify-email")
def verify_email(payload: AuthTokenRequest, db: Session = Depends(get_db)) -> dict[str, str]:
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
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is not None and user.is_active and not user.email_verified:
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
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is not None and user.is_active and user.email_verified:
        raw_token = _issue_token(db, user, "password_reset")
        db.commit()
        try:
            _send_email(request, "password_reset", user, raw_token)
        except Exception as exc:
            logger.warning("Password reset email could not be sent: %s", type(exc).__name__)
    return {"message": "Əgər təsdiqlənmiş hesab mövcuddursa, şifrə yeniləmə linki göndəriləcək."}


@router.post("/reset-password")
def reset_password(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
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
