-- =====================================================
-- Схема базы данных: Электронная библиотека ДПО
-- PostgreSQL 15+ (Postgres Pro / Tantor)
-- =====================================================

-- Включение расширений
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- =====================================================
-- СПРАВОЧНИКИ
-- =====================================================

-- Таблица ролей пользователей
CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) UNIQUE NOT NULL,
    clearance_level INT DEFAULT 0
);

-- Таблица уровней конфиденциальности
CREATE TABLE confidentiality_levels (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code VARCHAR(20) UNIQUE NOT NULL,
    label VARCHAR(100) NOT NULL,
    min_clearance INT NOT NULL
);

-- Таблица статусов авторских прав
CREATE TABLE copyright_statuses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code VARCHAR(30) UNIQUE NOT NULL,
    label VARCHAR(100) NOT NULL,
    restrictions JSONB DEFAULT '{}'::jsonb
);

-- =====================================================
-- ГРУППЫ (teacher_id FK added after users table)
-- =====================================================

CREATE TABLE groups (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) NOT NULL,
    description TEXT,
    teacher_id UUID NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- =====================================================
-- ПОЛЬЗОВАТЕЛИ
-- =====================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(64) UNIQUE NOT NULL,
    full_name VARCHAR(200),
    password_hash VARCHAR(128) NOT NULL,
    role_id UUID NOT NULL REFERENCES roles(id),
    department VARCHAR(100),
    group_id UUID REFERENCES groups(id),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Add FK from groups to users after both tables exist
ALTER TABLE groups ADD CONSTRAINT fk_groups_teacher FOREIGN KEY (teacher_id) REFERENCES users(id);

-- =====================================================
-- ДОКУМЕНТЫ
-- =====================================================

CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(300) NOT NULL,
    description TEXT,
    file_path VARCHAR(512) NOT NULL,
    file_size BIGINT NOT NULL,
    checksum_sha256 VARCHAR(64) NOT NULL,
    mime_type VARCHAR(100),
    conf_level_id UUID NOT NULL REFERENCES confidentiality_levels(id),
    copyright_id UUID NOT NULL REFERENCES copyright_statuses(id),
    owner_id UUID NOT NULL REFERENCES users(id),
    status VARCHAR(20) NOT NULL CHECK (status IN ('draft', 'pending', 'published', 'rejected', 'archived')),
    version INT DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Полнотекстовый поиск (русский язык)
ALTER TABLE documents ADD COLUMN fts_search tsvector;

UPDATE documents SET fts_search = to_tsvector('russian', coalesce(title, '') || ' ' || coalesce(description, ''));

CREATE INDEX idx_docs_fts ON documents USING gin(fts_search);

-- Триггер для автоматического обновления tsvector
CREATE OR REPLACE FUNCTION update_fts_search() RETURNS trigger AS $$
BEGIN
    NEW.fts_search := to_tsvector('russian', coalesce(NEW.title, '') || ' ' || coalesce(NEW.description, ''));
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_docs_fts_update
    BEFORE INSERT OR UPDATE ON documents
    FOR EACH ROW EXECUTE FUNCTION update_fts_search();

-- =====================================================
-- МЕТАДАННЫЕ ML
-- =====================================================

CREATE TABLE doc_ml_meta (
    doc_id UUID PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
    author VARCHAR(200),
    year INT,
    discipline VARCHAR(200),
    keywords TEXT[],
    confidence_scores JSONB DEFAULT '{}'::jsonb,
    model_version VARCHAR(20) NOT NULL,
    processed_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- =====================================================
-- КАТЕГОРИИ
-- =====================================================

CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) NOT NULL,
    description TEXT
);

CREATE TABLE doc_category (
    doc_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    category_id UUID NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    PRIMARY KEY (doc_id, category_id)
);

-- =====================================================
-- АУДИТ (APPEND-ONLY)
-- =====================================================

CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    doc_id UUID,
    action VARCHAR(50) NOT NULL,
    description TEXT,
    client_ip INET NOT NULL,
    context JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Запрет UPDATE/DELETE для аудита
REVOKE UPDATE, DELETE ON audit_log FROM PUBLIC;

-- =====================================================
-- ЗАПРОСЫ ДОСТУПА
-- =====================================================

CREATE TABLE access_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    doc_id UUID NOT NULL REFERENCES documents(id),
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    comment TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- =====================================================
-- ВЫДАННЫЕ ДОСТУПЫ
-- =====================================================

CREATE TABLE document_access (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    doc_id UUID NOT NULL REFERENCES documents(id),
    user_id UUID REFERENCES users(id),
    group_id UUID REFERENCES groups(id),
    granted_by UUID NOT NULL REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- =====================================================
-- ИНДЕКСЫ
-- =====================================================

-- B-Tree индексы для FK и частых запросов
CREATE INDEX idx_users_role ON users(role_id);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_active ON users(is_active);

CREATE INDEX idx_docs_owner ON documents(owner_id);
CREATE INDEX idx_docs_status ON documents(status);
CREATE INDEX idx_docs_conf ON documents(conf_level_id);
CREATE INDEX idx_docs_copyright ON documents(copyright_id);
CREATE INDEX idx_docs_created ON documents(created_at);

CREATE INDEX idx_audit_user ON audit_log(user_id);
CREATE INDEX idx_audit_doc ON audit_log(doc_id);
CREATE INDEX idx_audit_action ON audit_log(action);
CREATE INDEX idx_audit_created ON audit_log(created_at);

-- Нечёткий поиск по названию (pg_trgm)
CREATE INDEX idx_docs_title_trgm ON documents USING gin(title gin_trgm_ops);

-- GIN индексы для JSONB и массивов
CREATE INDEX idx_ml_keywords ON doc_ml_meta USING gin(keywords);
CREATE INDEX idx_ml_confidence ON doc_ml_meta USING gin(confidence_scores);

-- Индексы для групп и доступов
CREATE INDEX idx_users_group ON users(group_id);
CREATE INDEX idx_groups_teacher ON groups(teacher_id);
CREATE INDEX idx_access_requests_user ON access_requests(user_id);
CREATE INDEX idx_access_requests_doc ON access_requests(doc_id);
CREATE INDEX idx_access_requests_status ON access_requests(status);
CREATE INDEX idx_document_access_doc ON document_access(doc_id);
CREATE INDEX idx_document_access_user ON document_access(user_id);
CREATE INDEX idx_document_access_group ON document_access(group_id);

-- =====================================================
-- НАЧАЛЬНЫЕ ДАННЫЕ
-- =====================================================

-- Роли
INSERT INTO roles (name, clearance_level) VALUES
    ('student', 0),
    ('teacher', 1),
    ('methodist', 2),
    ('admin', 3),
    ('auditor', 4);

-- Уровни конфиденциальности
INSERT INTO confidentiality_levels (code, label, min_clearance) VALUES
    ('PUBLIC', 'Публичный', 0),
    ('DSP', 'Для служебного пользования', 1),
    ('CONF', 'Конфиденциально', 2);

-- Статусы авторских прав
INSERT INTO copyright_statuses (code, label, restrictions) VALUES
    ('FULL', 'Полные права', '{"can_copy": false, "can_distribute": false}'::jsonb),
    ('EDUCATION_ONLY', 'Только для образования', '{"can_copy": true, "can_distribute": false}'::jsonb),
    ('NO_COPY', 'Без ограничений', '{"can_copy": true, "can_distribute": true}'::jsonb),
    ('EXPIRED', 'Срок действия истёк', '{"can_copy": false, "can_distribute": false}'::jsonb);

-- Категории
INSERT INTO categories (name, description) VALUES
    ('Лекции', 'Учебные лекции'),
    ('Практические', 'Практические занятия'),
    ('Методические указания', 'Методические материалы'),
    ('Тесты и экзамены', 'Материалы для тестирования'),
    ('Научные статьи', 'Научные публикации');

-- Тестовые пользователи (пароль: 123)
-- Хэши сгенерированы через bcrypt
INSERT INTO users (username, full_name, password_hash, role_id, department) VALUES
    ('admin', 'Иванов Иван Иванович', '$2b$12$7k9edkecy9yI8Qt8m8FG8e84RRPIfZIBFYIktq140/njD/evph7BC', (SELECT id FROM roles WHERE name = 'admin'), 'Администрация'),
    ('student', 'Петров Пётр Петрович', '$2b$12$7k9edkecy9yI8Qt8m8FG8e84RRPIfZIBFYIktq140/njD/evph7BC', (SELECT id FROM roles WHERE name = 'student'), 'ИТ-группа 1'),
    ('teacher', 'Сидорова Мария Александровна', '$2b$12$7k9edkecy9yI8Qt8m8FG8e84RRPIfZIBFYIktq140/njD/evph7BC', (SELECT id FROM roles WHERE name = 'teacher'), 'Кафедра информатики'),
    ('methodist', 'Козлова Елена Николаевна', '$2b$12$eubZr44uaMX3HW4hLBVfqOriDebK8Wi3LyNxECUlenorAuPJiwPUG', (SELECT id FROM roles WHERE name = 'methodist'), 'Учебная часть');
