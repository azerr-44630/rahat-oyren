import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import get_active_org_roles, get_current_user, get_db, require_org_role
from app.models import OrganizationDocument, User
from app.schemas import OrganizationDocumentCreate, OrganizationDocumentRead

router = APIRouter(tags=["documents"])


@router.post(
    "/api/v1/organizations/{organization_id}/documents",
    response_model=OrganizationDocumentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_organization_document(
    organization_id: uuid.UUID,
    payload: OrganizationDocumentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationDocument:
    require_org_role(organization_id, ("director", "deputy"), current_user, db)
    doc = OrganizationDocument(
        organization_id=organization_id,
        created_by=current_user.id,
        doc_type=payload.doc_type,
        title=payload.title.strip(),
        content=payload.content,
        file_url=payload.file_url,
        audience=payload.audience,
    )
    db.add(doc)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="document.create",
        target_type="organization_document",
        target_id=doc.id,
        organization_id=organization_id,
        details={"doc_type": doc.doc_type, "audience": doc.audience, "title": doc.title},
    )
    db.commit()
    db.refresh(doc)
    return doc


@router.get(
    "/api/v1/organizations/{organization_id}/documents",
    response_model=list[OrganizationDocumentRead],
)
def list_organization_documents(
    organization_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OrganizationDocument]:
    if current_user.role == "admin":
        return list(
            db.scalars(
                select(OrganizationDocument)
                .where(OrganizationDocument.organization_id == organization_id)
                .order_by(OrganizationDocument.created_at.desc())
            ).all()
        )

    roles = get_active_org_roles(current_user.id, organization_id, db)
    if not roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu təşkilata giriş icazəniz yoxdur",
        )

    allowed_audiences = ["all"]
    if roles.intersection({"director", "deputy", "teacher"}):
        allowed_audiences.append("teachers")
    if roles.intersection({"director", "deputy"}):
        allowed_audiences.append("leadership")

    stmt = (
        select(OrganizationDocument)
        .where(
            OrganizationDocument.organization_id == organization_id,
            OrganizationDocument.audience.in_(allowed_audiences),
        )
        .order_by(OrganizationDocument.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.delete(
    "/api/v1/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_organization_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    doc = db.get(OrganizationDocument, document_id)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Sənəd tapılmadı"
        )

    caller_roles = require_org_role(
        doc.organization_id, ("director", "deputy"), current_user, db
    )
    is_admin_or_director = (
        current_user.role == "admin" or "director" in caller_roles
    )
    if not is_admin_or_director and doc.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Müavin yalnız öz əlavə etdiyi sənədi silə bilər",
        )

    org_id = doc.organization_id
    doc_type = doc.doc_type
    db.delete(doc)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="document.delete",
        target_type="organization_document",
        target_id=document_id,
        organization_id=org_id,
        details={"doc_type": doc_type},
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
