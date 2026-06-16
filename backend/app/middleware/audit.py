from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.database import async_session
from app.models.audit import AuditLog
from app.config import get_settings
from jose import jwt, JWTError
import uuid
import re

settings = get_settings()


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        if not request.url.path.startswith("/api/"):
            return response

        if request.url.path in ["/api/health", "/docs", "/openapi.json"]:
            return response

        user_id = None
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            try:
                token = auth_header.split(" ")[1]
                payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
                sub = payload.get("sub")
                if sub:
                    user_id = uuid.UUID(sub)
            except (JWTError, ValueError):
                pass

        action = self._get_action(request.method, request.url.path)
        description = self._get_description(action, request.method, request.url.path, request.query_params)
        client_ip = request.client.host if request.client else "unknown"

        context = {
            "method": request.method,
            "path": request.url.path,
            "query": str(request.query_params),
            "status_code": response.status_code,
        }

        try:
            async with async_session() as session:
                log_entry = AuditLog(
                    user_id=user_id,
                    action=action,
                    description=description,
                    client_ip=client_ip,
                    context=context,
                )
                session.add(log_entry)
                await session.commit()
        except IntegrityError:
            pass

        return response

    def _get_action(self, method: str, path: str) -> str:
        if "login" in path:
            return "login"
        elif "register" in path:
            return "register"
        elif "download" in path:
            return "download"
        elif "upload" in path:
            return "upload"
        elif "approve" in path and "document" in path:
            return "approve_document"
        elif "reject" in path and "document" in path:
            return "reject_document"
        elif "approve" in path and "access" in path:
            return "approve_access"
        elif "reject" in path and "access" in path:
            return "reject_access"
        elif "grant" in path:
            return "grant_access"
        elif "block" in path or "toggle" in path:
            return "block_user"
        elif "role" in path and method in ["PUT", "PATCH"]:
            return "change_role"
        elif "group" in path and method == "POST":
            return "create_group"
        elif "group" in path and "student" in path:
            return "manage_group_student"
        elif method == "GET":
            return "view"
        elif method == "POST":
            return "create"
        elif method in ["PUT", "PATCH"]:
            return "update"
        elif method == "DELETE":
            return "delete"
        else:
            return "other"

    def _get_description(self, action: str, method: str, path: str, query_params) -> str:
        # Извлекаем ID из пути
        doc_id_match = re.search(r'/documents/([a-f0-9-]+)', path)
        user_id_match = re.search(r'/users/([a-f0-9-]+)', path)
        group_id_match = re.search(r'/groups/([a-f0-9-]+)', path)
        request_id_match = re.search(r'/requests/([a-f0-9-]+)', path)

        doc_id = doc_id_match.group(1)[:8] + "..." if doc_id_match else ""
        user_id = user_id_match.group(1)[:8] + "..." if user_id_match else ""
        group_id = group_id_match.group(1)[:8] + "..." if group_id_match else ""

        descriptions = {
            "login": "Вход в систему",
            "register": "Регистрация нового пользователя",
            "view": f"Просмотр {self._get_resource_name(path)}",
            "create": f"Создание {self._get_resource_name(path)}",
            "update": f"Обновление {self._get_resource_name(path)}",
            "delete": f"Удаление {self._get_resource_name(path)}",
            "download": f"Скачивание документа ({doc_id})",
            "upload": "Загрузка нового документа",
            "approve_document": f"Одобрение документа ({doc_id})",
            "reject_document": f"Отклонение документа ({doc_id})",
            "approve_access": f"Одобрение запроса доступа ({request_id_match.group(1)[:8] + '...' if request_id_match else ''})",
            "reject_access": f"Отклонение запроса доступа ({request_id_match.group(1)[:8] + '...' if request_id_match else ''})",
            "grant_access": f"Выдача доступа к документу ({doc_id})",
            "block_user": f"Изменение статуса пользователя ({user_id})",
            "change_role": f"Смена роли пользователя ({user_id})",
            "create_group": "Создание новой группы",
            "manage_group_student": f"Управление студентами в группе ({group_id})",
        }

        return descriptions.get(action, f"Действие: {action}")

    def _get_resource_name(self, path: str) -> str:
        if "documents" in path:
            return "документа"
        elif "users" in path:
            return "пользователя"
        elif "groups" in path:
            return "группы"
        elif "audit" in path:
            return "журнала аудита"
        elif "search" in path:
            return "поиска"
        elif "roles" in path:
            return "ролей"
        return "ресурса"
