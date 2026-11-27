# Insights, Recommendations and Limitations - P05 EduNile

Every number is computed by `notebooks/02_eda_visualisation.ipynb` from the clean data and the SQL results.

## Business insights

1. Lateness is the only strong performance driver: late submissions average 61.7% vs 69.2% on time (7.5 points lower, p < 0.001) and pass 75% vs 85% of the time; submitting 0-24 h early (69.3%) or more than 24 h early (69.2%) makes no difference, so the penalty is about missing the deadline, not about starting early.
2. 13.9% of 91,624 submissions are late and 4.9% of attempts are missing, and these rates are flat across programmes (13.6-14.4% late), assessment types and devices - the problem sits with individual students, not with a programme, course type or device.
3. 1,635 students (18.2% of 9,000) meet the at-risk rule: 1,229 only by average score below 50%, 210 only by 40%+ late submissions, 129 only by 3+ missing assessments and just 67 by two or more reasons - the three reasons identify almost different students, so all three are needed.
4. Programmes and courses are nearly identical in outcomes: programme average score ranges only 67.8-68.6%, the 10 'hardest' courses still pass 81.6-82.4% of attempts, and instructor averages span 67.2-69.4% - there is no outlier course or instructor to fix.
5. Students work late in the evening: 48% of submissions happen between 18:00 and 23:59 (peak 22:00, 8,690 submissions), and the hourly pattern of students above and below the 50% average differs by at most 0.5 percentage points in any hour - submission hour does not separate strong from weak students.
6. Time on task does not predict results (Spearman rho = 0.004, p = 0.24) and study mode or scholarship change the average by less than one point (On-Campus 67.5% vs Online 68.4%, scholarship 67.7% vs no scholarship 68.3%) - statistically detectable with this many rows, but too small to justify different treatment.
7. 2,262 students (25%) dropped 5+ points between the first and second half of their attempts while 2,329 improved: a falling trend can warn about a student before the average goes below 50%.
8. Data quality was a real cost: 2,896 of 100,000 fact rows (2.9%) had to be rejected, 5,719 assessment names were mis-spelled, and 713 submitted attempts have no usable submission date-time.

## Recommendations (each addressed to a stakeholder from BRD Section 5)

1. **Student Success Office** - Start the weekly intervention list from `vw_student_summary`: contact first the 67 students flagged for two or more reasons, then the 339 students flagged only by lateness or missing work (a behaviour problem that tutoring can fix), then the 1,229 low-average students for academic support; add the 2,262 'Declining' students as a watch-list.
2. **Instructors and Programme Directors** - Send deadline reminders at 12:00 and 18:00 on the due day (before the 22:00 submission peak) and grant one 24-hour grace request per term, because late work costs 7.5 points and pass chances drop from 85% to 75%; halving the 13.9% late rate is the largest single lever visible in the data.
3. **LMS Administration (data owner)** - Enforce validation at the source: dropdown lists for assessment type, device, programme and governorate; a numeric-only score field with a separate 'absent' status; foreign-key checks on course and student; mandatory submission date-time when status is Submitted/Graded. This would have prevented 2,896 rejected rows and 5,719 corrections.
4. **Academic Dean** - Adopt the six KPIs (average score 68.2%, pass rate 83.5%, late rate 13.9%, missing rate 4.9%, at-risk rate 18.2%, lead time 19.8 h) as a monthly dashboard and set targets for the at-risk and late rates; focus resources on students, not on programmes, since programmes differ by under one point.

## Limitations of the data

- The data is synthetic and almost uniform across programmes, courses and instructors; real LMS data usually shows larger differences, so insights about 'no difference' should be re-tested on real data.
- All relationships are associations (for example late submission and low score); the data cannot prove that lateness causes lower scores.
- 2,896 fact rows were rejected; scores above the maximum, negative scores and text scores cannot be recovered, so the affected students' averages are based on their remaining attempts.
- 713 submitted attempts have no submission date-time, so the late rate and lead time exclude them; blank devices (1,472) and invalid time spent (81 + 252) were set to NULL, not imputed.
- The at-risk rule follows the BRD exactly; students with very few attempts (some have only 2-4) can be flagged by one bad score or one late submission, so a minimum-attempts condition would make the list more stable.
- There is no drop-out, attendance or final-outcome field, so the at-risk rule cannot be validated against real drop-out; the date formats DD/MM/YYYY (slash) and MM-DD-YYYY (dash) were inferred from the data, not documented by the source.

## What the data owner (LMS Administration) should fix at the source

- Standardise assessment_type, device, programme, governorate and scholarship with controlled lists (dropdowns).
- Store score as a numeric field only; record 'absent' or 'pending' in status, not in the score.
- Use one date/time format (ISO 8601) in all exports and store the submission date and time in one column.
- Enforce unique attempt_id and foreign keys to course and student; stop student keys with spaces/dashes.
- Validate time_spent_min (0 < value <= 2,880) and never use 9999 as a placeholder.
- Always record the submission date-time when an attempt is Submitted or Graded.