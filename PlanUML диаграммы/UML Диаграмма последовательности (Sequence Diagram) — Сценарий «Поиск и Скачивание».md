```plantuml
@startuml
autonumber
actor "Слушатель" as User
participant "Web Interface" as UI
participant "FastAPI Backend" as API
database "PostgreSQL\n(БД)" as DB
database "Файловое\nхранилище" as FS

User -> UI: Вводит поисковый запрос
UI -> API: GET /search?q=... + Token
activate API

API -> API: Проверка валидности токена\nи уровня допуска (Clearance)

API -> DB: Поиск по fts_search\nJOIN с таблицей грифов\nWHERE min_clearance <= user_level
activate DB
DB --> API: Список документов (ID, Title)
deactivate DB

API --> UI: JSON список документов
deactivate API
UI --> User: Отображение результатов

User -> UI: Выбирает документ,\nнажимает "Скачать"
UI -> API: GET /download/{doc_id} + Token
activate API

API -> DB: Проверка прав:\n1. Статус = published\n2. min_clearance <= user_level
activate DB
DB --> API: Доступ разрешен
deactivate DB

API -> FS: Чтение файла по file_path
activate FS
FS --> API: Поток данных (Binary)
deactivate FS

API -> API: Запись в Audit Log\n(action='download', ip, user_id)

API --> UI: FileResponse (attachment)
deactivate API
UI --> User: Скачивание файла
@enduml
```