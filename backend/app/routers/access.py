from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.document import Document
from app.models.access import AccessRequest, DocumentAccess, Group
from app.routers.auth import get_current_user

router = APIRouter()


async def _check_teacher_has_access(user: User, doc_id: str, db: AsyncSession) -> bool:
    """Проверяет, имеет ли преподаватель доступ к документу."""
    if user.role.name in ["admin", "methodist"]:
        return True

    result = await db.execute(
        select(Document).options(selectinload(Document.conf_level)).where(Document.id == doc_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        return False

    is_restricted = doc.conf_level.min_clearance >= user.role.clearance_level

    # Проверяем individual access
    access_result = await db.execute(
        select(DocumentAccess).where(
            DocumentAccess.doc_id == doc_id,
            DocumentAccess.user_id == user.id,
        )
    )
    if access_result.scalar_one_or_none() is not None:
        return True

    # Проверяем group access
    if user.group_id:
        group_result = await db.execute(
            select(DocumentAccess).where(
                DocumentAccess.doc_id == doc_id,
                DocumentAccess.group_id == user.group_id,
            )
        )
        if group_result.scalar_one_or_none() is not None:
            return True

    return not is_restricted


class AccessRequestCreate(BaseModel):
    doc_id: str
    comment: Optional[str] = None


class AccessRequestResponse(BaseModel):
    id: str
    username: str
    doc_title: str
    status: str
    comment: Optional[str]
    created_at: Optional[datetime]


class GrantAccess(BaseModel):
    doc_id: str
    user_id: Optional[str] = None
    group_id: Optional[str] = None


@router.post("/request")
async def request_access(
    data: AccessRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Document).where(Document.id == data.doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    # Проверяем, нет ли уже активного запроса
    existing = await db.execute(
        select(AccessRequest).where(
            AccessRequest.user_id == current_user.id,
            AccessRequest.doc_id == data.doc_id,
            AccessRequest.status == "pending",
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Запрос уже отправлен")

    request = AccessRequest(
        user_id=current_user.id,
        doc_id=data.doc_id,
        comment=data.comment,
    )
    db.add(request)
    return {"message": "Запрос доступа отправлен"}


@router.get("/requests", response_model=List[AccessRequestResponse])
async def list_access_requests(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    query = (
        select(AccessRequest)
        .options(selectinload(AccessRequest.user), selectinload(AccessRequest.document))
    )
    if status:
        query = query.where(AccessRequest.status == status)

    result = await db.execute(query)
    requests = result.scalars().all()

    return [
        AccessRequestResponse(
            id=str(r.id),
            username=r.user.username,
            doc_title=r.document.title,
            status=r.status,
            comment=r.comment,
            created_at=r.created_at,
        )
        for r in requests
    ]


@router.post("/requests/{request_id}/approve")
async def approve_access_request(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    result = await db.execute(
        select(AccessRequest).where(AccessRequest.id == request_id)
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Запрос не найден")

    # Проверяем, имеет ли одобряющий доступ к документу
    if not await _check_teacher_has_access(current_user, str(req.doc_id), db):
        raise HTTPException(status_code=403, detail="У вас нет доступа к этому документу")

    req.status = "approved"
    req.resolved_at = datetime.utcnow()

    # Создаём запись о выданном доступе
    access = DocumentAccess(
        doc_id=req.doc_id,
        user_id=req.user_id,
        granted_by=current_user.id,
    )
    db.add(access)

    return {"message": "Доступ выдан"}


@router.post("/requests/{request_id}/reject")
async def reject_access_request(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    result = await db.execute(
        select(AccessRequest).where(AccessRequest.id == request_id)
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Запрос не найден")

    req.status = "rejected"
    req.resolved_at = datetime.utcnow()

    return {"message": "Запрос отклонён"}


@router.post("/grant")
async def grant_access(
    data: GrantAccess,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    if not data.user_id and not data.group_id:
        raise HTTPException(status_code=400, detail="Укажите user_id или group_id")

    # Проверяем документ
    result = await db.execute(select(Document).where(Document.id == data.doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    # Проверяем, имеет ли преподаватель доступ к документу
    if not await _check_teacher_has_access(current_user, data.doc_id, db):
        raise HTTPException(status_code=403, detail="У вас нет доступа к этому документу")

    if data.user_id:
        access = DocumentAccess(
            doc_id=data.doc_id,
            user_id=data.user_id,
            granted_by=current_user.id,
        )
        db.add(access)
    elif data.group_id:
        # Выдаём доступ всем студентам группы
        result = await db.execute(select(User).where(User.group_id == data.group_id))
        students = result.scalars().all()
        for student in students:
            access = DocumentAccess(
                doc_id=data.doc_id,
                user_id=student.id,
                group_id=data.group_id,
                granted_by=current_user.id,
            )
            db.add(access)

    return {"message": "Доступ выдан"}


@router.get("/check/{doc_id}")
async def check_access(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Проверяем individual access
    result = await db.execute(
        select(DocumentAccess).where(
            DocumentAccess.doc_id == doc_id,
            DocumentAccess.user_id == current_user.id,
        )
    )
    if result.scalar_one_or_none() is not None:
        return {"has_access": True}

    # Проверяем group access
    if current_user.group_id:
        result = await db.execute(
            select(DocumentAccess).where(
                DocumentAccess.doc_id == doc_id,
                DocumentAccess.group_id == current_user.group_id,
            )
        )
        if result.scalar_one_or_none() is not None:
            return {"has_access": True}

    return {"has_access": False}
