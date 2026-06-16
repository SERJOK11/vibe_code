from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
import uuid
from typing import Optional, List
from app.database import get_db
from app.models.user import User
from app.models.access import Group, DocumentAccess
from app.routers.auth import get_current_user

router = APIRouter()


class GroupCreate(BaseModel):
    name: str
    description: Optional[str] = None
    teacher_id: Optional[str] = None


class GroupResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    teacher: str
    student_count: int


class GroupDetail(GroupResponse):
    students: List[dict]


class AddStudentRequest(BaseModel):
    user_id: str


class AddStudentsRequest(BaseModel):
    user_ids: List[str]


@router.get("/", response_model=List[GroupResponse])
async def list_groups(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Group).options(
        selectinload(Group.teacher),
        selectinload(Group.students),
    )

    if current_user.role.name == "teacher":
        query = query.where(Group.teacher_id == current_user.id)
    elif current_user.role.name not in ["admin", "methodist"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    result = await db.execute(query)
    groups = result.scalars().unique().all()

    return [
        GroupResponse(
            id=str(g.id),
            name=g.name,
            description=g.description,
            teacher=g.teacher.full_name or g.teacher.username,
            student_count=len(g.students),
        )
        for g in groups
    ]


@router.get("/all-students")
async def all_students(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Список всех студентов (для выдачи доступа)."""
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    from app.models.user import User, Role
    result = await db.execute(
        select(User)
        .options(selectinload(User.role))
        .join(Role, User.role_id == Role.id)
        .where(Role.name == "student")
    )
    students = result.scalars().all()

    return [
        {"id": str(s.id), "username": s.username, "full_name": s.full_name, "department": s.department}
        for s in students
    ]


@router.get("/{group_id}", response_model=GroupDetail)
async def get_group(
    group_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Group)
        .options(selectinload(Group.teacher), selectinload(Group.students))
        .where(Group.id == group_id)
    )
    group = result.scalar_one_or_none()

    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    if current_user.role.name not in ["admin", "methodist"] and group.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав")

    return GroupDetail(
        id=str(group.id),
        name=group.name,
        description=group.description,
        teacher=group.teacher.full_name or group.teacher.username,
        student_count=len(group.students),
        students=[
            {"id": str(s.id), "username": s.username, "full_name": s.full_name, "department": s.department}
            for s in group.students
        ],
    )


@router.get("/{group_id}/available-students")
async def available_students(
    group_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Список студентов, не состоящих в группе."""
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    # Получаем текущий состав группы
    result = await db.execute(
        select(Group).options(selectinload(Group.students)).where(Group.id == group_id)
    )
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    student_ids_in_group = {s.id for s in group.students}

    # Получаем всех студентов
    from app.models.user import User, Role
    result = await db.execute(
        select(User)
        .options(selectinload(User.role))
        .join(Role, User.role_id == Role.id)
        .where(Role.name == "student")
    )
    all_students = result.scalars().all()

    return [
        {"id": str(s.id), "username": s.username, "full_name": s.full_name, "department": s.department}
        for s in all_students
        if s.id not in student_ids_in_group
    ]


@router.get("/teachers/list")
async def list_teachers(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Список преподавателей (для выбора при создании группы)."""
    from app.models.user import User, Role
    result = await db.execute(
        select(User)
        .options(selectinload(User.role))
        .join(Role, User.role_id == Role.id)
        .where(Role.name == "teacher")
    )
    teachers = result.scalars().all()

    return [
        {"id": str(t.id), "username": t.username, "full_name": t.full_name}
        for t in teachers
    ]


@router.post("/", response_model=GroupResponse)
async def create_group(
    data: GroupCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    # Определяем teacher_id
    if data.teacher_id and current_user.role.name in ["admin", "methodist"]:
        teacher_id = uuid.UUID(data.teacher_id)
        # Проверяем что преподаватель существует
        from app.models.user import User, Role
        result = await db.execute(
            select(User).join(Role).where(User.id == teacher_id, Role.name == "teacher")
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Преподаватель не найден")
    else:
        teacher_id = current_user.id

    group = Group(
        name=data.name,
        description=data.description,
        teacher_id=teacher_id,
    )
    db.add(group)
    await db.flush()
    await db.refresh(group, ["teacher"])

    return GroupResponse(
        id=str(group.id),
        name=group.name,
        description=group.description,
        teacher=group.teacher.full_name or group.teacher.username,
        student_count=0,
    )


@router.post("/{group_id}/add-student")
async def add_student_to_group(
    group_id: str,
    data: AddStudentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    result = await db.execute(select(Group).where(Group.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    if current_user.role.name == "teacher" and group.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав на эту группу")

    result = await db.execute(
        select(User).options(selectinload(User.role)).where(User.id == data.user_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user.role.name != "student":
        raise HTTPException(status_code=400, detail="В группу можно добавить только студента")

    user.group_id = group.id
    return {"message": "Студент добавлен в группу"}


@router.post("/{group_id}/add-students")
async def add_students_to_group(
    group_id: str,
    data: AddStudentsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    if not data.user_ids:
        raise HTTPException(status_code=400, detail="Выберите хотя бы одного студента")

    result = await db.execute(select(Group).where(Group.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    if current_user.role.name == "teacher" and group.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав на эту группу")

    added = 0
    for user_id in data.user_ids:
        result = await db.execute(
            select(User).options(selectinload(User.role)).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user or user.role.name != "student":
            continue
        user.group_id = group.id
        added += 1

    if added == 0:
        raise HTTPException(status_code=400, detail="Не удалось добавить студентов")

    return {"message": f"Добавлено студентов: {added}"}


@router.delete("/{group_id}")
async def delete_group(
    group_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ("admin", "methodist"):
        raise HTTPException(status_code=403, detail="Нет прав на расформирование группы")

    result = await db.execute(
        select(Group).options(selectinload(Group.students)).where(Group.id == group_id)
    )
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    for student in group.students:
        student.group_id = None

    await db.execute(delete(DocumentAccess).where(DocumentAccess.group_id == group.id))
    await db.delete(group)

    return {"message": "Группа расформирована"}


@router.delete("/{group_id}/remove-student/{user_id}")
async def remove_student_from_group(
    group_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in ["admin", "methodist", "teacher"]:
        raise HTTPException(status_code=403, detail="Нет прав")

    result = await db.execute(select(Group).where(Group.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    if current_user.role.name == "teacher" and group.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав на эту группу")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user.group_id != group.id:
        raise HTTPException(status_code=400, detail="Студент не в этой группе")

    user.group_id = None
    return {"message": "Студент удалён из группы"}
