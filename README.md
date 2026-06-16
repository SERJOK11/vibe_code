# 📚 Электронная библиотека ДПО

> **Тема ВКР:** Разработка информационной системы управления электронной библиотекой для организации дополнительного профессионального образования

> [!info] Стек технологий
> Python 3.11 / FastAPI | React 18 | PostgreSQL 15 | scikit-learn | Docker Compose + Apache

---

## 📋 Навигация по проекту

| Документ | Описание |
|----------|----------|
| [[Главная]] | Обзор проекта, чек-лист разработки |
| [[Контекст]] | Контекст ВКР, требования, стек, прогресс |
| [[01-Архитектура-и-Схема]] | Клиент-серверная схема, компоненты, workflow |
| [[02-Таблицы-БД]] | ER-диаграмма, спецификации таблиц, SQL |
| [[03-ML-пайплайн]] | ML-компонент: классификация, извлечение метаданных |
| [[PlanUML диаграммы]] | UML Use Case, Sequence, Component диаграммы |
| [[Front]] | Описание экранов интерфейса |

---

## 🗂️ Структура проекта

```
DipSoft/
│
├── 📄 README.md                    ← Этот файл
├── 📄 Главная.md                   ← Обзор проекта для Obsidian
├── 📄 Контекст.md                  ← Контекст ВКР (обновлённый)
├── 📄 docker-compose.yml           ← Оркестрация контейнеров
│
├── 📁 sql/                         ← SQL-схема базы данных
│   └── 📄 schema.sql               ← CREATE TABLE, индексы, триггеры, seed data
│
├── 📁 apache/                      ← Конфигурация веб-сервера
│   ├── 📄 httpd.conf               ← Apache: reverse proxy, SSL, модули
│   └── 📁 ssl/                     ← Сертификаты (self-signed для теста)
│
├── 📁 backend/                     ← Python FastAPI backend
│   ├── 📄 Dockerfile               ← Сборка контейнера backend
│   ├── 📄 requirements.txt         ← Python зависимости
│   └── 📁 app/                     ← Исходный код приложения
│       ├── 📄 __init__.py
│       ├── 📄 main.py              ← Точка входа FastAPI, подключение роутеров
│       ├── 📄 config.py            ← Pydantic Settings, переменные окружения
│       ├── 📄 database.py          ← SQLAlchemy async engine, сессии
│       │
│       ├── 📁 models/              ← ORM-модели (SQLAlchemy)
│       │   ├── 📄 __init__.py      ← Экспорт всех моделей
│       │   ├── 📄 user.py          ← User, Role
│       │   ├── 📄 document.py      ← Document, DocMLMeta, Category, DocCategory
│       │   ├── 📄 audit.py         ← AuditLog
│       │   └── 📄 reference.py     ← ConfidentialityLevel, CopyrightStatus
│       │
│       ├── 📁 routers/             ← API эндпоинты
│       │   ├── 📄 __init__.py
│       │   ├── 📄 auth.py          ← /api/auth: login, register, me
│       │   ├── 📄 documents.py     ← /api/documents: CRUD, upload, download, approve
│       │   ├── 📄 search.py        ← /api/search: full-text, suggest
│       │   ├── 📄 audit.py         ← /api/audit: просмотр журнала
│       │   └── 📄 admin.py         ← /api/admin: управление пользователями
│       │
│       ├── 📁 services/            ← Бизнес-логика
│       │   └── 📄 ml_service.py    ← Интеграция ML с загрузкой документов
│       │
│       ├── 📁 middleware/          ← Middleware
│       │   └── 📄 audit.py         ← Логирование всех запросов в audit_log
│       │
│       └── 📁 ml/                  ← ML-модуль
│           ├── 📄 __init__.py
│           ├── 📄 classifier.py    ← TF-IDF + Naive Bayes классификатор
│           └── 📄 metadata_extractor.py ← Извлечение автора, года, ключевых слов
│
├── 📁 frontend/                    ← React SPA
│   ├── 📄 Dockerfile               ← Сборка контейнера frontend
│   ├── 📄 package.json             ← NPM зависимости
│   ├── 📄 vite.config.js           ← Vite: прокси /api на backend
│   ├── 📄 index.html               ← Entry point HTML
│   └── 📁 src/                     ← Исходный код
│       ├── 📄 main.jsx             ← ReactDOM render
│       ├── 📄 App.jsx              ← Роутинг, PrivateRoute, Layout
│       ├── 📄 index.css            ← Глобальные стили (CSS variables)
│       │
│       ├── 📁 stores/              ← Zustand stores
│       │   └── 📄 authStore.js     ← Auth state: login, logout, mock users
│       │
│       ├── 📁 services/            ← API клиент
│       │   └── 📄 mockApi.js       ← Mock данные для демо (без backend)
│       │
│       ├── 📁 components/          ← Переиспользуемые компоненты
│       │   └── 📄 Layout.jsx       ← Sidebar + TopBar + Outlet
│       │
│       └── 📁 screens/             ← Экраны приложения
│           ├── 📄 Auth.jsx         ← Форма входа
│           ├── 📄 Catalog.jsx      ← Каталог документов (поиск, фильтры, карточки)
│           ├── 📄 DocumentView.jsx ← Просмотр документа (метаданные, ML-теги)
│           ├── 📄 Upload.jsx       ← Загрузка файлов (Drag&Drop, timeline)
│           └── 📄 Admin.jsx        ← Админ-панель (пользователи, аудит)
│
├── 📁 01-Архитектура-и-Схема.md    ← Документация архитектуры
├── 📁 02-Таблицы-БД.md             ← Документация БД
├── 📁 03-ML-пайплайн.md            ← Документация ML
├── 📁 Front/                       ← Описание UI для ВКР
│   ├── 📄 00-Навигация-и-Принципы-UI.md.md
│   ├── 📄 01-Экран-Авторизации.md.md
│   ├── 📄 02-Главная-Каталог.md.md
│   ├── 📄 03-Просмотр-Документа.md.md
│   ├── 📄 04-Загрузка-и-Модерация.md.md
│   ├── 📄 05-Админ-Панель.md.md
│   └── 📄 06-Подготовка-скриншотов-для-ВКР.md.md
│
└── 📁 PlanUML диаграммы/           ← UML-диаграммы
    ├── 📄 USE-Case Диаграмма прецедентов.md
    ├── 📄 UML Диаграмма последовательности (Sequence Diagram) — Сценарий «Загрузка и ML».md
    ├── 📄 UML Диаграмма последовательности (Sequence Diagram) — Сценарий «Поиск и Скачивание».md
    └── 📄 Диаграмма компонентной структуры ИС.md
```

---

## 🔧 Backend (FastAPI)

### Точка входа — [[backend/app/main.py]]

```python
app = FastAPI(title="Электронная библиотека ДПО")
```

Подключает 5 роутеров:
- `/api/auth` → [[backend/app/routers/auth.py]]
- `/api/documents` → [[backend/app/routers/documents.py]]
- `/api/search` → [[backend/app/routers/search.py]]
- `/api/audit` → [[backend/app/routers/audit.py]]
- `/api/admin` → [[backend/app/routers/admin.py]]

### Конфигурация — [[backend/app/config.py]]

Pydantic Settings с переменными:
- `DATABASE_URL` — строка подключения к PostgreSQL
- `SECRET_KEY` — секрет для JWT
- `ACCESS_TOKEN_EXPIRE_MINUTES` — время жизни токена (30 мин)
- `UPLOAD_DIR` — папка для загрузки файлов
- `ALLOWED_MIME_TYPES` — PDF, DOCX, PPTX

### База данных — [[backend/app/database.py]]

Async SQLAlchemy engine + session factory. Функция `get_db()` для Dependency Injection.

### ORM-модели — [[backend/app/models/]]

| Файл | Модели | Таблица БД |
|------|--------|------------|
| [[backend/app/models/user.py]] | `User`, `Role` | `users`, `roles` |
| [[backend/app/models/document.py]] | `Document`, `DocMLMeta`, `Category`, `DocCategory` | `documents`, `doc_ml_meta`, `categories`, `doc_category` |
| [[backend/app/models/audit.py]] | `AuditLog` | `audit_log` |
| [[backend/app/models/reference.py]] | `ConfidentialityLevel`, `CopyrightStatus` | `confidentiality_levels`, `copyright_statuses` |

### API эндпоинты — [[backend/app/routers/]]

#### [[backend/app/routers/auth.py]] — Аутентификация

| Метод | Путь | Описание | Роли |
|-------|------|----------|------|
| POST | `/api/auth/login` | Вход, получение JWT | Все |
| POST | `/api/auth/register` | Регистрация нового пользователя | Все |
| GET | `/api/auth/me` | Текущий пользователь | Авторизованные |

**Зависимости:** `get_current_user()` — проверка JWT, возврат `User`.

#### [[backend/app/routers/documents.py]] — Документы

| Метод | Путь | Описание | Роли |
|-------|------|----------|------|
| GET | `/api/documents/` | Список документов | Все |
| GET | `/api/documents/{id}` | Метаданные документа | Все |
| POST | `/api/documents/upload` | Загрузка файла | teacher, methodist |
| POST | `/api/documents/{id}/submit` | Отправка на модерацию | Владелец |
| POST | `/api/documents/{id}/approve` | Одобрение | methodist, admin |
| POST | `/api/documents/{id}/reject` | Отклонение | methodist, admin |
| GET | `/api/documents/{id}/download` | Скачивание файла | По clearance |

**Проверки:** MIME-типы, размер (100 МБ), SHA-256 контрольная сумма, RBAC + ABAC.

#### [[backend/app/routers/search.py]] — Поиск

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/api/search/?q=...` | Полнотекстовый поиск (tsvector + pg_trgm) |
| GET | `/api/search/suggest?q=...` | Подсказки (нечёткий поиск) |

**Фильтры:** `category`, `year_from`, `year_to`, `discipline`, `status`.

#### [[backend/app/routers/audit.py]] — Аудит

| Метод | Путь | Описание | Роли |
|-------|------|----------|------|
| GET | `/api/audit/` | Журнал действий | admin, auditor |
| GET | `/api/audit/stats` | Статистика по действиям | admin, auditor |

**Фильтры:** `user_id`, `action`, `date_from`, `date_to`.

#### [[backend/app/routers/admin.py]] — Администрирование

| Метод | Путь | Описание | Роли |
|-------|------|----------|------|
| GET | `/api/admin/users` | Список пользователей | admin |
| PUT | `/api/admin/users/{id}/role` | Смена роли | admin |
| PUT | `/api/admin/users/{id}` | Обновление данных | admin |
| GET | `/api/admin/roles` | Список ролей | Все |

### ML-модуль — [[backend/app/ml/]]

| Файл | Описание |
|------|----------|
| [[backend/app/ml/classifier.py]] | `DocumentClassifier` — TF-IDF + Naive Bayes. Методы: `predict(text)`, `extract_keywords(text)` |
| [[backend/app/ml/metadata_extractor.py]] | `MetadataExtractor` — Regex для автора (ФИО), года (1900-2099). Метод: `extract_metadata()` |
| [[backend/app/services/ml_service.py]] | `MLService` — оркестрация: чтение файла → классификация → извлечение → сохранение в `doc_ml_meta` |

**Формула Naive Bayes:**
$$P(C_k|D) \propto P(C_k) \cdot \prod_{i=1}^{n} P(w_i|C_k)$$

### Middleware — [[backend/app/middleware/audit.py]]

`AuditMiddleware` — перехватывает все запросы к `/api/*`, извлекает `user_id` из JWT, записывает в `audit_log`:
- `action` — тип операции (login, view, download, upload, approve, reject)
- `client_ip` — IP клиента
- `context` — метод, путь, query params, status code

---

## 🎨 Frontend (React)

### Роутинг — [[frontend/src/App.jsx]]

```
/auth          → Auth (публичный)
/catalog       → Catalog (все роли)
/document/:id  → DocumentView (все роли)
/upload        → Upload (teacher, methodist)
/admin         → Admin (admin)
```

**PrivateRoute** — проверяет `isAuthenticated` и `roles[]`.

### Состояние — [[frontend/src/stores/authStore.js]]

Zustand store:
- `user` — текущий пользователь (id, username, role, clearance_level, department)
- `token` — JWT (в localStorage)
- `login(username, password)` — аутентификация через mock
- `logout()` — очистка localStorage
- `initAuth()` — восстановление сессии при загрузке

### Mock API — [[frontend/src/services/mockApi.js]]

6 документов, 6 записей аудита, 5 пользователей. Все запросы с `setTimeout 200-1000ms` для имитации сети.

### Экраны — [[frontend/src/screens/]]

#### [[frontend/src/screens/Auth.jsx]]

Форма входа с валидацией, toggle visibility пароля, демо-аккаунты внизу.

**Демо:** `student/123`, `teacher/123`, `admin/123`.

#### [[frontend/src/screens/Catalog.jsx]]

- Поисковая строка с debounce
- Фильтры: статус, уровень конфиденциальности, год
- Сетка карточек (3 колонки desktop, 1 mobile)
- Пагинация (6 элементов на страницу)
- Бейджи: `badge-public`, `badge-dsp`, `badge-conf`
- Документы с `min_clearance > user.clearance_level` затемнены

#### [[frontend/src/screens/DocumentView.jsx]]

- Метаданные в таблице (автор, год, дисциплина, размер, версия)
- Предпросмотр (заглушка для PDF)
- ML-теги с progress bar confidence
- Кнопка скачивания / запроса доступа
- Форма комментария к заявке

#### [[frontend/src/screens/Upload.jsx]]

- Drag & Drop зона (PDF, DOCX, PPTX, до 100 МБ)
- Форма метаданных (название, описание, уровень, категория)
- Timeline статусов: Загрузка → На проверке → ML-обработка → Опубликовано
- Имитация ML-обработки (setTimeout 3с + 2с)

#### [[frontend/src/screens/Admin.jsx]]

3 вкладки:
- **Пользователи:** таблица + модальное окно редактирования роли/допуска
- **Журнал аудита:** дата, пользователь, действие, IP, контекст (JSON)
- **Справочники:** роли (5), уровни конфиденциальности (3)

### Стилизация — [[frontend/src/index.css]]

CSS variables:
```css
--primary: #1E3A8A;
--bg: #F3F4F6;
--success: #10B981;
--error: #EF4444;
```

Компоненты: `.btn`, `.card`, `.badge`, `.table`, `.grid`, `.upload-zone`, `.timeline`.

---

## 🗄️ База данных (PostgreSQL)

Схема: [[sql/schema.sql]] — 8 таблиц, расширения `uuid-ossp` + `pg_trgm`.

| Таблица | Описание | Ключевые поля |
|---------|----------|---------------|
| `roles` | Роли пользователей | `name` (unique), `clearance_level` |
| `users` | Пользователи | `username` (unique), `password_hash` (bcrypt), `role_id` (FK) |
| `documents` | Документы | `title`, `file_path`, `status` (CHECK), `fts_search` (tsvector) |
| `confidentiality_levels` | Грифы | `code` (PUBLIC/DSP/CONF), `min_clearance` |
| `copyright_statuses` | Авторские права | `code`, `restrictions` (JSONB) |
| `doc_ml_meta` | ML-метаданные | `author`, `year`, `discipline`, `keywords` (TEXT[]), `confidence_scores` (JSONB) |
| `categories` | Категории | `name`, `description` |
| `doc_category` | Связь M:N | `doc_id` + `category_id` |
| `audit_log` | Аудит (append-only) | `action`, `client_ip` (INET), `context` (JSONB) |

**Индексы:**
- B-tree на FK: `idx_users_role`, `idx_docs_owner`, `idx_audit_user`
- GIN на tsvector: `idx_docs_fts` (полнотекстовый поиск)
- GIN на trigram: `idx_docs_title_trgm` (нечёткий поиск)
- GIN на JSONB: `idx_ml_confidence`
- GIN на массив: `idx_ml_keywords`

**Триггер:** `trg_docs_fts_update` — автообновление `fts_search` при INSERT/UPDATE.

**Безопасность:** `REVOKE UPDATE, DELETE ON audit_log` — аудит неизменяем.

---

## 🐳 Docker Compose

[[docker-compose.yml]] — 4 сервиса:

| Сервис | Образ | Порт | Описание |
|--------|-------|------|----------|
| `db` | postgres:15-alpine | 5432 | PostgreSQL с init script |
| `backend` | ./backend/Dockerfile | 8000 | FastAPI + SQLAlchemy |
| `frontend` | ./frontend/Dockerfile | — | React build → httpd |
| `web` | httpd:2.4-alpine | 80, 443 | Apache reverse proxy |

**Volumes:** `postgres_data`, `upload_data`, `ml_models`, `frontend_dist`.

**Сеть:** `dpo_network` (bridge).

---

## 🌐 Apache Reverse Proxy

[[apache/httpd.conf]]:

- HTTP → HTTPS редирект
- SSL: `SSLEngine on`, сертификаты в `ssl/`
- Проксирование: `/api/` → `backend:8000`
- Статика: React build → `/usr/local/apache2/htdocs`
- SPA: `FallbackResource /index.html`
- Заголовки безопасности: HSTS, X-Content-Type-Options, X-Frame-Options, CSP

---

## 🤖 ML-пайплайн

Подробное описание: [[03-ML-пайплайн]]

### Классификация

- **Алгоритм:** MultinomialNB (Наивный байесовский)
- **Векторизация:** TF-IDF (max_features=10000, ngram_range=(1,2))
- **Классы:** Информатика, Математика, Педагогика, Экономика
- **Модель:** `.pkl` в `/app/ml_models/classifier.pkl`
- **Версия:** дата создания (`YYYY.MM.DD`)

### Извлечение метаданных

| Поле | Метод | Паттерн |
|------|-------|---------|
| Автор | Regex | `[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+` |
| Год | Regex | `(?:19|20)\d{2}` |
| Дисциплина | Классификатор | `pipeline.predict(text)` |
| Ключевые слова | TF-IDF | Топ-5 слов по весу |

### Confidence Scores

JSONB в `doc_ml_meta.confidence_scores`:
```json
{
  "Информатика": 0.85,
  "Математика": 0.10,
  "Педагогика": 0.03,
  "Экономика": 0.02
}
```

---

## 🔐 Безопасность

| Мера | Реализация |
|------|------------|
| Аутентификация | JWT (HS256, 30 мин) |
| Пароли | bcrypt (passlib) |
| RBAC | 5 ролей, проверка в Depends |
| ABAC | `clearance_level` vs `min_clearance` |
| Аудит | Append-only `audit_log`, middleware |
| Файлы | SHA-256 checksum, проверка MIME |
| Сеть | TLS 1.3 (Apache SSL) |
| Заголовки | HSTS, CSP, X-Frame-Options |

---

## 🚀 Быстрый старт

### 1. Установка Docker

Скачайте и установите [Docker Desktop](https://www.docker.com/products/docker-desktop/).

### 2. Клонирование

```bash
git clone <repo-url>
cd DipSoft
```

### 3. Запуск

```bash
docker-compose up -d
```

### 4. Проверка

- **Frontend:** http://localhost
- **API Docs:** http://localhost:8000/docs
- **Health:** http://localhost:8000/api/health

### 5. Демо-аккаунты

| Логин | Пароль | Роль | Допуск |
|-------|--------|------|--------|
| `student` | `123` | Слушатель | 0 |
| `teacher` | `123` | Преподаватель | 1 |
| `admin` | `123` | Администратор | 3 |

---

## 📊 Диаграммы

Все диаграммы в папке [[PlanUML диаграммы]]:

| Диаграмма | Формат | Описание |
|-----------|--------|----------|
| [[PlanUML диаграммы/USE-Case Диаграмма прецедентов]] | PlantUML | 5 акторов, 10 use cases |
| [[PlanUML диаграммы/UML Диаграмма последовательности (Sequence Diagram) — Сценарий «Поиск и Скачивание»]] | PlantUML | Проверка прав, поиск, скачивание |
| [[PlanUML диаграммы/UML Диаграмма последовательности (Sequence Diagram) — Сценарий «Загрузка и ML»]] | PlantUML | Загрузка, модерация, ML-обработка |
| [[PlanUML диаграммы/Диаграмма компонентной структуры ИС]] | Mermaid | Frontend → Backend → DB/Storage/ML |

---

## 📱 Экраны (Frontend)

Описание в папке [[Front]]:

| Экран | Файл | Описание |
|-------|------|----------|
| Авторизация | [[Front/01-Экран-Авторизации.md.md]] | JWT, демо-роли |
| Каталог | [[Front/02-Главная-Каталог.md.md]] | Поиск, фильтры, карточки |
| Просмотр | [[Front/03-Просмотр-Документа.md.md]] | Метаданные, ML-теги |
| Загрузка | [[Front/04-Загрузка-и-Модерация.md.md]] | Drag&Drop, timeline |
| Админ | [[Front/05-Админ-Панель.md.md]] | Пользователи, аудит |
| Скриншоты | [[Front/06-Подготовка-скриншотов-для-ВКР.md.md]] | Требования ГОСТ |
| UI-принципы | [[Front/00-Навигация-и-Принципы-UI.md.md]] | Layout, дизайн-система |

---

## 📝 Прогресс ВКР

| Глава | Статус | Документ |
|-------|--------|----------|
| 1.1–1.3 Анализ, аналоги, цели | ✅ Готово | [[Главная]] |
| 2.1 Проектирование БД | ✅ Готово | [[02-Таблицы-БД]] |
| 2.2 IDEF0/DFD/UML | ✅ Готово | [[PlanUML диаграммы]] |
| 2.3 ML-алгоритмы | ⏳ В работе | [[03-ML-пайплайн]] |
| 3.1 Выбор средств | ✅ Готово | [[Контекст]] |
| 3.2 Модульная структура | ✅ Готово | [[01-Архитектура-и-Схема]] |
| 3.3 UI интерфейс | ⏳ В работе | [[Front]] |
| Заключение | ⏳ Ожидает | — |

---

## 📌 Заметки для разработки

> [!tip] Хранение файлов
> Пути в БД, сами файлы на диске `/data/documents/`. Для грифов "ДСП" — отдельная папка с правами `chmod 600`.

> [!warning] Пароли
> Только `bcrypt` через `passlib`. Никаких plaintext.

> [!info] Поиск
> `pg_trgm` + `to_tsvector('russian')`. Не тянет Elasticsearch.

> [!note] Импортозамещение
> В тексте ВКР указывать Postgres Pro / Tantor, open-source лицензии, on-premise.

---

> [!cite] Ссылки
> - [[Контекст]] — полный контекст проекта
> - [[01-Архитектура-и-Схема]] — архитектурные решения
> - [[02-Таблицы-БД]] — схема БД
> - [[03-ML-пайплайн]] — ML-компонент
