```plantuml
@startuml
autonumber
actor "Преподаватель" as Teacher
participant "Web Interface" as UI
participant "FastAPI Backend" as API
database "PostgreSQL\n(БД)" as DB
participant "ML Service\n(Python)" as ML
database "Файловое\nхранилище" as FS

Teacher -> UI: Заполняет форму:\nФайл + Название + Описание
UI -> API: POST /upload\n(multipart/form-data)
activate API

API -> API: Валидация размера файла
API -> FS: Сохранение файла во временную папку
activate FS
FS --> API: Путь к файлу (/tmp/uuid...)
deactivate FS

API -> DB: INSERT INTO documents\n(status='pending', owner_id=...)
activate DB
DB --> API: document_id (uuid)
deactivate DB

API -> ML: Асинхронный вызов:\n/process/{document_id}
activate ML
ML -> DB: SELECT file_path, title\nWHERE id={document_id}
activate DB
DB --> ML: Метаданные
deactivate DB

ML -> ML: Парсинг документа (PDF/Docx)\nИзвлечение текста
ML -> ML: Классификация (TF-IDF + Model)\nИзвлечение сущностей

ML -> DB: INSERT INTO doc_ml_meta\n(author, keywords, confidence)
activate DB
DB --> ML: OK
deactivate DB

ML -> DB: UPDATE documents\nSET status='published'
activate DB
DB --> ML: OK
deactivate DB

ML --> API: 200 OK
deactivate ML

API --> UI: 200 OK
deactivate API
UI --> Teacher: Уведомление:\n"Документ опубликован"
@enduml
```

c^=argmaxc∈C​[logP(c)+∑j=1k​logP(wj​∣c)]
Ck​
P(Ck​∣D)∝P(Ck​)⋅∏i=1n​P(wi​∣Ck​)