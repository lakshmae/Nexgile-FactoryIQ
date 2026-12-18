from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DocumentVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    version_number: str
    file_name: str
    file_size_bytes: int
    change_summary: Optional[str] = None
    eco_reference: Optional[str] = None
    uploaded_by_id: int
    created_at: datetime
    uploaded_by_name: Optional[str] = None


class DocumentApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    approver_id: int
    decision: str
    comments: Optional[str] = None
    decided_at: datetime
    approver_name: Optional[str] = None


class DocumentApprovalRequest(BaseModel):
    decision: str = Field(..., pattern="^(Submitted|Approved|Rejected)$")
    comments: Optional[str] = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_code: str
    title: str
    category: str
    description: Optional[str] = None
    project_id: Optional[int] = None
    work_order_id: Optional[int] = None
    owner_id: int
    current_version: str
    eco_number: Optional[str] = None
    eco_notes: Optional[str] = None
    status: str
    file_name: str
    mime_type: Optional[str] = None
    file_size_bytes: int
    created_at: datetime
    updated_at: datetime
    owner_name: Optional[str] = None
    project_name: Optional[str] = None
    versions: List[DocumentVersionOut] = Field(default_factory=list)
    approvals: List[DocumentApprovalOut] = Field(default_factory=list)


class CommentCreate(BaseModel):
    project_id: Optional[int] = None
    entity_type: str = "project"
    entity_id: Optional[int] = None
    content: str = Field(..., min_length=1)
    mentions: Optional[str] = None


class CommentOut(CommentCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_id: int
    author_name: Optional[str] = None
    author_role: Optional[str] = None
    attachment_name: Optional[str] = None
    created_at: datetime


class KnowledgeArticleCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    category: str = "Manufacturing Procedure"
    content: str = Field(..., min_length=5)
    tags: Optional[str] = None
    is_published: bool = True


class KnowledgeArticleUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[str] = None
    is_published: Optional[bool] = None


class KnowledgeArticleOut(KnowledgeArticleCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_id: int
    author_name: Optional[str] = None
    views_count: int
    created_at: datetime
    updated_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    target_role: Optional[str] = None
    title: str
    message: str
    category: str
    severity: str
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[int] = None
    link_path: Optional[str] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime
