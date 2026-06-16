import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.models.document import Document
from app.models.access import DocumentAccess


def is_document_restricted(doc: Document, user: User) -> bool:
    """Документ требует явной выдачи доступа (min_clearance >= clearance пользователя)."""
    return doc.conf_level.min_clearance >= user.role.clearance_level


async def get_granted_doc_ids(user_id: uuid.UUID, db: AsyncSession) -> set:
    """ID документов с индивидуально выданным доступом."""
    result = await db.execute(
        select(DocumentAccess.doc_id).where(DocumentAccess.user_id == user_id)
    )
    return {row[0] for row in result.all()}


async def has_granted_access(user: User, doc_id: uuid.UUID, db: AsyncSession) -> bool:
    result = await db.execute(
        select(DocumentAccess.id).where(
            DocumentAccess.doc_id == doc_id,
            DocumentAccess.user_id == user.id,
        )
    )
    return result.scalar_one_or_none() is not None


def can_download_document(user: User, doc: Document, granted: bool) -> bool:
    role = user.role.name
    if role in ("admin", "methodist"):
        return True
    if doc.owner_id == user.id:
        return True
    restricted = is_document_restricted(doc, user)
    if role == "teacher":
        return granted or not restricted
    if role == "student":
        return granted
    return False


def can_view_content(user: User, doc: Document, granted: bool) -> bool:
    return can_download_document(user, doc, granted)


async def teacher_can_manage_access(user: User, doc: Document, db: AsyncSession) -> bool:
    """Может ли преподаватель выдавать/одобрять доступ к документу."""
    if user.role.name in ("admin", "methodist"):
        return True
    if doc.owner_id == user.id:
        return True
    if await has_granted_access(user, doc.id, db):
        return True
    return not is_document_restricted(doc, user)
