from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import Optional, List
from app.database import get_db
from app.models.user import User, Role
from app.models.access import Group
from app.routers.auth import get_current_user, get_password_hash

router = APIRouter()


class UserAdminResponse(BaseModel):
    id: str
    username: str
    full_name: Optional[str]
    role: str
    clearance_level: int
    department: Optional[str]
    group_name: Optional[str]
    is_active: bool


class UserCreateAdmin(BaseModel):
    username: str
    password: str
    full_name: Optional[str] = None
    role_name: str
    department: Optional[str] = None
    group_id: Optional[str] = None


class RoleUpdate(BaseModel):
    role_name: str


class UserUpdate(BaseModel):
    is_active: Optional[bool] = None
    department: Optional[str] = None
    full_name: Optional[str] = None
    group_id: Optional[str] = None


async def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role.name != "admin":
        raise HTTPException(status_code=403, detail="Требуются права администратора")
    return current_user


@router.get("/users", response_model=List[UserAdminResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(
        select(User).options(selectinload(User.role), selectinload(User.group))
    )
    users = result.scalars().all()

    return [
        UserAdminResponse(
            id=str(user.id),
            username=user.username,
            full_name=user.full_name,
            role=user.role.name,
            clearance_level=user.role.clearance_level,
            department=user.department,
            group_name=user.group.name if user.group else None,
            is_active=user.is_active,
        )
        for user in users
    ]


@router.post("/users", response_model=UserAdminResponse)
async def create_user(
    user_data: UserCreateAdmin,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.username == user_data.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Пользователь уже существует")

    result = await db.execute(select(Role).where(Role.name == user_data.role_name))
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=400, detail="Роль не найдена")

    new_user = User(
        username=user_data.username,
        full_name=user_data.full_name,
        password_hash=get_password_hash(user_data.password),
        role_id=role.id,
        department=user_data.department,
        group_id=user_data.group_id,
    )
    db.add(new_user)
    await db.flush()
    await db.refresh(new_user, ["role", "group"])

    return UserAdminResponse(
        id=str(new_user.id),
        username=new_user.username,
        full_name=new_user.full_name,
        role=new_user.role.name,
        clearance_level=new_user.role.clearance_level,
        department=new_user.department,
        group_name=new_user.group.name if new_user.group else None,
        is_active=new_user.is_active,
    )


@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: str,
    role_data: RoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    result = await db.execute(select(Role).where(Role.name == role_data.role_name))
    role = result.scalar_one_or_none()

    if not role:
        raise HTTPException(status_code=400, detail="Роль не найдена")

    user.role_id = role.id
    # clearance_level роли НЕ меняется через этот endpoint (глобальная настройка)

    return {"message": "Роль обновлена"}


@router.put("/users/{user_id}")
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user_data.is_active is not None:
        user.is_active = user_data.is_active
    if user_data.department is not None:
        user.department = user_data.department
    if user_data.full_name is not None:
        user.full_name = user_data.full_name
    if user_data.group_id is not None:
        user.group_id = user_data.group_id

    return {"message": "Пользователь обновлён"}


@router.get("/roles")
async def list_roles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Role))
    roles = result.scalars().all()

    return [
        {"name": role.name, "clearance_level": role.clearance_level}
        for role in roles
    ]
