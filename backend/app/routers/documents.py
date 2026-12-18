from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import (
    INTERNAL_ROLES,
    ROLE_ENGINEERING_MANAGER,
    ROLE_PROJECT_MANAGER,
    ROLE_QUALITY_MANAGER,
    ROLE_SUPER_ADMIN,
    ensure_customer_access,
    is_customer_user,
    require_roles,
)
from app.models.document import Comment, Document, DocumentApproval, DocumentVersion
from app.models.project import Project
from app.models.user import User
from app.schemas.document import (
    CommentCreate,
    CommentOut,
    DocumentApprovalOut,
    DocumentApprovalRequest,
    DocumentOut,
    DocumentVersionOut,
)
from app.services.notification_service import notify_roles
from app.utils.file_upload import PREVIEWABLE_EXTENSIONS, resolve_upload_path, save_upload_file
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api", tags=["Documents & Collaboration"])


def _serialize_doc(d: Document) -> DocumentOut:
    return DocumentOut(
        id=d.id,
        document_code=d.document_code,
        title=d.title,
        category=d.category,
        description=d.description,
        project_id=d.project_id,
        work_order_id=d.work_order_id,
        owner_id=d.owner_id,
        current_version=d.current_version,
        eco_number=d.eco_number,
        eco_notes=d.eco_notes,
        status=d.status,
        file_name=d.file_name,
        mime_type=d.mime_type,
        file_size_bytes=d.file_size_bytes,
        created_at=d.created_at,
        updated_at=d.updated_at,
        owner_name=d.owner.full_name if d.owner else None,
        project_name=d.project.name if d.project else None,
        versions=[
            DocumentVersionOut(
                id=v.id,
                document_id=v.document_id,
                version_number=v.version_number,
                file_name=v.file_name,
                file_size_bytes=v.file_size_bytes,
                change_summary=v.change_summary,
                eco_reference=v.eco_reference,
                uploaded_by_id=v.uploaded_by_id,
                created_at=v.created_at,
                uploaded_by_name=v.uploaded_by.full_name if v.uploaded_by else None,
            )
            for v in sorted(d.versions, key=lambda x: x.id, reverse=True)
        ],
        approvals=[
            DocumentApprovalOut(
                id=a.id,
                document_id=a.document_id,
                approver_id=a.approver_id,
                decision=a.decision,
                comments=a.comments,
                decided_at=a.decided_at,
                approver_name=a.approver.full_name if a.approver else None,
            )
            for a in sorted(d.approvals, key=lambda x: x.id, reverse=True)
        ],
    )


@router.get("/documents")
def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    project_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Document)
        .outerjoin(Project, Document.project_id == Project.id)
        .options(
            joinedload(Document.owner),
            joinedload(Document.project),
            joinedload(Document.versions).joinedload(DocumentVersion.uploaded_by),
            joinedload(Document.approvals).joinedload(DocumentApproval.approver),
        )
    )
    if is_customer_user(current_user):
        query = query.filter(
            Project.customer_id == current_user.customer_id,
            Document.status == "Approved",
        )
    if category:
        query = query.filter(Document.category == category)
    if status_filter:
        query = query.filter(Document.status == status_filter)
    if project_id is not None:
        query = query.filter(Document.project_id == project_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Document.title.ilike(term))
            | (Document.document_code.ilike(term))
            | (Document.eco_number.ilike(term))
        )
    query = query.order_by(Document.id.desc())
    return paginate_query(query, page, page_size, _serialize_doc)


@router.post("/documents/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    title: str = Form(...),
    category: str = Form(...),
    description: Optional[str] = Form(None),
    project_id: Optional[int] = Form(None),
    work_order_id: Optional[int] = Form(None),
    version_number: str = Form("1.0"),
    eco_number: Optional[str] = Form(None),
    eco_notes: Optional[str] = Form(None),
    status_value: str = Form("Draft"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    saved = await save_upload_file(file, subfolder="documents")
    doc = Document(
        document_code=f"DOC-{uuid.uuid4().hex[:6].upper()}",
        title=title.strip(),
        category=category.strip(),
        description=description,
        project_id=project_id,
        work_order_id=work_order_id,
        owner_id=current_user.id,
        current_version=version_number,
        eco_number=eco_number,
        eco_notes=eco_notes,
        status=status_value,
        file_name=saved["file_name"],
        stored_file_name=saved["stored_file_name"],
        file_path=saved["file_path"],
        mime_type=saved["mime_type"],
        file_size_bytes=saved["file_size_bytes"],
    )
    db.add(doc)
    db.flush()

    db.add(
        DocumentVersion(
            document_id=doc.id,
            version_number=version_number,
            file_name=saved["file_name"],
            stored_file_name=saved["stored_file_name"],
            file_path=saved["file_path"],
            file_size_bytes=saved["file_size_bytes"],
            change_summary="Initial upload",
            eco_reference=eco_number,
            uploaded_by_id=current_user.id,
        )
    )
    db.commit()

    if status_value == "Pending Approval":
        notify_roles(
            db,
            ["Engineering Manager", "Quality Manager", "Project Manager"],
            title=f"Document Approval Requested: {doc.title}",
            message=f"{current_user.full_name} submitted {doc.document_code} ({doc.category}) for approval.",
            category="document_approval",
            severity="info",
            related_entity_type="document",
            related_entity_id=doc.id,
            link_path=f"/documents/{doc.id}",
        )

    doc = (
        db.query(Document)
        .options(
            joinedload(Document.owner),
            joinedload(Document.project),
            joinedload(Document.versions).joinedload(DocumentVersion.uploaded_by),
            joinedload(Document.approvals).joinedload(DocumentApproval.approver),
        )
        .filter(Document.id == doc.id)
        .first()
    )
    return _serialize_doc(doc)


@router.post("/documents/{doc_id}/revisions", response_model=DocumentOut)
async def upload_document_revision(
    doc_id: int,
    version_number: str = Form(...),
    change_summary: str = Form(...),
    eco_reference: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    saved = await save_upload_file(file, subfolder="documents")

    doc.current_version = version_number
    doc.file_name = saved["file_name"]
    doc.stored_file_name = saved["stored_file_name"]
    doc.file_path = saved["file_path"]
    doc.mime_type = saved["mime_type"]
    doc.file_size_bytes = saved["file_size_bytes"]
    if eco_reference:
        doc.eco_number = eco_reference
    doc.status = "Pending Approval"

    db.add(
        DocumentVersion(
            document_id=doc.id,
            version_number=version_number,
            file_name=saved["file_name"],
            stored_file_name=saved["stored_file_name"],
            file_path=saved["file_path"],
            file_size_bytes=saved["file_size_bytes"],
            change_summary=change_summary,
            eco_reference=eco_reference,
            uploaded_by_id=current_user.id,
        )
    )
    db.commit()

    doc = (
        db.query(Document)
        .options(
            joinedload(Document.owner),
            joinedload(Document.project),
            joinedload(Document.versions).joinedload(DocumentVersion.uploaded_by),
            joinedload(Document.approvals).joinedload(DocumentApproval.approver),
        )
        .filter(Document.id == doc_id)
        .first()
    )
    return _serialize_doc(doc)


@router.get("/documents/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .options(
            joinedload(Document.owner),
            joinedload(Document.project),
            joinedload(Document.versions).joinedload(DocumentVersion.uploaded_by),
            joinedload(Document.approvals).joinedload(DocumentApproval.approver),
        )
        .filter(Document.id == doc_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if is_customer_user(current_user):
        ensure_customer_access(doc.project.customer_id if doc.project else None, current_user)
        if doc.status != "Approved":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Document is not approved for customer view.")
    return _serialize_doc(doc)


@router.get("/documents/{doc_id}/download")
def download_document(
    doc_id: int,
    preview: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).options(joinedload(Document.project)).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if is_customer_user(current_user):
        ensure_customer_access(doc.project.customer_id if doc.project else None, current_user)
        if doc.status != "Approved":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Document is not approved for customer download.")

    file_path = resolve_upload_path(doc.file_path)
    ext = Path(doc.file_name).suffix.lower()
    if preview and ext in PREVIEWABLE_EXTENSIONS:
        return FileResponse(path=file_path, media_type=doc.mime_type or "application/octet-stream")
    return FileResponse(path=file_path, filename=doc.file_name, media_type=doc.mime_type or "application/octet-stream")


@router.post("/documents/{doc_id}/approve", response_model=DocumentOut)
def approve_or_reject_document(
    doc_id: int,
    payload: DocumentApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    role_name = current_user.role.name if current_user.role else ""
    if payload.decision in ("Approved", "Rejected") and role_name not in (
        ROLE_SUPER_ADMIN,
        ROLE_ENGINEERING_MANAGER,
        ROLE_PROJECT_MANAGER,
        ROLE_QUALITY_MANAGER,
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to approve/reject documents.")
    if is_customer_user(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Customers cannot submit or approve internal documents.")

    doc.status = "Pending Approval" if payload.decision == "Submitted" else payload.decision
    db.add(
        DocumentApproval(
            document_id=doc.id,
            approver_id=current_user.id,
            decision=payload.decision,
            comments=payload.comments,
            decided_at=datetime.now(timezone.utc),
        )
    )
    db.commit()

    if payload.decision == "Submitted":
        notify_roles(
            db,
            ["Engineering Manager", "Quality Manager", "Project Manager"],
            title=f"Document Submitted for Approval: {doc.document_code}",
            message=f"{doc.title} v{doc.current_version} awaits review.",
            category="document_approval",
            severity="info",
            related_entity_type="document",
            related_entity_id=doc.id,
            link_path=f"/documents/{doc.id}",
        )

    doc = (
        db.query(Document)
        .options(
            joinedload(Document.owner),
            joinedload(Document.project),
            joinedload(Document.versions).joinedload(DocumentVersion.uploaded_by),
            joinedload(Document.approvals).joinedload(DocumentApproval.approver),
        )
        .filter(Document.id == doc_id)
        .first()
    )
    return _serialize_doc(doc)


@router.get("/comments")
def list_comments(
    project_id: Optional[int] = None,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Comment)
        .outerjoin(Project, Comment.project_id == Project.id)
        .options(joinedload(Comment.author).joinedload(User.role))
    )
    if is_customer_user(current_user):
        query = query.filter(Project.customer_id == current_user.customer_id)
    if project_id is not None:
        query = query.filter(Comment.project_id == project_id)
    if entity_type:
        query = query.filter(Comment.entity_type == entity_type)
    if entity_id is not None:
        query = query.filter(Comment.entity_id == entity_id)
    if search:
        query = query.filter(Comment.content.ilike(f"%{search.strip()}%"))
    rows = query.order_by(Comment.id.desc()).limit(100).all()
    return [
        CommentOut(
            id=c.id,
            project_id=c.project_id,
            entity_type=c.entity_type,
            entity_id=c.entity_id,
            content=c.content,
            mentions=c.mentions,
            author_id=c.author_id,
            author_name=c.author.full_name if c.author else None,
            author_role=c.author.role.name if c.author and c.author.role else None,
            attachment_name=c.attachment_name,
            created_at=c.created_at,
        )
        for c in rows
    ]


@router.post("/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def create_comment(
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.project_id:
        project = db.query(Project).filter(Project.id == payload.project_id).first()
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        ensure_customer_access(project.customer_id, current_user)

    comment = Comment(
        project_id=payload.project_id,
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        author_id=current_user.id,
        content=payload.content,
        mentions=payload.mentions,
    )
    db.add(comment)
    db.commit()
    comment = (
        db.query(Comment)
        .options(joinedload(Comment.author).joinedload(User.role))
        .filter(Comment.id == comment.id)
        .first()
    )
    return CommentOut(
        id=comment.id,
        project_id=comment.project_id,
        entity_type=comment.entity_type,
        entity_id=comment.entity_id,
        content=comment.content,
        mentions=comment.mentions,
        author_id=comment.author_id,
        author_name=comment.author.full_name if comment.author else None,
        author_role=comment.author.role.name if comment.author and comment.author.role else None,
        attachment_name=comment.attachment_name,
        created_at=comment.created_at,
    )
