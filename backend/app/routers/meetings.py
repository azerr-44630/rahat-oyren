import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import get_active_org_roles, get_current_user, get_db, require_org_role
from app.models import MeetingRoom, MeetingRoomParticipant, User
from app.schemas import (
    MeetingParticipantInvite,
    MeetingParticipantRead,
    MeetingParticipantRespond,
    MeetingRoomCreate,
    MeetingRoomRead,
)

router = APIRouter(tags=["meetings"])


@router.post(
    "/api/v1/organizations/{organization_id}/meetings",
    response_model=MeetingRoomRead,
    status_code=status.HTTP_201_CREATED,
)
def create_meeting_room(
    organization_id: uuid.UUID,
    payload: MeetingRoomCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeetingRoom:
    require_org_role(organization_id, ("director",), current_user, db)
    room = MeetingRoom(
        organization_id=organization_id,
        created_by=current_user.id,
        title=payload.title.strip(),
        description=payload.description,
        meeting_url=payload.meeting_url,
        scheduled_at=payload.scheduled_at,
    )
    db.add(room)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="meeting.create",
        target_type="meeting_room",
        target_id=room.id,
        organization_id=organization_id,
        details={"title": room.title},
    )
    db.commit()
    db.refresh(room)
    return room


@router.get(
    "/api/v1/organizations/{organization_id}/meetings",
    response_model=list[MeetingRoomRead],
)
def list_meeting_rooms(
    organization_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MeetingRoom]:
    if current_user.role == "admin":
        return list(
            db.scalars(
                select(MeetingRoom).where(MeetingRoom.organization_id == organization_id)
            ).all()
        )

    roles = get_active_org_roles(current_user.id, organization_id, db)
    if not roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu təşkilata giriş icazəniz yoxdur",
        )

    if "director" in roles:
        return list(
            db.scalars(
                select(MeetingRoom).where(MeetingRoom.organization_id == organization_id)
            ).all()
        )

    stmt = (
        select(MeetingRoom)
        .join(
            MeetingRoomParticipant,
            MeetingRoomParticipant.meeting_room_id == MeetingRoom.id,
        )
        .where(
            MeetingRoom.organization_id == organization_id,
            MeetingRoomParticipant.user_id == current_user.id,
        )
    )
    return list(db.scalars(stmt).all())


@router.post(
    "/api/v1/meetings/{meeting_id}/participants",
    response_model=MeetingParticipantRead,
    status_code=status.HTTP_201_CREATED,
)
def invite_meeting_participant(
    meeting_id: uuid.UUID,
    payload: MeetingParticipantInvite,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeetingRoomParticipant:
    room = db.get(MeetingRoom, meeting_id)
    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="İclas otağı tapılmadı"
        )
    require_org_role(room.organization_id, ("director",), current_user, db)

    target_user = db.get(User, payload.user_id)
    if target_user is None or not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="İstifadəçi tapılmadı"
        )

    target_roles = get_active_org_roles(payload.user_id, room.organization_id, db)
    if not target_roles.intersection({"teacher", "deputy"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Yalnız bu təşkilatın aktiv müəllim və ya müavinləri iclasa çağırıla bilər",
        )

    existing = db.scalar(
        select(MeetingRoomParticipant).where(
            MeetingRoomParticipant.meeting_room_id == meeting_id,
            MeetingRoomParticipant.user_id == payload.user_id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="İstifadəçi artıq bu iclasa çağırılıb",
        )

    participant = MeetingRoomParticipant(
        meeting_room_id=meeting_id,
        user_id=payload.user_id,
        invited_by=current_user.id,
        status="invited",
    )
    db.add(participant)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="meeting.invite",
        target_type="meeting_room_participant",
        target_id=participant.id,
        organization_id=room.organization_id,
        details={"meeting_room_id": str(meeting_id), "user_id": str(payload.user_id)},
    )
    db.commit()
    db.refresh(participant)
    return participant


@router.patch(
    "/api/v1/meetings/{meeting_id}/participants/me",
    response_model=MeetingParticipantRead,
)
def respond_to_meeting(
    meeting_id: uuid.UUID,
    payload: MeetingParticipantRespond,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeetingRoomParticipant:
    room = db.get(MeetingRoom, meeting_id)
    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="İclas otağı tapılmadı"
        )
    if current_user.role != "admin":
        roles = get_active_org_roles(current_user.id, room.organization_id, db)
        if not roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bu təşkilata giriş icazəniz yoxdur",
            )

    participant = db.scalar(
        select(MeetingRoomParticipant).where(
            MeetingRoomParticipant.meeting_room_id == meeting_id,
            MeetingRoomParticipant.user_id == current_user.id,
        )
    )
    if participant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bu iclasa dəvətiniz tapılmadı",
        )

    participant.status = payload.status
    db.add(participant)
    db.commit()
    db.refresh(participant)
    return participant
