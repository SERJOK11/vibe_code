from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
import uuid
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.database import get_db
from app.config import get_settings
from app.models.user import User
from app.models.document import Document, DocMLMeta
from app.models.reference import ConfidentialityLevel, CopyrightStatus
from app.models.access import DocumentAccess
from app.routers.auth import get_current_user
import hashlib
import os

router = APIRouter()
settings = get_settings()


class DocumentResponse(BaseModel):
    id: str
    owner_id: str
    title: str
    description: Optional[str]
    file_size: int
    mime_type: Optional[str]
    status: str
    version: int
    created_at: Optional[datetime]
    conf_level: str
    copyright: str
    owner: str
    ml_author: Optional[str]
    ml_year: Optional[int]
    ml_discipline: Optional[str]
    ml_keywords: Optional[List[str]]
    has_access: Optional[bool] = None
    can_download: Optional[bool] = None

    class Config:
        from_attributes = True


async def _get_granted_doc_ids(user_id, db):
    """Получаем ID документов с выданным доступом (individual + group)."""
    result = await db.execute(
        select(DocumentAccess.doc_id).where(DocumentAccess.user_id == user_id)
    )
    individual_ids = {row[0] for row in result.all()}

    # Также проверяем доступ через группу
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    if user and user.group_id:
        group_result = await db.execute(
            select(DocumentAccess.doc_id).where(DocumentAccess.group_id == user.group_id)
        )
        group_ids = {row[0] for row in group_result.all()}
        return individual_ids | group_ids

    return individual_ids


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    status_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(Document)
        .options(
            selectinload(Document.owner),
            selectinload(Document.conf_level),
            selectinload(Document.copyright),
            selectinload(Document.ml_meta),
        )
    )

    role = current_user.role.name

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
        # Преподаватель видит published + свои документы
        if status_filter:
            query = query.where(Document.status == status_filter)
        else:
            query = query.where(or_(
                Document.status == "published",
                Document.owner_id == current_user.id,
            ))
    else:
        # Студенты: только документы с выданным доступом
        query = query.where(Document.status == "published")

    result = await db.execute(query)
    documents = result.scalars().all()

    granted_doc_ids = await _get_granted_doc_ids(current_user.id, db)

    response = []
    for doc in documents:
        is_restricted = doc.conf_level.min_clearance > current_user.role.clearance_level
        has_granted_access = doc.id in granted_doc_ids

        # Определяем can_download для каждой роли
        if role in ["admin", "methodist"]:
            can_dl = True
            has_acc = True
        elif role == "teacher":
            can_dl = has_granted_access or not is_restricted
            has_acc = True
        else:
            # Студент: просмотр — всегда, скачивание — только с DocumentAccess
            can_dl = has_granted_access
            has_acc = True

        response.append(DocumentResponse(
            id=str(doc.id),
            owner_id=str(doc.owner.id),
            title=doc.title,
            description=doc.description,
            file_size=doc.file_size,
            mime_type=doc.mime_type,
            status=doc.status,
            version=doc.version,
            created_at=doc.created_at,
            conf_level=doc.conf_level.code,
            copyright=doc.copyright.code,
            owner=doc.owner.full_name or doc.owner.username,
            ml_author=doc.ml_meta.author if doc.ml_meta else None,
            ml_year=doc.ml_meta.year if doc.ml_meta else None,
            ml_discipline=doc.ml_meta.discipline if doc.ml_meta else None,
            ml_keywords=doc.ml_meta.keywords if doc.ml_meta else None,
            has_access=has_acc,
            can_download=can_dl,
        ))

    return response


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document)
        .options(
            selectinload(Document.owner),
            selectinload(Document.conf_level),
            selectinload(Document.copyright),
            selectinload(Document.ml_meta),
        )
        .where(Document.id == doc_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    granted_doc_ids = await _get_granted_doc_ids(current_user.id, db)
    has_granted_access = doc.id in granted_doc_ids

    is_restricted = doc.conf_level.min_clearance > current_user.role.clearance_level
    role = current_user.role.name

    if is_restricted and not has_granted_access and role not in ["admin", "methodist"]:
        if role != "teacher":
            raise HTTPException(status_code=403, detail="Недостаточно прав для доступа")

    # Определяем can_download
    if role in ["admin", "methodist"]:
        can_dl = True
    elif role == "teacher":
        can_dl = has_granted_access or not is_restricted
    else:
        can_dl = has_granted_access

    return DocumentResponse(
        id=str(doc.id),
        owner_id=str(doc.owner.id),
        title=doc.title,
        description=doc.description,
        file_size=doc.file_size,
        mime_type=doc.mime_type,
        status=doc.status,
        version=doc.version,
        created_at=doc.created_at,
        conf_level=doc.conf_level.code,
        copyright=doc.copyright.code,
        owner=doc.owner.full_name or doc.owner.username,
        ml_author=doc.ml_meta.author if doc.ml_meta else None,
        ml_year=doc.ml_meta.year if doc.ml_meta else None,
        ml_discipline=doc.ml_meta.discipline if doc.ml_meta else None,
        ml_keywords=doc.ml_meta.keywords if doc.ml_meta else None,
        has_access=True,
        can_download=can_dl,
    )


@router.post("/upload")
async def upload_document(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    discipline: Optional[str] = Form(None),
    year: Optional[int] = Form(None),
    conf_level_id: str = Form(...),
    copyright_id: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Только преподаватели, методисты и админы могут загружать
    if current_user.role.name not in ["teacher", "methodist", "admin"]:
        raise HTTPException(status_code=403, detail="Нет прав на загрузку файлов")

    if file.content_type not in settings.ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемый формат файла: {file.content_type}",
        )

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="Файл слишком большой (макс. 100 МБ)")

    try:
        conf_uuid = uuid.UUID(conf_level_id)
    except ValueError:
        result = await db.execute(
            select(ConfidentialityLevel.id).where(ConfidentialityLevel.code == conf_level_id)
        )
        row = result.first()
        if not row:
            raise HTTPException(status_code=400, detail=f"Уровень конфиденциальности '{conf_level_id}' не найден")
        conf_uuid = row[0]

    try:
        cr_uuid = uuid.UUID(copyright_id)
    except ValueError:
        result = await db.execute(
            select(CopyrightStatus.id).where(CopyrightStatus.code == copyright_id)
        )
        row = result.first()
        if not row:
            raise HTTPException(status_code=400, detail=f"Статус авторских прав '{copyright_id}' не найден")
        cr_uuid = row[0]

    checksum = hashlib.sha256(content).hexdigest()

    file_dir = os.path.join(settings.UPLOAD_DIR, "pending")
    os.makedirs(file_dir, exist_ok=True)
    file_path = os.path.join(file_dir, f"{checksum}_{file.filename}")

    with open(file_path, "wb") as f:
        f.write(content)

    doc = Document(
        title=title,
        description=description,
        file_path=file_path,
        file_size=len(content),
        checksum_sha256=checksum,
        mime_type=file.content_type,
        conf_level_id=conf_uuid,
        copyright_id=cr_uuid,
        owner_id=current_user.id,
        status="pending",
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)

    if discipline or year:
        ml_meta = DocMLMeta(
            doc_id=doc.id,
            discipline=discipline,
            year=year,
            model_version="manual",
        )
        db.add(ml_meta)

    return {"id": str(doc.id), "message": "Документ загружен"}


@router.post("/{doc_id}/submit")
async def submit_for_moderation(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    if doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав на изменение документа")

    if doc.status != "draft":
        raise HTTPException(status_code=400, detail="Документ уже отправлен на модерацию")

    doc.status = "pending"
    return {"message": "Документ отправлен на модерацию"}


@router.post("/{doc_id}/approve")
async def approve_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["methodist", "admin"]:
        raise HTTPException(status_code=403, detail="Нет прав на модерацию")

    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    if doc.status != "pending":
        raise HTTPException(status_code=400, detail="Документ не на модерации")

    doc.status = "published"
    return {"message": "Документ опубликован"}


@router.post("/{doc_id}/reject")
async def reject_document(
    doc_id: str,
    reason: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["methodist", "admin"]:
        raise HTTPException(status_code=403, detail="Нет прав на модерацию")

    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    if doc.status != "pending":
        raise HTTPException(status_code=400, detail="Документ не на модерации")

    doc.status = "rejected"
    return {"message": "Документ отклонён"}


@router.get("/{doc_id}/download")
async def download_document(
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

    granted_doc_ids = await _get_granted_doc_ids(current_user.id, db)
    has_granted_access = doc.id in granted_doc_ids

    is_restricted = doc.conf_level.min_clearance > current_user.role.clearance_level
    role = current_user.role.name

    if is_restricted and not has_granted_access and role not in ["admin", "methodist"]:
        raise HTTPException(status_code=403, detail="Недостаточно прав для скачивания")

    # Для студентов: скачивание требует DocumentAccess (даже для non-restricted)
    if role == "student" and not has_granted_access:
        raise HTTPException(status_code=403, detail="Требуется запрос доступа перед скачиванием")

    can_download = (
        doc.status == "published"
        or doc.owner_id == current_user.id
        or role in ["admin", "methodist"]
    )
    if not can_download:
        raise HTTPException(status_code=400, detail="Документ недоступен для скачивания")

    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Файл не найден на сервере")

    original_filename = os.path.basename(doc.file_path)
    if "_" in original_filename:
        original_filename = original_filename.split("_", 1)[1]

    return FileResponse(
        doc.file_path,
        filename=original_filename,
        media_type=doc.mime_type or "application/octet-stream",
    )


@router.get("/{doc_id}/preview")
async def preview_document(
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

    granted_doc_ids = await _get_granted_doc_ids(current_user.id, db)
    has_granted_access = doc.id in granted_doc_ids

    is_restricted = doc.conf_level.min_clearance > current_user.role.clearance_level
    role = current_user.role.name

    if is_restricted and not has_granted_access and role not in ["admin", "methodist"]:
        raise HTTPException(status_code=403, detail="Недостаточно прав для просмотра")

    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Файл не найден на сервере")

    if doc.mime_type == "application/pdf":
        return FileResponse(doc.file_path, media_type="application/pdf")

    raise HTTPException(status_code=400, detail="Предпросмотр доступен только для PDF файлов")
