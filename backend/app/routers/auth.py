from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from pydantic import BaseModel
from typing import Optional
import uuid
from app.database import get_db
from app.config import get_settings
from app.models.user import User, Role

router = APIRouter()
settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    clearance_level: int


class UserCreate(BaseModel):
    username: str
    password: str
    full_name: Optional[str] = None
    role_name: str = "student"
    department: Optional[str] = None
    group_id: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    username: str
    full_name: Optional[str]
    role: str
    clearance_level: int
    department: Optional[str]


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def _decode_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Неверные учетные данные")
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Неверные учетные данные")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    user_id = _decode_token(token)
    result = await db.execute(
        select(User)
        .options(selectinload(User.role))
        .where(User.id == uuid.UUID(user_id))
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="Пользователь не найден")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Аккаунт заблокирован")
    return user


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.username == form_data.username))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Аккаунт заблокирован")

    result = await db.execute(select(Role).where(Role.id == user.role_id))
    role = result.scalar_one()
    
    return Token(
        access_token=create_access_token(data={"sub": str(user.id)}),
        token_type="bearer",
        role=role.name,
        clearance_level=role.clearance_level,
    )


from app.services.user_fields import validate_user_fields


@router.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == user_data.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Пользователь уже существует")

    result = await db.execute(select(Role).where(Role.name == user_data.role_name))
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=400, detail="Роль не найдена")

    department, group_id = validate_user_fields(
        user_data.role_name, user_data.department, user_data.group_id
    )

    new_user = User(
        username=user_data.username,
        full_name=user_data.full_name,
        password_hash=get_password_hash(user_data.password),
        role_id=role.id,
        department=department,
        group_id=group_id,
    )
    db.add(new_user)
    await db.flush()
    
    return UserResponse(
        id=str(new_user.id),
        username=new_user.username,
        full_name=new_user.full_name,
        role=role.name,
        clearance_level=role.clearance_level,
        department=new_user.department,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    user_id = _decode_token(token)
    result = await db.execute(
        select(User.id, User.username, User.full_name, User.department,
               Role.name.label("role_name"), Role.clearance_level)
        .join(Role, User.role_id == Role.id)
        .where(User.id == uuid.UUID(user_id))
    )
    row = result.first()
    if row is None:
        raise HTTPException(status_code=401, detail="Пользователь не найден")
    
    return UserResponse(
        id=str(row.id),
        username=row.username,
        full_name=row.full_name,
        role=row.role_name,
        clearance_level=row.clearance_level,
        department=row.department,
    )
