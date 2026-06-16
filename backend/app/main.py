from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, documents, search, audit, admin, groups, access
from app.middleware.audit import AuditMiddleware
from app.database import engine, Base, async_session
from app.models.user import User, Role
from app.models.document import Document, DocMLMeta, Category, DocCategory
from app.models.audit import AuditLog
from app.models.reference import ConfidentialityLevel, CopyrightStatus
from app.models.access import Group, AccessRequest, DocumentAccess
from sqlalchemy import select
from passlib.context import CryptContext
import uuid

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

app = FastAPI(
    title="Электронная библиотека ДПО",
    description="API для системы управления электронной библиотекой",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Аудит-мидлварь
app.add_middleware(AuditMiddleware)

# Подключение роутеров
app.include_router(auth.router, prefix="/api/auth", tags=["Аутентификация"])
app.include_router(documents.router, prefix="/api/documents", tags=["Документы"])
app.include_router(search.router, prefix="/api/search", tags=["Поиск"])
app.include_router(audit.router, prefix="/api/audit", tags=["Аудит"])
app.include_router(admin.router, prefix="/api/admin", tags=["Администрирование"])
app.include_router(groups.router, prefix="/api/groups", tags=["Группы"])
app.include_router(access.router, prefix="/api/access", tags=["Доступы"])


@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        # Seed roles (только если ещё нет)
        result = await session.execute(select(Role))
        if not result.scalars().first():
            roles = [
                Role(name="student", clearance_level=0),
                Role(name="teacher", clearance_level=1),
                Role(name="methodist", clearance_level=2),
                Role(name="admin", clearance_level=3),
                Role(name="auditor", clearance_level=4),
            ]
            session.add_all(roles)
            await session.flush()

            conf_levels = [
                ConfidentialityLevel(code="PUBLIC", label="Публичный", min_clearance=0),
                ConfidentialityLevel(code="DSP", label="Для служебного пользования", min_clearance=1),
                ConfidentialityLevel(code="CONF", label="Конфиденциально", min_clearance=2),
            ]
            session.add_all(conf_levels)
            await session.flush()

            copyright_statuses = [
                CopyrightStatus(code="FULL", label="Полные права", restrictions={"can_copy": False}),
                CopyrightStatus(code="EDUCATION_ONLY", label="Только для образования", restrictions={"can_copy": True}),
                CopyrightStatus(code="NO_COPY", label="Без ограничений", restrictions={"can_copy": True}),
                CopyrightStatus(code="EXPIRED", label="Срок действия истёк", restrictions={"can_copy": False}),
            ]
            session.add_all(copyright_statuses)
            await session.commit()

        # Seed users (отдельно от ролей)
        result = await session.execute(select(User))
        if not result.scalars().first():
            hash_123 = "$2b$12$eubZr44uaMX3HW4hLBVfqOriDebK8Wi3LyNxECUlenorAuPJiwPUG"
            roles_result = await session.execute(select(Role))
            roles_map = {r.name: r.id for r in roles_result.scalars().all()}

            users_data = [
                ("admin", "admin", "Иванов Иван Иванович", "Администрация"),
                ("student", "student", "Петров Пётр Петрович", "ИТ-группа 1"),
                ("teacher", "teacher", "Сидорова Мария Александровна", "Кафедра информатики"),
                ("methodist", "methodist", "Козлова Елена Николаевна", "Учебная часть"),
            ]
            for uname, role_name, full_name, dept in users_data:
                session.add(User(username=uname, full_name=full_name, password_hash=hash_123, role_id=roles_map[role_name], department=dept))
            await session.commit()
