from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
from app.database import get_db
from app.models.user import User, Role
from app.models.document import Document
from app.models.access import AccessRequest, DocumentAccess, Group
from app.routers.auth import get_current_user
from app.services.access_control import (
    has_granted_access,
    teacher_can_manage_access,
    can_view_content,
)

router = APIRouter()

STAFF_ROLES = {"teacher", "methodist", "admin", "auditor"}


async def _grant_access_if_missing(
    db: AsyncSession,
    doc_id,
    user_id,
    granted_by,
    group_id=None,
):
    result = await db.execute(
        select(DocumentAccess.id).where(
            DocumentAccess.doc_id == doc_id,
            DocumentAccess.user_id == user_id,
        )
    )
    if result.scalar_one_or_none() is None:
        db.add(DocumentAccess(
            doc_id=doc_id,
            user_id=user_id,
            group_id=group_id,
            granted_by=granted_by,
        ))


async def _can_view_access_request(current_user: User, requester: User, db: AsyncSession) -> bool:
    role = current_user.role.name
    if role == "admin":
        return True
    if role == "methodist":
        await db.refresh(requester, ["role"])
        return requester.role.name == "student" and requester.group_id is None
    if role == "teacher":
        if not requester.group_id:
            return False
        result = await db.execute(select(Group).where(Group.id == requester.group_id))
        group = result.scalar_one_or_none()
        return group is not None and group.teacher_id == current_user.id
    return False


def _filter_access_requests(requests, current_user: User, teacher_group_ids: set):
    role = current_user.role.name
    if role == "admin":
        return requests
    filtered = []
    for req in requests:
        requester = req.user
        if role == "methodist":
            if requester.role.name == "student" and requester.group_id is None:
                filtered.append(req)
        elif role == "teacher":
            if requester.group_id in teacher_group_ids:
                filtered.append(req)
    return filtered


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
    status: Optional[str] = "pending",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    query = (
        select(AccessRequest)
        .join(User, AccessRequest.user_id == User.id)
        .join(Role, User.role_id == Role.id)
        .options(
            selectinload(AccessRequest.user).selectinload(User.role),
            selectinload(AccessRequest.document),
        )
    )
    if status:
        query = query.where(AccessRequest.status == status)

    result = await db.execute(query)
    requests = result.scalars().unique().all()

    teacher_group_ids: set = set()
    if current_user.role.name == "teacher":
        groups_result = await db.execute(
            select(Group.id).where(Group.teacher_id == current_user.id)
        )
        teacher_group_ids = {row[0] for row in groups_result.all()}

    requests = _filter_access_requests(requests, current_user, teacher_group_ids)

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

    requester_result = await db.execute(
        select(User).options(selectinload(User.role)).where(User.id == req.user_id)
    )
    requester = requester_result.scalar_one()

    if not await _can_view_access_request(current_user, requester, db):
        raise HTTPException(status_code=403, detail="Нет прав на обработку этого запроса")

    if req.user_id == current_user.id and current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Нельзя одобрять собственный запрос доступа")

    result = await db.execute(
        select(Document).options(selectinload(Document.conf_level)).where(Document.id == req.doc_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    if not await teacher_can_manage_access(current_user, doc, db):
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

    requester_result = await db.execute(
        select(User).options(selectinload(User.role)).where(User.id == req.user_id)
    )
    requester = requester_result.scalar_one()

    if not await _can_view_access_request(current_user, requester, db):
        raise HTTPException(status_code=403, detail="Нет прав на обработку этого запроса")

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
    result = await db.execute(
        select(Document)
        .options(selectinload(Document.conf_level))
        .where(Document.id == data.doc_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    if not await teacher_can_manage_access(current_user, doc, db):
        raise HTTPException(status_code=403, detail="У вас нет доступа к этому документу")

    if data.user_id:
        access = DocumentAccess(
            doc_id=data.doc_id,
            user_id=data.user_id,
            granted_by=current_user.id,
        )
        db.add(access)
    elif data.group_id:
        group_uuid = uuid.UUID(data.group_id)
        group_result = await db.execute(select(Group).where(Group.id == group_uuid))
        group = group_result.scalar_one_or_none()
        if not group:
            raise HTTPException(status_code=404, detail="Группа не найдена")

        students_result = await db.execute(select(User).where(User.group_id == group_uuid))
        students = students_result.scalars().all()
        for student in students:
            await _grant_access_if_missing(
                db, data.doc_id, student.id, current_user.id, group_uuid
            )

        if current_user.role.name in ("admin", "methodist"):
            await _grant_access_if_missing(
                db, data.doc_id, group.teacher_id, current_user.id
            )

    return {"message": "Доступ выдан"}


@router.get("/check/{doc_id}")
async def check_access(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document)
        .options(selectinload(Document.conf_level))
        .where(Document.id == doc_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    granted = await has_granted_access(current_user, doc.id, db)
    return {"has_access": can_view_content(current_user, doc, granted)}
