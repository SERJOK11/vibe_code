from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional, List
from app.database import get_db
from app.models.user import User
from app.models.document import Document, DocMLMeta
from app.models.reference import ConfidentialityLevel, CopyrightStatus
from app.routers.auth import get_current_user
from app.services.document_filters import apply_document_filters, apply_role_visibility

router = APIRouter()


class SearchResponse(BaseModel):
    id: str
    owner_id: str
    title: str
    description: Optional[str]
    author: Optional[str]
    year: Optional[int]
    discipline: Optional[str]
    keywords: Optional[List[str]]
    status: str
    conf_level: str
    copyright: str
    owner: str
    file_size: int
    version: int
    confidence: float
    rank: float


@router.get("/", response_model=List[SearchResponse])
async def search_documents(
    q: str = Query(..., min_length=1, description="Поисковый запрос"),
    status: Optional[str] = None,
    discipline: Optional[str] = None,
    year: Optional[int] = None,
    conf_level: Optional[str] = None,
    tag: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(
            Document,
            DocMLMeta,
            func.ts_rank(Document.fts_search, func.plainto_tsquery('russian', q)).label('rank'),
        )
        .outerjoin(DocMLMeta, Document.id == DocMLMeta.doc_id)
        .where(Document.fts_search.match(q, postgresql_regconfig='russian'))
    )

    if status and status != "draft":
        query = query.where(Document.status == status)

    base = select(Document.id).where(Document.fts_search.match(q, postgresql_regconfig='russian'))
    base = await apply_role_visibility(base, current_user, db, status)
    if base is None:
        return []
    base = apply_document_filters(base, discipline, year, conf_level, tag)
    visible_ids = (await db.execute(base)).scalars().all()
    if not visible_ids:
        return []
    query = query.where(Document.id.in_(visible_ids))

    query = query.order_by(func.ts_rank(Document.fts_search, func.plainto_tsquery('russian', q)).desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    rows = result.all()

    if not rows:
        return []

    owner_ids = list({doc.owner_id for doc, ml, rank in rows})
    level_ids = list({doc.conf_level_id for doc, ml, rank in rows})
    copyright_ids = list({doc.copyright_id for doc, ml, rank in rows})

    owners_result = await db.execute(
        select(User.id, User.full_name, User.username).where(User.id.in_(owner_ids))
    )
    owners = {r.id: (r.full_name or r.username) for r in owners_result.all()}

    levels_result = await db.execute(
        select(ConfidentialityLevel.id, ConfidentialityLevel.code).where(ConfidentialityLevel.id.in_(level_ids))
    )
    levels = {r.id: r.code for r in levels_result.all()}

    copyrights_result = await db.execute(
        select(CopyrightStatus.id, CopyrightStatus.code).where(CopyrightStatus.id.in_(copyright_ids))
    )
    copyrights = {r.id: r.code for r in copyrights_result.all()}

    return [
        SearchResponse(
            id=str(doc.id),
            owner_id=str(doc.owner_id),
            title=doc.title,
            description=doc.description,
            author=ml.author if ml else None,
            year=ml.year if ml else None,
            discipline=ml.discipline if ml else None,
            keywords=ml.keywords if ml and ml.keywords else None,
            status=doc.status,
            conf_level=levels.get(doc.conf_level_id, 'PUBLIC'),
            copyright=copyrights.get(doc.copyright_id, 'NO_COPY'),
            owner=owners.get(doc.owner_id, ''),
            file_size=doc.file_size,
            version=doc.version,
            confidence=ml.confidence_scores.get('discipline', 0.0) if ml and ml.confidence_scores else 0.0,
            rank=float(rank),
        )
        for doc, ml, rank in rows
    ]


@router.get("/suggest")
async def suggest_search(
    q: str = Query(..., min_length=2),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = current_user.role.name
    query = (
        select(Document.title)
        .join(ConfidentialityLevel, Document.conf_level_id == ConfidentialityLevel.id)
        .where(Document.title.ilike(f'%{q}%'))
        .where(Document.status == "published")
    )

    if role == "student":
        from app.services.access_control import get_granted_doc_ids
        granted_doc_ids = await get_granted_doc_ids(current_user.id, db)
        if not granted_doc_ids:
            return {"suggestions": []}
        query = query.where(Document.id.in_(granted_doc_ids))
    elif role == "teacher":
        query = query.where(ConfidentialityLevel.min_clearance <= current_user.role.clearance_level)
    elif role not in ("admin", "methodist"):
        return {"suggestions": []}

    query = query.limit(10)

    result = await db.execute(query)
    titles = [row[0] for row in result.all()]

    return {"suggestions": titles}
