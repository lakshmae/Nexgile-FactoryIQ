from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import INTERNAL_ROLES, is_customer_user, require_roles
from app.models.document import KnowledgeArticle
from app.models.user import User
from app.schemas.document import KnowledgeArticleCreate, KnowledgeArticleOut, KnowledgeArticleUpdate
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/knowledge", tags=["Knowledge Base"])


def _serialize_article(a: KnowledgeArticle) -> KnowledgeArticleOut:
    return KnowledgeArticleOut(
        id=a.id,
        title=a.title,
        category=a.category,
        content=a.content,
        tags=a.tags,
        is_published=a.is_published,
        author_id=a.author_id,
        author_name=a.author.full_name if a.author else None,
        views_count=a.views_count,
        created_at=a.created_at,
        updated_at=a.updated_at,
    )


@router.get("")
def list_knowledge_articles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(KnowledgeArticle).options(joinedload(KnowledgeArticle.author))
    if is_customer_user(current_user):
        query = query.filter(KnowledgeArticle.is_published.is_(True), KnowledgeArticle.category == "FAQ")
    if category:
        query = query.filter(KnowledgeArticle.category == category)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (KnowledgeArticle.title.ilike(term))
            | (KnowledgeArticle.content.ilike(term))
            | (KnowledgeArticle.tags.ilike(term))
        )
    query = query.order_by(KnowledgeArticle.id.desc())
    return paginate_query(query, page, page_size, _serialize_article)


@router.post("", response_model=KnowledgeArticleOut, status_code=status.HTTP_201_CREATED)
def create_knowledge_article(
    payload: KnowledgeArticleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    article = KnowledgeArticle(**payload.model_dump(), author_id=current_user.id)
    db.add(article)
    db.commit()
    article = (
        db.query(KnowledgeArticle)
        .options(joinedload(KnowledgeArticle.author))
        .filter(KnowledgeArticle.id == article.id)
        .first()
    )
    return _serialize_article(article)


@router.get("/{article_id}", response_model=KnowledgeArticleOut)
def get_knowledge_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    article = (
        db.query(KnowledgeArticle)
        .options(joinedload(KnowledgeArticle.author))
        .filter(KnowledgeArticle.id == article_id)
        .first()
    )
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    article.views_count += 1
    db.commit()
    db.refresh(article)
    return _serialize_article(article)


@router.put("/{article_id}", response_model=KnowledgeArticleOut)
def update_knowledge_article(
    article_id: int,
    payload: KnowledgeArticleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(article, k, v)
    db.commit()
    article = (
        db.query(KnowledgeArticle)
        .options(joinedload(KnowledgeArticle.author))
        .filter(KnowledgeArticle.id == article_id)
        .first()
    )
    return _serialize_article(article)
