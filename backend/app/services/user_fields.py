from typing import Optional, Tuple
from fastapi import HTTPException

STAFF_ROLES = {"teacher", "methodist", "admin", "auditor"}


def validate_user_fields(
    role_name: str,
    department: Optional[str],
    group_id: Optional[str],
) -> Tuple[Optional[str], Optional[str]]:
    if role_name == "student":
        if department:
            raise HTTPException(status_code=400, detail="Для студента не указывается подразделение")
        return None, group_id
    if role_name in STAFF_ROLES:
        if group_id:
            raise HTTPException(status_code=400, detail="Для учебного персонала не указывается группа")
        return department, None
    raise HTTPException(status_code=400, detail="Неизвестная роль")
