-- =====================================================================================
-- P05 EduNile Online Academy - Star schema (DDL)                          Deliverable D4
-- Dialect : SQLite 3.35+ (portable: types/constraints map 1:1 to PostgreSQL / MySQL / SQL Server;
--           in PostgreSQL use DATE / TIMESTAMP / NUMERIC(5,2) / SMALLINT for the TEXT/REAL columns noted).
-- Design  : FACT  assessment_attempts  (grain = one row per assessment attempt)
--           DIMS  students, courses, dim_date (dim_date is joined twice: due date and submission date)
-- Business rules enforced by constraints: BR-01 (PK), BR-02, BR-03, BR-04, BR-06, BR-07 (FKs), BR-08, BR-09.
-- =====================================================================================
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS vw_student_summary;
DROP TABLE IF EXISTS assessment_attempts;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS dim_date;

-- ---------------------------------------------------------------- dim_date (generated)
CREATE TABLE dim_date (
    full_date   TEXT     NOT NULL PRIMARY KEY,                       -- 'YYYY-MM-DD'
    year        INTEGER  NOT NULL,
    quarter     INTEGER  NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month       INTEGER  NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name  TEXT     NOT NULL,
    week        INTEGER  NOT NULL CHECK (week BETWEEN 1 AND 53),    -- ISO week
    weekday     TEXT     NOT NULL,
    is_weekend  INTEGER  NOT NULL CHECK (is_weekend IN (0, 1))      -- Friday/Saturday
);

-- ---------------------------------------------------------------- dimension: students
CREATE TABLE students (
    student_id         TEXT     NOT NULL PRIMARY KEY
                       CHECK (student_id GLOB 'STU[0-9][0-9][0-9][0-9][0-9]'),         -- BR-07 key format
    full_name          TEXT     NOT NULL,
    gender             TEXT     NOT NULL CHECK (gender IN ('M', 'F')),
    birth_date         TEXT     NOT NULL,
    governorate        TEXT     NOT NULL CHECK (governorate IN
                       ('Cairo','Giza','Alexandria','Sharqia','Qalyubia','Dakahlia','Gharbia','Beheira','Monufia','Minya',
                        'Assiut','Ismailia','Suez','Sohag','Damietta','Faiyum','Port Said','Qena','Aswan','Luxor')),  -- BR-08
    program            TEXT     NOT NULL CHECK (program IN
                       ('Data Science','Web Development','Cyber Security','Business','Engineering Prep')),
    enrollment_date    TEXT     NOT NULL,
    scholarship        TEXT     NOT NULL CHECK (scholarship IN ('Yes', 'No')),                       -- BR-08
    study_mode         TEXT     NOT NULL CHECK (study_mode IN ('Online', 'Hybrid', 'On-Campus')),
    age_at_enrollment  REAL
);

-- ---------------------------------------------------------------- dimension: courses
CREATE TABLE courses (
    course_id     TEXT     NOT NULL PRIMARY KEY CHECK (course_id GLOB 'CRS[0-9][0-9][0-9]'),
    course_name   TEXT     NOT NULL,
    program       TEXT     NOT NULL CHECK (program IN
                  ('Data Science','Web Development','Cyber Security','Business','Engineering Prep')),
    level         TEXT     NOT NULL CHECK (level IN ('Beginner', 'Intermediate', 'Advanced')),
    instructor    TEXT     NOT NULL,
    credit_hours  INTEGER  NOT NULL CHECK (credit_hours > 0)
);

-- ---------------------------------------------------------------- fact: assessment_attempts
CREATE TABLE assessment_attempts (
    attempt_id           TEXT     NOT NULL PRIMARY KEY,                                           -- BR-01
    student_id           TEXT     NOT NULL REFERENCES students (student_id),                      -- BR-07
    course_id            TEXT     NOT NULL REFERENCES courses  (course_id),                       -- BR-07
    assessment_type      TEXT     NOT NULL CHECK (assessment_type IN ('Quiz','Assignment','Midterm','Final','Project')),
    due_datetime         TEXT     NOT NULL,                                                       -- 'YYYY-MM-DD HH:MM:SS'
    submission_datetime  TEXT,                                                                    -- NULL for Missing (BR-04)
    due_date             TEXT     NOT NULL REFERENCES dim_date (full_date),
    submission_date      TEXT              REFERENCES dim_date (full_date),
    attempt_no           INTEGER  NOT NULL CHECK (attempt_no IN (1, 2, 3)),
    score                REAL,                                                                    -- NULL for Missing/Submitted (BR-04)
    max_score            INTEGER  NOT NULL,
    score_pct            REAL,                                                                    -- BR-09: score / max_score * 100
    is_passed            INTEGER  CHECK (is_passed IN (0, 1)),                                    -- score_pct >= 50
    time_spent_min       REAL     CHECK (time_spent_min > 0 AND time_spent_min <= 2880),          -- BR-06
    device               TEXT     CHECK (device IN ('Laptop','Mobile','Tablet','Lab PC')),
    status               TEXT     NOT NULL CHECK (status IN ('Graded','Submitted','Missing')),
    is_late              INTEGER  CHECK (is_late IN (0, 1)),                                      -- BR-05
    lead_time_hours      REAL,                                                                    -- (due - submission) in hours
    submission_hour      INTEGER  CHECK (submission_hour BETWEEN 0 AND 23),
    due_year             INTEGER  NOT NULL,
    due_month            INTEGER  NOT NULL,
    due_month_name       TEXT     NOT NULL,
    due_weekday          TEXT     NOT NULL,
    sub_year             INTEGER,
    sub_month            INTEGER,
    sub_month_name       TEXT,
    sub_weekday          TEXT,

    -- BR-02: max_score is fixed per assessment type
    CONSTRAINT ck_max_by_type CHECK (
           (assessment_type = 'Quiz'       AND max_score = 10)
        OR (assessment_type = 'Assignment' AND max_score = 20)
        OR (assessment_type = 'Midterm'    AND max_score = 30)
        OR (assessment_type = 'Project'    AND max_score = 40)
        OR (assessment_type = 'Final'      AND max_score = 50)),
    -- BR-03: score numeric between 0 and max_score
    CONSTRAINT ck_score_range CHECK (score IS NULL OR (score >= 0 AND score <= max_score)),
    -- BR-04: Missing = nothing submitted; Submitted = not graded; Graded = has a score
    CONSTRAINT ck_missing   CHECK (status <> 'Missing'   OR (submission_datetime IS NULL AND score IS NULL AND time_spent_min IS NULL)),
    CONSTRAINT ck_submitted CHECK (status <> 'Submitted' OR score IS NULL),
    CONSTRAINT ck_graded    CHECK (status <> 'Graded'    OR (score IS NOT NULL AND score_pct IS NOT NULL AND is_passed IS NOT NULL)),
    CONSTRAINT ck_late_needs_submission CHECK (is_late IS NULL OR submission_datetime IS NOT NULL)
);

-- ---------------------------------------------------------------- indexes (date + foreign keys + filters)
CREATE INDEX ix_att_student      ON assessment_attempts (student_id);
CREATE INDEX ix_att_course       ON assessment_attempts (course_id);
CREATE INDEX ix_att_due_date     ON assessment_attempts (due_date);
CREATE INDEX ix_att_sub_date     ON assessment_attempts (submission_date);
CREATE INDEX ix_att_status       ON assessment_attempts (status);
CREATE INDEX ix_att_type         ON assessment_attempts (assessment_type);
CREATE INDEX ix_att_student_due  ON assessment_attempts (student_id, due_datetime);
CREATE INDEX ix_students_program ON students (program);
CREATE INDEX ix_courses_program  ON courses (program);
