import os
import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.document import Document, DocMLMeta
from app.ml.classifier import DocumentClassifier
from app.ml.metadata_extractor import MetadataExtractor
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class MLService:
    def __init__(self):
        self.classifier = DocumentClassifier(model_dir=settings.ML_MODELS_DIR)
        self.extractor = MetadataExtractor()
    
    async def process_document(self, doc_id: str, db: AsyncSession) -> Optional[DocMLMeta]:
        """
        Обработка документа: классификация и извлечение метаданных.
        
        Args:
            doc_id: ID документа
            db: Сессия БД
            
        Returns:
            DocMLMeta или None при ошибке
        """
        # Получаем документ
        result = await db.execute(select(Document).where(Document.id == doc_id))
        doc = result.scalar_one_or_none()
        
        if not doc:
            logger.error(f"Документ {doc_id} не найден")
            return None
        
        # Читаем текст документа (заглушка - в реальности нужен парсер PDF/DOCX)
        text = await self._extract_text(doc.file_path)
        
        if not text:
            logger.warning(f"Не удалось извлечь текст из {doc.file_path}")
            text = doc.title + " " + (doc.description or "")
        
        # Классификация
        try:
            discipline, confidence_scores = self.classifier.predict(text)
        except Exception as e:
            logger.error(f"Ошибка классификации: {e}")
            discipline = "Неизвестно"
            confidence_scores = {}
        
        # Извлечение метаданных
        metadata = self.extractor.extract_metadata(
            text,
            discipline,
            confidence_scores,
        )
        
        # Сохранение в БД
        ml_meta = DocMLMeta(
            doc_id=doc.id,
            author=metadata.author,
            year=metadata.year,
            discipline=metadata.discipline,
            keywords=self.classifier.extract_keywords(text),
            confidence_scores=confidence_scores,
            model_version=self.classifier.model_version,
        )
        
        db.add(ml_meta)
        await db.flush()
        
        logger.info(f"Документ {doc_id} обработан: discipline={discipline}")
        
        return ml_meta
    
    async def _extract_text(self, file_path: str) -> Optional[str]:
        """Извлечение текста из файла (заглушка)."""
        if not os.path.exists(file_path):
            return None
        
        # В реальном проекте здесь будет парсинг PDF/DOCX
        # Пока возвращаем заглушку
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()[:1000]  # Первые 1000 символов
        except Exception:
            return None


# Singleton экземпляр
ml_service = MLService()
