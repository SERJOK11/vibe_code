import secrets
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # База данных
    DATABASE_URL: str = "postgresql+asyncpg://dpo_user:dpo_password@localhost:5432/dpo_library"
    
    # JWT
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Файлы
    UPLOAD_DIR: str = "/app/data"
    ML_MODELS_DIR: str = "/app/ml_models"
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100 MB
    
    # Разрешенные MIME-типы
    ALLOWED_MIME_TYPES: list[str] = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ]
    
    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    if not settings.SECRET_KEY:
        settings.SECRET_KEY = secrets.token_hex(32)
    return settings
