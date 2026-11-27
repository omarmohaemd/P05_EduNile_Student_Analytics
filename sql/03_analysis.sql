-- =====================================================================================================
-- P05 EduNile - SQL business analysis (Deliverable D6)  |  Dialect: SQLite 3.35+  |  run with: python sql/run_analysis.py
-- Conventions
--   * graded attempt  = status 'Graded'   (score_pct is NULL otherwise)
--   * submission      = attempt with a usable submission_datetime (late / lead-time KPIs only use these rows)
--   * programme       = programme of the COURSE for course KPIs, programme of the STUDENT for student rankings (identical in this data)
--   * score_pct       = score / max_score * 100 (BR-09, pre-computed and validated in 02_load_validate.sql)
--   * each block starts with a header "-- BQ-xx | level | question"; blocks ending in a, b, c are parts of one question
-- =====================================================================================================


-- BQ-01 | Basic | How many students, courses and graded attempts are in the clean data? What is the overall average score %?
SELECT (SELECT COUNT(*) FROM students)                                     AS students_in_dimension,
       COUNT(DISTINCT a.student_id)                                        AS active_students,
       (SELECT COUNT(*) FROM courses)                                      AS courses,
       COUNT(DISTINCT a.course_id)                                         AS courses_with_attempts,
       COUNT(*)                                                            AS total_attempts,
       SUM(a.status = 'Graded')                                            AS graded_attempts,
       ROUND(AVG(CASE WHEN a.status = 'Graded' THEN a.score_pct END), 2)   AS overall_avg_score_pct
FROM assessment_attempts a;


-- BQ-02a | Basic | Average score % by programme
SELECT c.program,
       COUNT(*)                   AS graded_attempts,
       ROUND(AVG(a.score_pct), 2) AS avg_score_pct
FROM assessment_attempts a
JOIN courses c ON c.course_id = a.course_id
WHERE a.status = 'Graded'
GROUP BY c.program
ORDER BY avg_score_pct DESC;


-- BQ-02b | Basic | Average score % by assessment type
SELECT a.assessment_type,
       a.max_score,
       COUNT(*)                   AS graded_attempts,
       ROUND(AVG(a.score_pct), 2) AS avg_score_pct
FROM assessment_attempts a
WHERE a.status = 'Graded'
GROUP BY a.assessment_type, a.max_score
ORDER BY a.max_score;


-- BQ-02c | Basic | Average score % by programme x assessment type (matrix)
SELECT c.program,
       ROUND(AVG(CASE WHEN a.assessment_type = 'Quiz'       THEN a.score_pct END), 2) AS quiz,
       ROUND(AVG(CASE WHEN a.assessment_type = 'Assignment' THEN a.score_pct END), 2) AS assignment,
       ROUND(AVG(CASE WHEN a.assessment_type = 'Midterm'    THEN a.score_pct END), 2) AS midterm,
       ROUND(AVG(CASE WHEN a.assessment_type = 'Project'    THEN a.score_pct END), 2) AS project,
       ROUND(AVG(CASE WHEN a.assessment_type = 'Final'      THEN a.score_pct END), 2) AS final_exam,
       ROUND(AVG(a.score_pct), 2)                                                     AS all_types
FROM assessment_attempts a
JOIN courses c ON c.course_id = a.course_id
WHERE a.status = 'Graded'
GROUP BY c.program
ORDER BY all_types DESC;


-- BQ-03a | Basic | Pass rate (score % >= 50) per course - the 10 hardest courses (lowest pass rate)
WITH course_pass AS (
    SELECT c.course_id, c.course_name, c.program, c.level, c.instructor,
           COUNT(*)                                  AS graded_attempts,
           SUM(a.is_passed)                          AS passed_attempts,
           ROUND(100.0 * SUM(a.is_passed) / COUNT(*), 2) AS pass_rate_pct,
           ROUND(AVG(a.score_pct), 2)                AS avg_score_pct
    FROM assessment_attempts a
    JOIN courses c ON c.course_id = a.course_id
    WHERE a.status = 'Graded'
    GROUP BY c.course_id, c.course_name, c.program, c.level, c.instructor
)
SELECT RANK() OVER (ORDER BY pass_rate_pct ASC) AS difficulty_rank, *
FROM course_pass
ORDER BY pass_rate_pct ASC, course_id
LIMIT 10;


-- BQ-03b | Basic | Pass rate per course (all 60 courses)
SELECT c.course_id, c.course_name, c.program, c.level, c.instructor,
       COUNT(*)                                      AS graded_attempts,
       ROUND(100.0 * SUM(a.is_passed) / COUNT(*), 2) AS pass_rate_pct
FROM assessment_attempts a
JOIN courses c ON c.course_id = a.course_id
WHERE a.status = 'Graded'
GROUP BY c.course_id, c.course_name, c.program, c.level, c.instructor
ORDER BY pass_rate_pct ASC, c.course_id;


-- BQ-04a | Basic | Missing attempts per programme (count and Missing Rate = missing / all attempts)
SELECT c.program,
       COUNT(*)                                       AS attempts,
       SUM(a.status = 'Missing')                      AS missing_attempts,
       ROUND(100.0 * SUM(a.status = 'Missing') / COUNT(*), 2) AS missing_rate_pct
FROM assessment_attempts a
JOIN courses c ON c.course_id = a.course_id
GROUP BY c.program
ORDER BY missing_rate_pct DESC;


-- BQ-04b | Basic | Missing attempts per assessment type
SELECT a.assessment_type,
       COUNT(*)                                       AS attempts,
       SUM(a.status = 'Missing')                      AS missing_attempts,
       ROUND(100.0 * SUM(a.status = 'Missing') / COUNT(*), 2) AS missing_rate_pct
FROM assessment_attempts a
GROUP BY a.assessment_type
ORDER BY missing_rate_pct DESC;


-- BQ-04c | Basic | Missing attempts per programme x assessment type
SELECT c.program, a.assessment_type,
       COUNT(*)                                       AS attempts,
       SUM(a.status = 'Missing')                      AS missing_attempts,
       ROUND(100.0 * SUM(a.status = 'Missing') / COUNT(*), 2) AS missing_rate_pct
FROM assessment_attempts a
JOIN courses c ON c.course_id = a.course_id
GROUP BY c.program, a.assessment_type
ORDER BY c.program, a.max_score;


-- BQ-05a | Intermediate | What percentage of submissions are late? (overall and by assessment type)
WITH subs AS (
    SELECT assessment_type, max_score, is_late
    FROM assessment_attempts
    WHERE submission_datetime IS NOT NULL
)
SELECT 'ALL TYPES'                                   AS assessment_type,
       COUNT(is_late)                                AS submissions,
       SUM(is_late)                                  AS late_submissions,
       ROUND(100.0 * SUM(is_late) / COUNT(is_late), 2) AS late_rate_pct
FROM subs
UNION ALL
SELECT assessment_type, COUNT(is_late), SUM(is_late), ROUND(100.0 * SUM(is_late) / COUNT(is_late), 2)
FROM subs
GROUP BY assessment_type;


-- BQ-05b | Intermediate | Average score of late submissions vs on-time submissions (graded only)
SELECT CASE a.is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS submission_timing,
       COUNT(*)                                             AS graded_attempts,
       ROUND(AVG(a.score_pct), 2)                           AS avg_score_pct,
       ROUND(100.0 * SUM(a.is_passed) / COUNT(*), 2)        AS pass_rate_pct,
       ROUND(AVG(a.score_pct) - (SELECT AVG(score_pct) FROM assessment_attempts WHERE status = 'Graded' AND is_late = 0), 2) AS diff_vs_on_time_pp
FROM assessment_attempts a
WHERE a.status = 'Graded' AND a.is_late IS NOT NULL
GROUP BY a.is_late
ORDER BY a.is_late;


-- BQ-06a | Intermediate | At what hour of the day are most submissions made? (rank 1 = busiest hour)
SELECT a.submission_hour                                   AS hour_of_day,
       COUNT(*)                                            AS submissions,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS share_pct,
       RANK() OVER (ORDER BY COUNT(*) DESC)                AS busiest_rank
FROM assessment_attempts a
WHERE a.submission_hour IS NOT NULL
GROUP BY a.submission_hour
ORDER BY a.submission_hour;


-- BQ-06b | Intermediate | Submission hour for students ABOVE vs BELOW the 50% average score
WITH student_avg AS (
    SELECT student_id, AVG(score_pct) AS avg_score_pct
    FROM assessment_attempts
    WHERE status = 'Graded'
    GROUP BY student_id
), grp AS (
    SELECT student_id,
           CASE WHEN avg_score_pct >= 50 THEN 'At/above 50% average' ELSE 'Below 50% average' END AS performance_group
    FROM student_avg
)
SELECT g.performance_group, a.submission_hour AS hour_of_day,
       COUNT(*)                                                                         AS submissions,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY g.performance_group), 2) AS share_of_group_pct
FROM assessment_attempts a
JOIN grp g ON g.student_id = a.student_id
WHERE a.submission_hour IS NOT NULL
GROUP BY g.performance_group, a.submission_hour
ORDER BY g.performance_group, a.submission_hour;


-- BQ-07 | Intermediate | How many hours before the deadline do students submit on average, by assessment type? (positive = early)
SELECT a.assessment_type,
       COUNT(a.lead_time_hours)                                          AS submissions,
       ROUND(AVG(a.lead_time_hours), 2)                                  AS avg_lead_time_hours,
       ROUND(AVG(CASE WHEN a.is_late = 0 THEN a.lead_time_hours END), 2) AS avg_hours_early_on_time_only,
       ROUND(AVG(CASE WHEN a.is_late = 1 THEN -a.lead_time_hours END), 2) AS avg_hours_late_when_late
FROM assessment_attempts a
WHERE a.lead_time_hours IS NOT NULL
GROUP BY a.assessment_type
ORDER BY avg_lead_time_hours DESC;


-- BQ-08a | Intermediate | Does study mode affect the average score?
SELECT s.study_mode,
       COUNT(*)                                      AS graded_attempts,
       COUNT(DISTINCT s.student_id)                  AS students,
       ROUND(AVG(a.score_pct), 2)                    AS avg_score_pct,
       ROUND(100.0 * SUM(a.is_passed) / COUNT(*), 2) AS pass_rate_pct
FROM assessment_attempts a
JOIN students s ON s.student_id = a.student_id
WHERE a.status = 'Graded'
GROUP BY s.study_mode
ORDER BY avg_score_pct DESC;


-- BQ-08b | Intermediate | Does scholarship status affect the average score?
SELECT s.scholarship,
       COUNT(*)                                      AS graded_attempts,
       COUNT(DISTINCT s.student_id)                  AS students,
       ROUND(AVG(a.score_pct), 2)                    AS avg_score_pct,
       ROUND(100.0 * SUM(a.is_passed) / COUNT(*), 2) AS pass_rate_pct
FROM assessment_attempts a
JOIN students s ON s.student_id = a.student_id
WHERE a.status = 'Graded'
GROUP BY s.scholarship
ORDER BY avg_score_pct DESC;


-- BQ-08c | Intermediate | Study mode x scholarship (combined view)
SELECT s.study_mode, s.scholarship,
       COUNT(*)                   AS graded_attempts,
       ROUND(AVG(a.score_pct), 2) AS avg_score_pct
FROM assessment_attempts a
JOIN students s ON s.student_id = a.student_id
WHERE a.status = 'Graded'
GROUP BY s.study_mode, s.scholarship
ORDER BY s.study_mode, s.scholarship;


-- BQ-09 | Intermediate | Which instructors have the highest and lowest average score %? (top 5 / bottom 5 flagged)
WITH instructor_avg AS (
    SELECT c.instructor,
           COUNT(DISTINCT c.course_id) AS courses_taught,
           COUNT(*)                    AS graded_attempts,
           ROUND(AVG(a.score_pct), 2)  AS avg_score_pct
    FROM assessment_attempts a
    JOIN courses c ON c.course_id = a.course_id
    WHERE a.status = 'Graded'
    GROUP BY c.instructor
), ranked AS (
    SELECT *,
           RANK() OVER (ORDER BY avg_score_pct DESC) AS rank_highest,
           RANK() OVER (ORDER BY avg_score_pct ASC)  AS rank_lowest
    FROM instructor_avg
)
SELECT instructor, courses_taught, graded_attempts, avg_score_pct, rank_highest, rank_lowest,
       CASE WHEN rank_highest <= 5 THEN 'Top 5'
            WHEN rank_lowest  <= 5 THEN 'Bottom 5'
            ELSE '' END AS flag
FROM ranked
ORDER BY avg_score_pct DESC;


-- BQ-10 | Intermediate | Relation between time spent and score % per assessment type (time bands, graded rows with valid time)
WITH banded AS (
    SELECT a.assessment_type, a.max_score, a.score_pct,
           CASE WHEN a.time_spent_min <= 15  THEN '1) 1-15 min'
                WHEN a.time_spent_min <= 30  THEN '2) 16-30 min'
                WHEN a.time_spent_min <= 60  THEN '3) 31-60 min'
                WHEN a.time_spent_min <= 120 THEN '4) 61-120 min'
                WHEN a.time_spent_min <= 240 THEN '5) 121-240 min'
                ELSE '6) over 240 min' END AS time_band
    FROM assessment_attempts a
    WHERE a.status = 'Graded' AND a.time_spent_min IS NOT NULL
)
SELECT assessment_type, time_band,
       COUNT(*)                   AS graded_attempts,
       ROUND(AVG(score_pct), 2)   AS avg_score_pct
FROM banded
GROUP BY assessment_type, max_score, time_band
ORDER BY max_score, time_band;


-- BQ-11 | Advanced | Rank students inside each programme by average score % (window functions) - top 10 per programme
-- Only students with at least 5 graded attempts are ranked so that a lucky 1-2 attempt average cannot reach the top.
WITH student_scores AS (
    SELECT s.student_id, s.full_name, s.program, s.governorate,
           COUNT(*)                   AS graded_attempts,
           ROUND(AVG(a.score_pct), 2) AS avg_score_pct
    FROM assessment_attempts a
    JOIN students s ON s.student_id = a.student_id
    WHERE a.status = 'Graded'
    GROUP BY s.student_id, s.full_name, s.program, s.governorate
    HAVING COUNT(*) >= 5
), ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY program ORDER BY avg_score_pct DESC, graded_attempts DESC, student_id) AS row_no,
           RANK()       OVER (PARTITION BY program ORDER BY avg_score_pct DESC)                                    AS rank_in_program,
           DENSE_RANK() OVER (PARTITION BY program ORDER BY avg_score_pct DESC)                                    AS dense_rank_in_program
    FROM student_scores
)
SELECT program, row_no AS position, student_id, full_name, governorate, graded_attempts, avg_score_pct, rank_in_program, dense_rank_in_program
FROM ranked
WHERE row_no <= 10
ORDER BY program, row_no;


-- BQ-12 | Advanced | Score trend per student: average score % in the first half vs the second half of their graded attempts (NTILE)
-- Students need at least 4 graded attempts. Change of +5 points or more = Improving, -5 or less = Declining, otherwise Stable.
WITH ordered AS (
    SELECT a.student_id, a.score_pct,
           COUNT(*)  OVER (PARTITION BY a.student_id)                                      AS n_graded,
           NTILE(2)  OVER (PARTITION BY a.student_id ORDER BY a.due_datetime, a.attempt_id) AS half
    FROM assessment_attempts a
    WHERE a.status = 'Graded'
), halves AS (
    SELECT student_id,
           MAX(n_graded)                                         AS graded_attempts,
           ROUND(AVG(CASE WHEN half = 1 THEN score_pct END), 2)  AS first_half_avg,
           ROUND(AVG(CASE WHEN half = 2 THEN score_pct END), 2)  AS second_half_avg
    FROM ordered
    WHERE n_graded >= 4
    GROUP BY student_id
)
SELECT h.student_id, s.program, h.graded_attempts, h.first_half_avg, h.second_half_avg,
       ROUND(h.second_half_avg - h.first_half_avg, 2) AS change_pp,
       CASE WHEN h.second_half_avg - h.first_half_avg >=  5 THEN 'Improving'
            WHEN h.second_half_avg - h.first_half_avg <= -5 THEN 'Declining'
            ELSE 'Stable' END AS trend
FROM halves h
JOIN students s ON s.student_id = h.student_id
ORDER BY change_pp;


-- BQ-13 | Advanced | Monthly average score % per programme with a 3-month moving average (month of the due date)
WITH monthly AS (
    SELECT c.program,
           a.due_year * 100 + a.due_month AS ym,
           printf('%04d-%02d', a.due_year, a.due_month) AS year_month,
           COUNT(*)                   AS graded_attempts,
           ROUND(AVG(a.score_pct), 2) AS avg_score_pct
    FROM assessment_attempts a
    JOIN courses c ON c.course_id = a.course_id
    WHERE a.status = 'Graded'
    GROUP BY c.program, a.due_year, a.due_month
)
SELECT program, year_month, graded_attempts, avg_score_pct,
       ROUND(AVG(avg_score_pct) OVER w, 2)                                         AS moving_avg_3m,
       COUNT(*) OVER w                                                             AS months_in_window,
       ROUND(avg_score_pct - LAG(avg_score_pct) OVER (PARTITION BY program ORDER BY ym), 2) AS change_vs_prev_month
FROM monthly
WINDOW w AS (PARTITION BY program ORDER BY ym ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
ORDER BY program, ym;


-- BQ-14 | Advanced | At-risk students: average score % < 50  OR  3+ missing assessments  OR  40%+ late submissions - with reasons
WITH per_student AS (
    SELECT s.student_id, s.full_name, s.program, s.governorate, s.study_mode, s.scholarship,
           COUNT(*)                                                           AS attempts,
           ROUND(AVG(CASE WHEN a.status = 'Graded' THEN a.score_pct END), 2)  AS avg_score_pct,
           SUM(a.status = 'Missing')                                          AS missing_count,
           COUNT(a.is_late)                                                   AS submissions,
           ROUND(100.0 * SUM(a.is_late) / NULLIF(COUNT(a.is_late), 0), 2)     AS late_pct
    FROM assessment_attempts a
    JOIN students s ON s.student_id = a.student_id
    GROUP BY s.student_id, s.full_name, s.program, s.governorate, s.study_mode, s.scholarship
), flagged AS (
    SELECT *,
           COALESCE(avg_score_pct < 50, 0) AS r_low_score,
           (missing_count >= 3)            AS r_missing,
           COALESCE(late_pct >= 40, 0)     AS r_late
    FROM per_student
)
SELECT student_id, full_name, program, governorate, attempts, avg_score_pct, missing_count, late_pct,
       (r_low_score + r_missing + r_late) AS reasons_count,
       TRIM(CASE WHEN r_low_score = 1 THEN 'Average score below 50%; ' ELSE '' END ||
            CASE WHEN r_missing   = 1 THEN '3+ missing assessments; '   ELSE '' END ||
            CASE WHEN r_late      = 1 THEN '40%+ late submissions; '    ELSE '' END, '; ') AS risk_reasons
FROM flagged
WHERE r_low_score = 1 OR r_missing = 1 OR r_late = 1
ORDER BY reasons_count DESC, avg_score_pct ASC, student_id;


-- BQ-15 | Advanced | View vw_student_summary: student, programme, attempts, avg score %, pass rate, late %, missing count, risk flag
DROP VIEW IF EXISTS vw_student_summary;
CREATE VIEW vw_student_summary AS
WITH per_student AS (
    SELECT s.student_id, s.full_name, s.program, s.governorate, s.study_mode, s.scholarship,
           COUNT(*)                                                           AS attempts,
           SUM(a.status = 'Graded')                                           AS graded_attempts,
           ROUND(AVG(CASE WHEN a.status = 'Graded' THEN a.score_pct END), 2)  AS avg_score_pct,
           ROUND(100.0 * SUM(a.is_passed) / NULLIF(SUM(a.status = 'Graded'), 0), 2) AS pass_rate_pct,
           COUNT(a.is_late)                                                   AS submissions,
           ROUND(100.0 * SUM(a.is_late) / NULLIF(COUNT(a.is_late), 0), 2)     AS late_pct,
           SUM(a.status = 'Missing')                                          AS missing_count
    FROM students s
    JOIN assessment_attempts a ON a.student_id = s.student_id
    GROUP BY s.student_id, s.full_name, s.program, s.governorate, s.study_mode, s.scholarship
)
SELECT student_id, full_name, program, governorate, study_mode, scholarship,
       attempts, graded_attempts, avg_score_pct, pass_rate_pct, late_pct, missing_count,
       CASE WHEN COALESCE(avg_score_pct < 50, 0) OR missing_count >= 3 OR COALESCE(late_pct >= 40, 0) THEN 'At risk' ELSE 'OK' END AS risk_flag,
       TRIM(CASE WHEN COALESCE(avg_score_pct < 50, 0) THEN 'Average score below 50%; ' ELSE '' END ||
            CASE WHEN missing_count >= 3 THEN '3+ missing assessments; ' ELSE '' END ||
            CASE WHEN COALESCE(late_pct >= 40, 0) THEN '40%+ late submissions; ' ELSE '' END, '; ') AS risk_reasons
FROM per_student;

-- BQ-15 usage example: the view at work (first rows of the highest-risk students)
SELECT * FROM vw_student_summary WHERE risk_flag = 'At risk' ORDER BY avg_score_pct ASC, missing_count DESC LIMIT 20;


-- KPI-01 | KPI | All six KPIs, overall (exact BRD definitions)
SELECT ROUND(AVG(CASE WHEN a.status = 'Graded' THEN a.score_pct END), 2)                              AS avg_score_pct,
       ROUND(100.0 * SUM(a.is_passed) / SUM(a.status = 'Graded'), 2)                                    AS pass_rate_pct,
       ROUND(100.0 * SUM(a.is_late) / COUNT(a.is_late), 2)                                              AS late_submission_rate_pct,
       ROUND(100.0 * SUM(a.status = 'Missing') / COUNT(*), 2)                                           AS missing_rate_pct,
       ROUND((SELECT 100.0 * SUM(risk_flag = 'At risk') / COUNT(*) FROM vw_student_summary), 2)         AS at_risk_rate_pct,
       ROUND(AVG(a.lead_time_hours), 2)                                                                 AS avg_lead_time_hours
FROM assessment_attempts a;


-- KPI-02 | KPI | KPIs by programme
WITH r AS (SELECT program, COUNT(*) AS active_students, SUM(risk_flag = 'At risk') AS at_risk FROM vw_student_summary GROUP BY program)
SELECT c.program,
       ROUND(AVG(CASE WHEN a.status = 'Graded' THEN a.score_pct END), 2)   AS avg_score_pct,
       ROUND(100.0 * SUM(a.is_passed) / SUM(a.status = 'Graded'), 2)       AS pass_rate_pct,
       ROUND(100.0 * SUM(a.is_late) / COUNT(a.is_late), 2)                 AS late_submission_rate_pct,
       ROUND(100.0 * SUM(a.status = 'Missing') / COUNT(*), 2)              AS missing_rate_pct,
       ROUND(100.0 * r.at_risk / r.active_students, 2)                     AS at_risk_rate_pct,
       ROUND(AVG(a.lead_time_hours), 2)                                    AS avg_lead_time_hours
FROM assessment_attempts a
JOIN courses c ON c.course_id = a.course_id
JOIN r ON r.program = c.program
GROUP BY c.program, r.at_risk, r.active_students
ORDER BY avg_score_pct DESC;


-- KPI-03 | KPI | KPIs by course level
SELECT c.level,
       ROUND(AVG(CASE WHEN a.status = 'Graded' THEN a.score_pct END), 2)   AS avg_score_pct,
       ROUND(100.0 * SUM(a.is_passed) / SUM(a.status = 'Graded'), 2)       AS pass_rate_pct,
       ROUND(100.0 * SUM(a.is_late) / COUNT(a.is_late), 2)                 AS late_submission_rate_pct,
       ROUND(100.0 * SUM(a.status = 'Missing') / COUNT(*), 2)              AS missing_rate_pct,
       ROUND(AVG(a.lead_time_hours), 2)                                    AS avg_lead_time_hours
FROM assessment_attempts a
JOIN courses c ON c.course_id = a.course_id
GROUP BY c.level
ORDER BY CASE c.level WHEN 'Beginner' THEN 1 WHEN 'Intermediate' THEN 2 ELSE 3 END;


-- KPI-04 | KPI | KPIs by study mode
WITH r AS (SELECT study_mode, COUNT(*) AS active_students, SUM(risk_flag = 'At risk') AS at_risk FROM vw_student_summary GROUP BY study_mode)
SELECT s.study_mode,
       ROUND(AVG(CASE WHEN a.status = 'Graded' THEN a.score_pct END), 2)   AS avg_score_pct,
       ROUND(100.0 * SUM(a.is_passed) / SUM(a.status = 'Graded'), 2)       AS pass_rate_pct,
       ROUND(100.0 * SUM(a.is_late) / COUNT(a.is_late), 2)                 AS late_submission_rate_pct,
       ROUND(100.0 * SUM(a.status = 'Missing') / COUNT(*), 2)              AS missing_rate_pct,
       ROUND(100.0 * r.at_risk / r.active_students, 2)                     AS at_risk_rate_pct
FROM assessment_attempts a
JOIN students s ON s.student_id = a.student_id
JOIN r ON r.study_mode = s.study_mode
GROUP BY s.study_mode, r.at_risk, r.active_students
ORDER BY avg_score_pct DESC;
