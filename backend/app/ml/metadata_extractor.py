import re
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class DocumentMetadata:
    author: Optional[str]
    year: Optional[int]
    discipline: Optional[str]
    confidence_scores: dict


class MetadataExtractor:
    def __init__(self):
        # Паттерны для извлечения года
        self.year_patterns = [
            r'(?:19|20)\d{2}',  # 1900-2099
            r'\b\d{4}\b',       # Любые 4 цифры
        ]
        
        # Паттерны для извлечения автора (русские ФИО)
        self.author_patterns = [
            r'[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+',  # ФИО
            r'[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.\s*[А-ЯЁ]\.',              # Фамилия И.О.
            r'[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.',                          # Фамилия И.
        ]
    
    def extract_year(self, text: str) -> Optional[int]:
        """Извлечение года из текста."""
        for pattern in self.year_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                year = int(match)
                if 1900 <= year <= 2099:
                    return year
        return None
    
    def extract_author(self, text: str) -> Optional[str]:
        """Извлечение автора из текста (русские ФИО)."""
        for pattern in self.author_patterns:
            matches = re.findall(pattern, text)
            if matches:
                # Возвращаем первое совпадение
                return matches[0].strip()
        return None
    
    def extract_metadata(
        self,
        text: str,
        classifier_prediction: str,
        confidence_scores: dict,
    ) -> DocumentMetadata:
        """
        Извлечение всех метаданных из текста документа.
        
        Args:
            text: Текст документа (первые ~1000 символов)
            classifier_prediction: Предсказание классификатора
            confidence_scores: Оценки уверенности
            
        Returns:
            DocumentMetadata с извлечёнными полями
        """
        author = self.extract_author(text)
        year = self.extract_year(text)
        
        return DocumentMetadata(
            author=author,
            year=year,
            discipline=classifier_prediction,
            confidence_scores=confidence_scores,
        )
