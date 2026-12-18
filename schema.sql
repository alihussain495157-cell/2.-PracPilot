-- ==========================================
-- PracPilot Database Schema
-- ==========================================

-- 1. USERS TABLE
-- Stores student account information.

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    full_name TEXT NOT NULL,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,

    password_hash TEXT NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 2. SUBJECTS TABLE
-- Each subject belongs to one student.

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL,

    name TEXT NOT NULL,
    code TEXT,
    semester TEXT,
    description TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    UNIQUE(user_id, code)
);


-- 3. PRACTICALS TABLE
-- Each practical belongs to one subject.

CREATE TABLE IF NOT EXISTS practicals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    subject_id INTEGER NOT NULL,

    title TEXT NOT NULL,
    objective TEXT,
    theory TEXT,
    procedure TEXT,
    observations TEXT,
    result TEXT,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending', 'completed')),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (subject_id)
        REFERENCES subjects(id)
        ON DELETE CASCADE
);


-- 4. VIVA QUESTIONS TABLE
-- Each question belongs to one practical.

CREATE TABLE IF NOT EXISTS viva_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    practical_id INTEGER NOT NULL,

    question TEXT NOT NULL,
    answer TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (practical_id)
        REFERENCES practicals(id)
        ON DELETE CASCADE
);


-- DATABASE INDEXES

CREATE INDEX IF NOT EXISTS idx_subjects_user_id
ON subjects(user_id);

CREATE INDEX IF NOT EXISTS idx_practicals_subject_id
ON practicals(subject_id);

CREATE INDEX IF NOT EXISTS idx_viva_practical_id
ON viva_questions(practical_id);
