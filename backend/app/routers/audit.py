from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.audit import AuditLog
from app.routers.auth import get_current_user

router = APIRouter()


class AuditResponse(BaseModel):
    id: str
    user: Optional[str]
    action: str
    client_ip: str
    context: Optional[dict]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


@router.get("/", response_model=List[AuditResponse])
async def get_audit_log(
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "auditor"]:
        raise HTTPException(status_code=403, detail="Нет прав на просмотр аудита")

    query = (
        select(AuditLog)
        .options(selectinload(AuditLog.user))
    )

    if user_id:
        query = query.where(AuditLog.user_id == user_id)

    if action:
        query = query.where(AuditLog.action == action)

    if date_from:
        query = query.where(AuditLog.created_at >= date_from)

    if date_to:
        query = query.where(AuditLog.created_at <= date_to)

    query = query.order_by(AuditLog.created_at.desc())

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    logs = result.scalars().all()

    return [
        AuditResponse(
            id=str(log.id),
            user=log.user.username if log.user else None,
            action=log.action,
            client_ip=str(log.client_ip),
            context=log.context,
            created_at=log.created_at,
        )
        for log in logs
    ]


@router.get("/stats")
async def get_audit_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "auditor"]:
        raise HTTPException(status_code=403, detail="Нет прав на просмотр статистики")

    query = (
        select(AuditLog.action, func.count(AuditLog.id))
        .group_by(AuditLog.action)
    )
    result = await db.execute(query)
    action_counts = {row[0]: row[1] for row in result.all()}

    return {"action_counts": action_counts}
