from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
import uuid
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.database import get_db
from app.config import get_settings
from app.models.user import User
from app.models.document import Document, DocMLMeta, DocCategory
from app.models.reference import ConfidentialityLevel, CopyrightStatus
from app.models.access import DocumentAccess, AccessRequest
from app.routers.auth import get_current_user
from app.services.access_control import (
    get_granted_doc_ids,
    can_download_document,
    can_view_content,
)
from app.services.document_filters import parse_tags, apply_document_filters, apply_role_visibility
import hashlib
import os
import re

router = APIRouter()
settings = get_settings()

PREVIEWABLE_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


def is_previewable_mime(mime_type: Optional[str]) -> bool:
    if not mime_type:
        return False
    if mime_type in PREVIEWABLE_MIME_TYPES:
        return True
    return "wordprocessingml" in mime_type or "presentationml" in mime_type


def can_access_file_content(doc: Document, user: User) -> bool:
    role = user.role.name
    return (
        doc.status == "published"
        or doc.owner_id == user.id
        or role in ("admin", "methodist")
    )


MIME_EXTENSIONS = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
}


def build_download_filename(doc: Document) -> str:
    """Имя файла при скачивании — из title документа, не из исходного файла."""
    title = (doc.title or "document").strip()
    title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title)
    ext = MIME_EXTENSIONS.get(doc.mime_type or "")
    if not ext:
        _, path_ext = os.path.splitext(doc.file_path)
        ext = path_ext or ""
    if ext and title.lower().endswith(ext.lower()):
        return title
    return f"{title}{ext}"


async def _default_copyright_id(db: AsyncSession):
    result = await db.execute(
        select(CopyrightStatus.id).where(CopyrightStatus.code == "NO_COPY")
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=500, detail="Справочник авторских прав не настроен")
    return row[0]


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


class FilterOptionsResponse(BaseModel):
    disciplines: List[str]
    years: List[int]
    tags: List[str]
    conf_levels: List[str]


@router.get("/filters", response_model=FilterOptionsResponse)
async def get_filter_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Document).options(selectinload(Document.ml_meta), selectinload(Document.conf_level))
    query = await apply_role_visibility(query, current_user, db, None)
    if query is None:
        return FilterOptionsResponse(disciplines=[], years=[], tags=[], conf_levels=[])

    result = await db.execute(query)
    documents = result.scalars().unique().all()

    disciplines: set[str] = set()
    years: set[int] = set()
    tags: set[str] = set()
    conf_levels: set[str] = set()

    for doc in documents:
        if doc.conf_level:
            conf_levels.add(doc.conf_level.code)
        if doc.ml_meta:
            if doc.ml_meta.discipline:
                disciplines.add(doc.ml_meta.discipline)
            if doc.ml_meta.year:
                years.add(doc.ml_meta.year)
            if doc.ml_meta.keywords:
                tags.update(doc.ml_meta.keywords)

    return FilterOptionsResponse(
        disciplines=sorted(disciplines),
        years=sorted(years, reverse=True),
        tags=sorted(tags),
        conf_levels=sorted(conf_levels, key=lambda c: {"PUBLIC": 0, "DSP": 1, "CONF": 2}.get(c, 9)),
    )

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


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    status_filter: Optional[str] = None,
    discipline: Optional[str] = None,
    year: Optional[int] = None,
    conf_level: Optional[str] = None,
    tag: Optional[str] = None,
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

    query = await apply_role_visibility(query, current_user, db, status_filter)
    if query is None:
        return []

    query = apply_document_filters(query, discipline, year, conf_level, tag)

    result = await db.execute(query)
    documents = result.scalars().unique().all()

    granted_doc_ids = await get_granted_doc_ids(current_user.id, db)

    response = []
    for doc in documents:
        has_granted_access = doc.id in granted_doc_ids
        can_dl = can_download_document(current_user, doc, has_granted_access)
        has_acc = can_view_content(current_user, doc, has_granted_access)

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

    granted_doc_ids = await get_granted_doc_ids(current_user.id, db)
    has_granted_access = doc.id in granted_doc_ids
    role = current_user.role.name

    if role == "student" and not has_granted_access:
        raise HTTPException(status_code=403, detail="Недостаточно прав для доступа")

    can_dl = can_download_document(current_user, doc, has_granted_access)
    has_acc = can_view_content(current_user, doc, has_granted_access)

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
        has_access=has_acc,
        can_download=can_dl,
    )


@router.post("/upload")
async def upload_document(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    discipline: Optional[str] = Form(None),
    year: Optional[int] = Form(None),
    tags: Optional[str] = Form(None),
    conf_level_id: str = Form(...),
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

    cr_uuid = await _default_copyright_id(db)
    parsed_tags = parse_tags(tags)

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

    ml_meta = DocMLMeta(
        doc_id=doc.id,
        discipline=discipline or None,
        year=year,
        keywords=parsed_tags or None,
        model_version="manual",
    )
    db.add(ml_meta)

    return {"id": str(doc.id), "message": "Документ загружен"}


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

    granted_doc_ids = await get_granted_doc_ids(current_user.id, db)
    has_granted_access = doc.id in granted_doc_ids

    if not can_download_document(current_user, doc, has_granted_access):
        raise HTTPException(status_code=403, detail="Недостаточно прав для скачивания")

    if not can_access_file_content(doc, current_user):
        raise HTTPException(status_code=400, detail="Документ недоступен для скачивания")

    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Файл не найден на сервере")

    return FileResponse(
        doc.file_path,
        filename=build_download_filename(doc),
        media_type=doc.mime_type or "application/octet-stream",
    )


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ("admin", "methodist"):
        raise HTTPException(status_code=403, detail="Нет прав на удаление документов")

    result = await db.execute(select(Document).where(Document.id == uuid.UUID(doc_id)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")

    file_path = doc.file_path
    doc_uuid = doc.id

    await db.execute(delete(DocumentAccess).where(DocumentAccess.doc_id == doc_uuid))
    await db.execute(delete(AccessRequest).where(AccessRequest.doc_id == doc_uuid))
    await db.execute(delete(DocCategory).where(DocCategory.doc_id == doc_uuid))
    await db.execute(delete(DocMLMeta).where(DocMLMeta.doc_id == doc_uuid))
    await db.delete(doc)

    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass

    return {"message": "Документ удалён из библиотеки"}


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

    granted_doc_ids = await get_granted_doc_ids(current_user.id, db)
    has_granted_access = doc.id in granted_doc_ids

    if not can_view_content(current_user, doc, has_granted_access):
        raise HTTPException(status_code=403, detail="Недостаточно прав для просмотра")

    if not can_access_file_content(doc, current_user):
        raise HTTPException(status_code=400, detail="Документ недоступен для просмотра")

    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Файл не найден на сервере")

    if not is_previewable_mime(doc.mime_type):
        raise HTTPException(status_code=400, detail="Предпросмотр недоступен для данного формата")

    return FileResponse(
        doc.file_path,
        media_type=doc.mime_type or "application/octet-stream",
        headers={"Content-Disposition": "inline"},
    )
