from typing import Optional, List
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.document import Document, DocMLMeta
from app.models.reference import ConfidentialityLevel
from app.services.access_control import get_granted_doc_ids


def parse_tags(raw: Optional[str]) -> List[str]:
    if not raw:
        return []
    seen: set[str] = set()
    tags: List[str] = []
    for part in raw.replace(";", ",").split(","):
        tag = part.strip()
        key = tag.lower()
        if tag and key not in seen:
            seen.add(key)
            tags.append(tag)
    return tags[:20]


def apply_document_filters(
    query,
    discipline: Optional[str] = None,
    year: Optional[int] = None,
    conf_level: Optional[str] = None,
    tag: Optional[str] = None,
):
    needs_ml_join = discipline or year is not None or tag
    if needs_ml_join:
        query = query.outerjoin(DocMLMeta, Document.id == DocMLMeta.doc_id)
    if discipline:
        query = query.where(DocMLMeta.discipline.ilike(discipline))
    if year is not None:
        query = query.where(DocMLMeta.year == year)
    if tag:
        query = query.where(DocMLMeta.keywords.contains([tag]))
    if conf_level:
        query = query.where(Document.conf_level_id.in_(
            select(ConfidentialityLevel.id).where(ConfidentialityLevel.code == conf_level)
        ))
    return query


async def apply_role_visibility(query, current_user: User, db: AsyncSession, status_filter: Optional[str]):
    role = current_user.role.name

    if status_filter == "draft":
        status_filter = None

    if role == "admin":
        if status_filter:
            query = query.where(Document.status == status_filter)
    elif role == "methodist":
        if status_filter:
            query = query.where(Document.status == status_filter)
        else:
            query = query.where(or_(
                Document.status == "published",
                Document.status == "pending",
                Document.owner_id == current_user.id,
            ))
    elif role == "teacher":
        if status_filter:
            query = query.where(Document.status == status_filter)
        else:
            query = query.where(or_(
                Document.status == "published",
                Document.owner_id == current_user.id,
            ))
    elif role == "student":
        granted_doc_ids = await get_granted_doc_ids(current_user.id, db)
        if not granted_doc_ids:
            return None
        query = query.where(
            Document.status == "published",
            Document.id.in_(granted_doc_ids),
        )
    else:
        return None

    return query
