-- =====================================================================================
-- P05 - Validation queries (Deliverable D5) - run AFTER sql/load_db.py has loaded the clean files.
-- Every query returns the number of problems; the expected value is 0 (row-count checks are compared with the CSVs in load_db.py).
-- =====================================================================================

-- V01 | row counts per table (compare with data/clean/*.csv)
SELECT 'assessment_attempts' AS table_name, COUNT(*) AS row_count FROM assessment_attempts
UNION ALL SELECT 'students', COUNT(*) FROM students
UNION ALL SELECT 'courses',  COUNT(*) FROM courses
UNION ALL SELECT 'dim_date', COUNT(*) FROM dim_date;

-- V02 | orphan student keys (expected 0)
SELECT COUNT(*) AS orphan_students FROM assessment_attempts a LEFT JOIN students s ON s.student_id = a.student_id WHERE s.student_id IS NULL;

-- V03 | orphan course keys (expected 0)
SELECT COUNT(*) AS orphan_courses FROM assessment_attempts a LEFT JOIN courses c ON c.course_id = a.course_id WHERE c.course_id IS NULL;

-- V04 | orphan due dates / submission dates in dim_date (expected 0 / 0)
SELECT (SELECT COUNT(*) FROM assessment_attempts a LEFT JOIN dim_date d ON d.full_date = a.due_date WHERE d.full_date IS NULL)        AS orphan_due_dates,
       (SELECT COUNT(*) FROM assessment_attempts a LEFT JOIN dim_date d ON d.full_date = a.submission_date
         WHERE a.submission_date IS NOT NULL AND d.full_date IS NULL)                                                                  AS orphan_submission_dates;

-- V05 | duplicate primary keys (expected 0 / 0 / 0)
SELECT (SELECT COUNT(*) - COUNT(DISTINCT attempt_id) FROM assessment_attempts) AS dup_attempts,
       (SELECT COUNT(*) - COUNT(DISTINCT student_id) FROM students)            AS dup_students,
       (SELECT COUNT(*) - COUNT(DISTINCT course_id)  FROM courses)             AS dup_courses;

-- V06 | business-rule violations still present (all expected 0)
SELECT SUM(CASE WHEN status='Graded' AND (score < 0 OR score > max_score) THEN 1 ELSE 0 END)                     AS bad_scores,
       SUM(CASE WHEN status='Missing' AND (submission_datetime IS NOT NULL OR score IS NOT NULL OR time_spent_min IS NOT NULL) THEN 1 ELSE 0 END) AS bad_missing_rows,
       SUM(CASE WHEN time_spent_min IS NOT NULL AND (time_spent_min <= 0 OR time_spent_min > 2880) THEN 1 ELSE 0 END) AS bad_time_spent,
       SUM(CASE WHEN is_late IS NOT NULL AND is_late <> (CASE WHEN submission_datetime > due_datetime THEN 1 ELSE 0 END) THEN 1 ELSE 0 END) AS bad_late_flag,
       SUM(CASE WHEN status='Graded' AND ABS(score_pct - score * 100.0 / max_score) > 0.01 THEN 1 ELSE 0 END)     AS bad_score_pct
FROM assessment_attempts;

-- V07 | official values only (expected 0 rows returned)
SELECT 'assessment_type' AS col, assessment_type AS value, COUNT(*) AS n FROM assessment_attempts
 WHERE assessment_type NOT IN ('Quiz','Assignment','Midterm','Final','Project') GROUP BY assessment_type
UNION ALL
SELECT 'scholarship', scholarship, COUNT(*) FROM students WHERE scholarship NOT IN ('Yes','No') GROUP BY scholarship;
