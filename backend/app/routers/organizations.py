from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import and_, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import (
    get_active_org_roles,
    hash_password,
    get_active_organization,
    get_current_user,
    get_db,
    require_admin,
    require_org_role,
)
from app.email_service import send_auth_email
from app.models import AuthToken, AuditLog, Organization, OrganizationMembership, RahatAIGuardianConsent, User
from app.rate_limit import consume_rate_limit
from app.schemas import (
    AuditLogRead,
    OrganizationCreate,
    OrganizationMembershipCreate,
    OrganizationMembershipRead,
    OrganizationRead,
    TeacherInvitationCreate,
)

router = APIRouter(prefix="/api/v1/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Organization:
    slug = payload.slug.strip().lower()
    existing = db.scalar(select(Organization).where(Organization.slug == slug))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu slug artıq istifadə olunur",
        )

    org = Organization(
        name=payload.name.strip(),
        slug=slug,
        organization_type=payload.organization_type,
    )
    db.add(org)
    db.flush()
    record_audit_log(
        db,
        actor_id=admin.id,
        action="organization.create",
        target_type="organization",
        target_id=org.id,
        organization_id=org.id,
        details={"slug": org.slug, "organization_type": org.organization_type},
    )
    db.commit()
    db.refresh(org)
    return org


@router.get("", response_model=list[OrganizationRead])
def list_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Organization]:
    if current_user.role == "admin":
        return list(db.scalars(select(Organization)).all())

    stmt = (
        select(Organization)
        .join(
            OrganizationMembership,
            OrganizationMembership.organization_id == Organization.id,
        )
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            Organization.is_active.is_(True),
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            or_(
                and_(
                    User.role == "teacher",
                    OrganizationMembership.role.in_(("director", "deputy", "teacher")),
                ),
                and_(
                    User.role == "student",
                    OrganizationMembership.role == "student",
                ),
            ),
        )
        .distinct()
    )
    return list(db.scalars(stmt).all())


@router.get("/{organization_id}", response_model=OrganizationRead)
def get_organization(
    organization_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Organization:
    org = get_active_organization(organization_id, db)
    if current_user.role == "admin":
        return org
    roles = get_active_org_roles(current_user.id, organization_id, db)
    if not roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu təşkilata giriş icazəniz yoxdur",
        )
    return org


def _issue_teacher_invitation_token(db: Session, user: User) -> str:
    now = datetime.now(timezone.utc)
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "teacher_invitation",
            AuthToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    raw_token = secrets.token_urlsafe(32)
    db.add(
        AuthToken(
            user_id=user.id,
            purpose="teacher_invitation",
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=now + timedelta(minutes=60),
        )
    )
    return raw_token


@router.post(
    "/{organization_id}/teacher-invitations",
    status_code=status.HTTP_202_ACCEPTED,
)
def invite_teacher(
    organization_id: uuid.UUID,
    payload: TeacherInvitationCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    require_org_role(organization_id, ("director",), current_user, db)
    email = payload.email.strip().lower()
    display_name = payload.display_name.strip()
    if (
        not email
        or "@" not in email
        or any(character.isspace() for character in email)
        or not display_name
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Müəllim üçün düzgün e-poçt və ad daxil edin",
        )

    if not consume_rate_limit(
        db,
        scope="teacher_invitation:organization",
        identity=str(organization_id),
        limit=10,
        window_seconds=60 * 60,
    ) or not consume_rate_limit(
        db,
        scope="teacher_invitation:email",
        identity=f"{organization_id}:{email}",
        limit=3,
        window_seconds=60 * 60,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Müəllim dəvəti limiti tamamlandı. Bir saat sonra yenidən cəhd edin.",
            headers={"Retry-After": "3600"},
        )

    target_user = db.scalar(select(User).where(User.email == email))
    if target_user is not None and (not target_user.is_active or target_user.role != "teacher"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu e-poçt artıq başqa tip və ya deaktiv hesabda istifadə olunur",
        )
    if target_user is not None:
        active_membership = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.user_id == target_user.id,
                OrganizationMembership.role == "teacher",
                OrganizationMembership.is_active.is_(True),
                OrganizationMembership.ended_at.is_(None),
            )
        )
        if active_membership is not None:
            pending_token = db.scalar(
                select(AuthToken)
                .where(
                    AuthToken.user_id == target_user.id,
                    AuthToken.purpose == "teacher_invitation",
                    AuthToken.used_at.is_(None),
                )
                .order_by(AuthToken.created_at.desc())
                .limit(1)
            )
            if pending_token is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Bu müəllim artıq təşkilatın aktiv üzvüdür",
                )
            raw_token = _issue_teacher_invitation_token(db, target_user)
            record_audit_log(
                db,
                actor_id=current_user.id,
                action="organization.teacher_invitation.resend",
                target_type="organization_membership",
                target_id=active_membership.id,
                organization_id=organization_id,
                details={"user_id": str(target_user.id)},
            )
            db.commit()
            sender = getattr(request.app.state, "email_sender", send_auth_email)
            try:
                sender("teacher_invitation", target_user.email, target_user.display_name, raw_token)
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Dəvət məktubu göndərilmədi. E-poçt xidməti yoxlandıqdan sonra yenidən cəhd edin.",
                ) from exc
            return {"status": "invitation_resent", "message": "Müəllim dəvəti yenidən göndərildi."}

        if target_user.email_verified:
            membership = OrganizationMembership(
                organization_id=organization_id,
                user_id=target_user.id,
                role="teacher",
                is_active=True,
            )
            db.add(membership)
            db.flush()
            record_audit_log(
                db,
                actor_id=current_user.id,
                action="organization_member.add",
                target_type="organization_membership",
                target_id=membership.id,
                organization_id=organization_id,
                details={"user_id": str(target_user.id), "role": "teacher"},
            )
            db.commit()
            return {"status": "member_added", "message": "Mövcud müəllim təşkilata əlavə edildi."}
    else:
        target_user = User(
            email=email,
            display_name=display_name,
            role="teacher",
            password_hash=hash_password(secrets.token_urlsafe(48)),
            email_verified=False,
            is_active=True,
        )
        db.add(target_user)
        db.flush()

    # The invitation token proves email control and sets the teacher's
    # personal password; the account remains unverified until acceptance.
    membership = OrganizationMembership(
        organization_id=organization_id,
        user_id=target_user.id,
        role="teacher",
        is_active=True,
    )
    db.add(membership)
    db.flush()
    raw_token = _issue_teacher_invitation_token(db, target_user)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="organization.teacher_invitation.create",
        target_type="organization_membership",
        target_id=membership.id,
        organization_id=organization_id,
        details={"user_id": str(target_user.id)},
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Müəllim üzvlüyü artıq mövcuddur və ya paralel yaradılıb",
        ) from exc

    sender = getattr(request.app.state, "email_sender", send_auth_email)
    try:
        sender("teacher_invitation", target_user.email, target_user.display_name, raw_token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Müəllim hesabı yaradıldı, lakin dəvət məktubu göndərilmədi. E-poçt xidməti yoxlandıqdan sonra dəvəti yenidən göndərin.",
        ) from exc

    return {"status": "invitation_sent", "message": "Müəllim dəvəti göndərildi."}


@router.get("/{organization_id}/members", response_model=list[OrganizationMembershipRead])
def list_organization_members(
    organization_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    require_org_role(organization_id, ("director", "deputy"), current_user, db)
    stmt = (
        select(OrganizationMembership, User.display_name, User.email)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
        )
    )
    return [
        {
            "id": m.id,
            "organization_id": m.organization_id,
            "user_id": m.user_id,
            "user_display_name": display_name,
            "user_email": email,
            "role": m.role,
            "is_active": m.is_active,
            "joined_at": m.joined_at,
            "ended_at": m.ended_at,
        }
        for m, display_name, email in db.execute(stmt).all()
    ]


@router.post(
    "/{organization_id}/members",
    response_model=OrganizationMembershipRead,
    status_code=status.HTTP_201_CREATED,
)
def add_organization_member(
    organization_id: uuid.UUID,
    payload: OrganizationMembershipCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationMembership:
    caller_roles = require_org_role(
        organization_id, ("director", "deputy"), current_user, db
    )

    if current_user.role != "admin":
        if payload.role == "director":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Direktor rolu yalnız admin tərəfindən verilə bilər",
            )
        if "director" in caller_roles:
            if payload.role == "deputy" and payload.user_id == current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Direktor özünə müavin rolu təyin edə bilməz",
                )
        elif "deputy" in caller_roles:
            if payload.role != "student":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Müavin yalnız şagird üzvlüyü əlavə edə bilər",
                )

    target_user = db.get(User, payload.user_id)
    if target_user is None or not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="İstifadəçi tapılmadı və ya aktiv deyil",
        )

    expected_account_role = "student" if payload.role == "student" else "teacher"
    if target_user.role != expected_account_role:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Təşkilat rolu hesabın əsas rolu ilə uyğun gəlmir. "
                "Şagird üzvlüyü üçün şagird, rəhbərlik və müəllim rolları üçün "
                "müəllim hesabı tələb olunur."
            ),
        )

    existing = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == payload.user_id,
            OrganizationMembership.role == payload.role,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="İstifadəçinin bu təşkilatda həmin rolu artıq aktivdir",
        )

    membership = OrganizationMembership(
        organization_id=organization_id,
        user_id=payload.user_id,
        role=payload.role,
        is_active=True,
    )
    db.add(membership)
    try:
        db.flush()
        record_audit_log(
            db,
            actor_id=current_user.id,
            action="organization_member.add",
            target_type="organization_membership",
            target_id=membership.id,
            organization_id=organization_id,
            details={"user_id": str(payload.user_id), "role": payload.role},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Təşkilat üzvlüyü qaydası pozuldu (məktəb rəhbərliyi məhdudiyyəti)",
        ) from exc
    db.refresh(membership)
    return membership


@router.delete(
    "/{organization_id}/members/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def end_organization_member(
    organization_id: uuid.UUID,
    membership_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    caller_roles = require_org_role(
        organization_id, ("director",), current_user, db
    )
    membership = db.get(OrganizationMembership, membership_id)
    if (
        membership is None
        or membership.organization_id != organization_id
        or not membership.is_active
        or membership.ended_at is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aktiv üzvlük tapılmadı",
        )

    if "admin" not in caller_roles and membership.role == "director":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Direktor üzvlüyü yalnız admin tərəfindən bitirilə bilər",
        )

    membership.is_active = False
    membership.ended_at = datetime.now(timezone.utc)
    db.add(membership)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="organization_member.end",
        target_type="organization_membership",
        target_id=membership.id,
        organization_id=organization_id,
        details={"user_id": str(membership.user_id), "role": membership.role},
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{organization_id}/audit-logs", response_model=list[AuditLogRead])
def list_organization_audit_logs(
    organization_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    require_org_role(organization_id, ("director",), current_user, db)
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


@router.post("/{organization_id}/ai-pilot/approval")
def set_ai_pilot_approval(
    organization_id: uuid.UUID,
    approved: bool,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    org = db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Təşkilat tapılmadı")
    org.ai_pilot_approved = approved
    org.ai_pilot_approved_at = datetime.now(timezone.utc) if approved else None
    org.ai_pilot_approved_by = admin.id if approved else None
    record_audit_log(db, actor_id=admin.id, action="organization.ai_pilot.approval",
        target_type="organization", target_id=org.id, organization_id=org.id,
        details={"approved": approved})
    db.commit()
    return {"organization_id": str(org.id), "ai_pilot_approved": org.ai_pilot_approved}


def _normalize_consent_evidence(value: str) -> str:
    return " ".join(value.split()).casefold()


@router.post("/{organization_id}/ai-pilot/consents/{learner_id}")
def verify_ai_guardian_consent(
    organization_id: uuid.UUID,
    learner_id: uuid.UUID,
    evidence_reference: str,
    reason: str | None = Query(default=None, min_length=1, max_length=500),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    evidence = " ".join(evidence_reference.split())
    reason_text = " ".join(reason.split()) if reason else None
    if not evidence or len(evidence) > 255:
        raise HTTPException(status_code=422, detail="Razılıq sübutunun istinadı tələb olunur")
    org = db.get(Organization, organization_id)
    learner = db.get(User, learner_id)
    membership = db.scalar(select(OrganizationMembership).where(
        OrganizationMembership.organization_id == organization_id,
        OrganizationMembership.user_id == learner_id,
        OrganizationMembership.role == "student",
        OrganizationMembership.is_active.is_(True),
        OrganizationMembership.ended_at.is_(None),
    ))
    if org is None or learner is None or learner.role != "student" or membership is None:
        raise HTTPException(status_code=404, detail="Aktiv təşkilat şagird üzvlüyü tapılmadı")
    consent = db.scalar(
        select(RahatAIGuardianConsent)
        .where(
            RahatAIGuardianConsent.organization_id == organization_id,
            RahatAIGuardianConsent.learner_id == learner_id,
        )
        .with_for_update()
    )
    if consent is None:
        consent = RahatAIGuardianConsent(
            organization_id=organization_id,
            learner_id=learner_id,
            evidence_reference=evidence,
            verified_by=admin.id,
            status="active",
        )
        db.add(consent)
        db.flush()
        record_audit_log(
            db,
            actor_id=admin.id,
            action="rahat_ai.guardian_consent.verify",
            target_type="rahat_ai_guardian_consent",
            target_id=consent.id,
            organization_id=organization_id,
            details={"learner_id": str(learner_id), "evidence_reference": evidence},
        )
    elif consent.status == "revoked":
        if not reason_text:
            raise HTTPException(
                status_code=422,
                detail="Ləğv edilmiş razılığı yenidən aktivləşdirmək üçün səbəb tələb olunur",
            )
        if _normalize_consent_evidence(consent.evidence_reference) == _normalize_consent_evidence(evidence):
            raise HTTPException(
                status_code=409,
                detail="Yenidən təsdiq üçün əvvəlkindən fərqli sübut istinadı tələb olunur",
            )
        previous_evidence = consent.evidence_reference
        consent.evidence_reference = evidence
        consent.verified_by = admin.id
        consent.status = "active"
        consent.revoked_at = None
        consent.verified_at = datetime.now(timezone.utc)
        record_audit_log(
            db,
            actor_id=admin.id,
            action="consent_reapproved",
            target_type="rahat_ai_guardian_consent",
            target_id=consent.id,
            organization_id=organization_id,
            details={
                "learner_id": str(learner_id),
                "previous_evidence_reference": previous_evidence,
                "new_evidence_reference": evidence,
                "reason": reason_text,
            },
        )
    else:
        raise HTTPException(
            status_code=409,
            detail="Razılıq artıq aktivdir; sübutu dəyişmək üçün əvvəlcə razılığı ləğv edin",
        )
    db.commit()
    return {"learner_id": str(learner_id), "consent_status": "active"}


@router.delete("/{organization_id}/ai-pilot/consents/{learner_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_ai_guardian_consent(
    organization_id: uuid.UUID,
    learner_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Response:
    consent = db.scalar(select(RahatAIGuardianConsent).where(
        RahatAIGuardianConsent.organization_id == organization_id,
        RahatAIGuardianConsent.learner_id == learner_id,
        RahatAIGuardianConsent.status == "active",
    ).with_for_update())
    if consent is None:
        raise HTTPException(status_code=404, detail="Aktiv valideyn razılığı tapılmadı")
    consent.status = "revoked"
    consent.revoked_at = datetime.now(timezone.utc)
    record_audit_log(db, actor_id=admin.id, action="rahat_ai.guardian_consent.revoke",
        target_type="rahat_ai_guardian_consent", target_id=consent.id,
        organization_id=organization_id, details={"learner_id": str(learner_id)})
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
