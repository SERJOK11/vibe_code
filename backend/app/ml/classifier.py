import pickle
import os
from datetime import datetime
from typing import List, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import numpy as np


class DocumentClassifier:
    def __init__(self, model_dir: str = "/app/ml_models"):
        self.model_dir = model_dir
        self.pipeline: Pipeline = None
        self.model_version: str = None
        self._load_model()
    
    def _load_model(self):
        """Загрузка сохранённой модели или создание новой."""
        model_path = os.path.join(self.model_dir, "classifier.pkl")
        
        if os.path.exists(model_path):
            with open(model_path, "rb") as f:
                data = pickle.load(f)
                self.pipeline = data["pipeline"]
                self.model_version = data["version"]
        else:
            self.pipeline = Pipeline([
                ('tfidf', TfidfVectorizer(
                    max_features=10000,
                    ngram_range=(1, 2),
                    stop_words=None,  # Russian stopwords handled separately
                )),
                ('clf', MultinomialNB(alpha=0.1)),
            ])
            self.model_version = datetime.now().strftime("%Y.%m.%d")
            self._train_default_model()
    
    def _train_default_model(self):
        """Обучение модели на демо-данных (в реальном проекте - размеченный корпус)."""
        # Демо-данные для различных дисциплин
        demo_texts = [
            # Информатика
            "алгоритмы программирование базы данных",
            "компьютерные сети операционные системы",
            "программирование python java",
            # Математика
            "математический анализ линейная алгебра",
            "теория вероятностей статистика",
            "дискретная математика логика",
            # Педагогика
            "методика обучения образовательный процесс",
            "педагогика дидактика учебная программа",
            "урок контрольное тестирование",
            # Экономика
            "бухгалтерский учёт финансы",
            "экономика менеджмент маркетинг",
            "налоги бюджет планирование",
        ]
        
        demo_labels = [
            "Информатика", "Информатика", "Информатика",
            "Математика", "Математика", "Математика",
            "Педагогика", "Педагогика", "Педагогика",
            "Экономика", "Экономика", "Экономика",
        ]
        
        self.pipeline.fit(demo_texts, demo_labels)
        self._save_model()
    
    def _save_model(self):
        """Сохранение модели в файл."""
        os.makedirs(self.model_dir, exist_ok=True)
        model_path = os.path.join(self.model_dir, "classifier.pkl")
        
        with open(model_path, "wb") as f:
            pickle.dump({
                "pipeline": self.pipeline,
                "version": self.model_version,
            }, f)
    
    def predict(self, text: str) -> Tuple[str, dict]:
        """
        Предсказание дисциплины и confidence scores.
        
        Returns:
            Tuple[discipline, confidence_scores]
        """
        if not self.pipeline:
            raise ValueError("Модель не загружена")
        
        # Предсказание класса
        prediction = self.pipeline.predict([text])[0]
        
        # Получение вероятностей
        proba = self.pipeline.predict_proba([text])[0]
        classes = self.pipeline.classes_
        
        # Формирование confidence scores
        confidence_scores = {
            cls: float(prob) for cls, prob in zip(classes, proba)
        }
        
        return prediction, confidence_scores
    
    def extract_keywords(self, text: str, top_n: int = 5) -> List[str]:
        """Извлечение ключевых слов через TF-IDF."""
        tfidf = self.pipeline.named_steps['tfidf']
        feature_names = tfidf.get_feature_names_out()
        
        # Преобразование текста в TF-IDF вектор
        tfidf_matrix = tfidf.transform([text])
        
        # Получение топ-N слов по TF-IDF весу
        scores = tfidf_matrix.toarray()[0]
        top_indices = scores.argsort()[-top_n:][::-1]
        
        return [feature_names[i] for i in top_indices if scores[i] > 0]
