import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import (
    get_active_org_roles,
    get_active_organization,
    get_class_for_user,
    get_current_user,
    get_db,
    require_class_manager,
    require_org_role,
)
from app.models import ClassMember, Classroom, OrganizationMembership, User
from app.rate_limit import consume_rate_limit
from app.schemas import (
    ClassCreate,
    ClassGradeUpdate,
    ClassJoinByCode,
    ClassMemberAdd,
    ClassRead,
)

router = APIRouter(prefix="/api/v1/classes", tags=["classes"])


def _class_read_for_user(classroom: Classroom, current_user: User) -> ClassRead:
    result = ClassRead.model_validate(classroom)
    if current_user.role == "student":
        result.join_code = None
    return result


def _generate_join_code() -> str:
    return secrets.token_hex(8).upper()


@router.post("", response_model=ClassRead, status_code=status.HTTP_201_CREATED)
def create_class(
    payload: ClassCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Classroom:
    caller_roles = require_org_role(
        payload.organization_id,
        ("director", "deputy", "teacher"),
        current_user,
        db,
    )

    is_leader_or_admin = (
        current_user.role == "admin"
        or bool(caller_roles.intersection({"director", "deputy"}))
    )

    assigned_teacher_id = payload.teacher_id
    if not is_leader_or_admin:
        if assigned_teacher_id is not None and assigned_teacher_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Müəllim başqa müəllim adına sinif yarada bilməz",
            )
        assigned_teacher_id = current_user.id

    if assigned_teacher_id is not None:
        teacher_user = db.get(User, assigned_teacher_id)
        if teacher_user is None or not teacher_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Təyin edilən müəllim tapılmadı",
            )
        if teacher_user.role != "teacher":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Sinif müəllimi yalnız müəllim hesabından seçilə bilər",
            )
        teacher_org_roles = get_active_org_roles(
            assigned_teacher_id, payload.organization_id, db
        )
        if "teacher" not in teacher_org_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Təyin edilən şəxs bu təşkilatda aktiv müəllim deyil",
            )

    code = (payload.join_code or _generate_join_code()).strip().upper()
    existing_code = db.scalar(select(Classroom).where(Classroom.join_code == code))
    if existing_code is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu qoşulma kodu artıq istifadə olunur",
        )

    classroom = Classroom(
        organization_id=payload.organization_id,
        created_by=current_user.id,
        teacher_id=assigned_teacher_id,
        name=payload.name.strip(),
        grade_level=payload.grade_level,
        description=payload.description,
        join_code=code,
    )
    db.add(classroom)
    db.flush()

    if assigned_teacher_id is not None:
        db.add(
            ClassMember(
                class_id=classroom.id,
                user_id=assigned_teacher_id,
                role="teacher",
            )
        )

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="class.create",
        target_type="class",
        target_id=classroom.id,
        organization_id=classroom.organization_id,
        details={
            "name": classroom.name,
            "grade_level": classroom.grade_level,
            "teacher_id": str(assigned_teacher_id) if assigned_teacher_id else None,
        },
    )
    db.commit()
    db.refresh(classroom)
    return classroom


@router.post("/join", response_model=ClassRead, status_code=status.HTTP_200_OK)
def join_class_by_code(
    payload: ClassJoinByCode,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClassRead:
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Qoşulma kodundan yalnız şagird hesabı istifadə edə bilər",
        )
    if not current_user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sinifə qoşulmazdan əvvəl e-poçtunuzu təsdiqləyin",
        )
    if not consume_rate_limit(
        db,
        scope="class_join_code",
        identity=str(current_user.id),
        limit=10,
        window_seconds=600,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Çox sayda qoşulma cəhdi. Bir qədər sonra yenidən yoxlayın.",
        )

    code = payload.join_code.strip().upper()
    classroom = db.scalar(
        select(Classroom)
        .where(
            Classroom.join_code == code,
            Classroom.is_archived.is_(False),
        )
        .with_for_update()
    )
    if classroom is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aktiv sinif tapılmadı",
        )

    # Serialize joins by the same student to avoid duplicate active school memberships.
    db.scalar(select(User).where(User.id == current_user.id).with_for_update())

    if classroom.organization_id is not None:
        get_active_organization(classroom.organization_id, db)
        membership = db.scalar(
            select(OrganizationMembership)
            .where(
                OrganizationMembership.organization_id == classroom.organization_id,
                OrganizationMembership.user_id == current_user.id,
                OrganizationMembership.is_active.is_(True),
                OrganizationMembership.ended_at.is_(None),
            )
            .with_for_update()
        )
        if membership is not None and membership.role != "student":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu təşkilatda şagird üzvlüyü ilə qoşulmaq mümkün deyil",
            )
        if membership is None:
            db.add(
                OrganizationMembership(
                    organization_id=classroom.organization_id,
                    user_id=current_user.id,
                    role="student",
                    is_active=True,
                )
            )

    existing_member = db.scalar(
        select(ClassMember).where(
            ClassMember.class_id == classroom.id,
            ClassMember.user_id == current_user.id,
        )
    )
    if existing_member is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Siz artıq bu sinfin üzvüsünüz",
        )

    member = ClassMember(
        class_id=classroom.id,
        user_id=current_user.id,
        role="student",
    )
    db.add(member)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="class_member.join_by_code",
        target_type="class_member",
        target_id=member.id,
        organization_id=classroom.organization_id,
        details={"class_id": str(classroom.id), "role": "student"},
    )
    db.commit()
    db.refresh(classroom)
    return _class_read_for_user(classroom, current_user)


@router.get("", response_model=list[ClassRead])
def list_classes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ClassRead]:
    if current_user.role == "admin":
        return [ClassRead.model_validate(item) for item in db.scalars(select(Classroom)).all()]

    leader_org_ids = (
        select(OrganizationMembership.organization_id)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            OrganizationMembership.role.in_(("director", "deputy")),
            User.role == "teacher",
        )
    )
    member_class_ids = select(ClassMember.class_id).where(
        ClassMember.user_id == current_user.id
    )
    active_user_org_ids = (
        select(OrganizationMembership.organization_id)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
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
    )

    stmt = (
        select(Classroom)
        .where(
            or_(
                Classroom.organization_id.in_(leader_org_ids),
                (
                    Classroom.id.in_(member_class_ids)
                    & or_(
                        Classroom.organization_id.is_(None),
                        Classroom.organization_id.in_(active_user_org_ids),
                    )
                ),
                (
                    (Classroom.teacher_id == current_user.id)
                    & or_(
                        Classroom.organization_id.is_(None),
                        Classroom.organization_id.in_(active_user_org_ids),
                    )
                ),
            )
        )
        .distinct()
    )
    classrooms = list(db.scalars(stmt).all())
    return [_class_read_for_user(item, current_user) for item in classrooms]


@router.get("/{class_id}", response_model=ClassRead)
def get_class(
    class_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClassRead:
    classroom = get_class_for_user(class_id, current_user, db)
    return _class_read_for_user(classroom, current_user)


@router.patch("/{class_id}", response_model=ClassRead)
def update_class_grade(
    class_id: uuid.UUID,
    payload: ClassGradeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClassRead:
    classroom = require_class_manager(class_id, current_user, db)
    if "grade_level" not in payload.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Sinif səviyyəsi sahəsi göndərilməlidir",
        )
    previous_grade = classroom.grade_level
    classroom.grade_level = payload.grade_level
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="class.grade_level.update",
        target_type="class",
        target_id=classroom.id,
        organization_id=classroom.organization_id,
        details={
            "previous_grade_level": previous_grade,
            "grade_level": classroom.grade_level,
        },
    )
    db.commit()
    db.refresh(classroom)
    return _class_read_for_user(classroom, current_user)


@router.post("/{class_id}/members", status_code=status.HTTP_201_CREATED)
def add_member(
    class_id: uuid.UUID,
    payload: ClassMemberAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    classroom = require_class_manager(class_id, current_user, db)
    target_user = db.get(User, payload.user_id)
    if target_user is None or not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="İstifadəçi tapılmadı"
        )
    if target_user.role != payload.role:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Sinif üzvünün rolu hesabın əsas rolu ilə uyğun gəlmir",
        )

    if classroom.organization_id is not None:
        target_org_roles = get_active_org_roles(
            payload.user_id, classroom.organization_id, db
        )
        if not target_org_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="İstifadəçi bu sinfin təşkilatının aktiv üzvü deyil",
            )
        if payload.role == "teacher" and "teacher" not in target_org_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Müəllim kimi təyin edilən şəxsin təşkilatda aktiv müəllim rolu olmalıdır",
            )

    existing = db.scalar(
        select(ClassMember).where(
            ClassMember.class_id == class_id,
            ClassMember.user_id == payload.user_id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="İstifadəçi artıq sinifdədir"
        )

    member = ClassMember(class_id=class_id, user_id=payload.user_id, role=payload.role)
    db.add(member)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="class_member.add",
        target_type="class_member",
        target_id=member.id,
        organization_id=classroom.organization_id,
        details={
            "class_id": str(class_id),
            "user_id": str(payload.user_id),
            "role": payload.role,
        },
    )
    db.commit()
    return {
        "class_id": str(class_id),
        "user_id": str(payload.user_id),
        "role": payload.role,
        "status": "added",
    }


@router.delete("/{class_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    class_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    classroom = require_class_manager(class_id, current_user, db)
    db.execute(
        delete(ClassMember).where(
            ClassMember.class_id == class_id,
            ClassMember.user_id == user_id,
        )
    )
    if classroom.teacher_id == user_id:
        classroom.teacher_id = None
        db.add(classroom)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="class_member.remove",
        target_type="class_member",
        target_id=None,
        organization_id=classroom.organization_id,
        details={"class_id": str(class_id), "user_id": str(user_id)},
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
