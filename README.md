# P05 - EduNile Online Academy: Student Learning & Assessment Analytics

Group assessment project (BRD v1.0, 17 Nov 2026). Python (pandas, numpy, matplotlib/seaborn) + SQL (SQLite; DDL portable to PostgreSQL / SQL Server / MySQL).

**Team members and roles** (fill in): Project Lead / Business Analyst - ... | Data Engineer - ... | Database Developer - ... | Data Analyst (SQL) - ... | Data Analyst (Python) - ...

## Folder structure (BRD Section 13)

```
P05_TeamName/
  data/raw/            the 3 raw CSV files exactly as provided (never edited)
  data/clean/          clean tables + rejected_*.csv (with reject_reason) + dim_date.csv        (D3)
  data/edunile.db      SQLite star-schema database built from data/clean                         (generated)
  notebooks/           01_profiling_cleaning.ipynb (D1) | 02_eda_visualisation.ipynb (D7)  - executed, outputs included
  sql/                 01_schema.sql + erd.png (D4) | 02_load_validate.sql + load_db.py (D5) | 03_analysis.sql + run_analysis.py (D6)
  reports/             data_quality_report.xlsx / .md (D2) | presentation.pptx / .pdf (D8) | insights_recommendations.md
                       figures/ (8 charts) | sql_results/ (one CSV per business question and KPI) | statistical_checks.csv
  src/                 source of the notebooks (percent format) + build/runner scripts
  README.md
```

## How to run

Requirements: Python 3.10+, pandas, numpy, matplotlib, seaborn, scipy, openpyxl (Node + pptxgenjs only to rebuild the slides).

```
python src/run_pipeline.py        # raw -> clean -> database -> SQL answers -> charts -> insights (about 1 minute)
python src/build_notebooks.py     # (optional) rebuilds the two executed .ipynb files
node src/build_deck.js            # (optional) rebuilds reports/presentation.pptx after: python src/make_deck_data.py
```

Or open the notebooks in Jupyter and _Run All_ (01 first, then `python sql/load_db.py` and `python sql/run_analysis.py`, then 02).
Database loading uses sqlite3 + `DataFrame.to_sql`; for another database use SQLAlchemy as described in `sql/load_db.py`.

## Results at a glance

| Item                              | Result                                                                                                  |
| --------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Fact rows raw -> clean / rejected | 100,000 -> 97,104 / 2,896 (duplicates 1,500; impossible or text scores 982; orphan courses 414)         |
| Students / courses                | 9,090 -> 9,000 (90 duplicates) / 60                                                                     |
| Validation                        | row counts match, 0 FK violations, 0 business-rule violations                                           |
| KPIs                              | avg score 68.2% - pass rate 83.5% - late 13.9% - missing 4.9% - at-risk 18.2% - lead time 19.8 h        |
| Main finding                      | late work scores 7.5 points lower (61.7% vs 69.2%); programmes/courses/instructors are almost identical |
| At-risk students (BQ-14)          | 1,635 (average < 50%, 3+ missing or 40%+ late)                                                          |

## Key cleaning decisions (full list: reports/data_quality_report.xlsx, sheet Assumptions)

- Slash dates are day-first, dash dates are month-first (proven by the data). 5 date formats, 3 time formats, 3 due-date formats parsed.
- Duplicates (BR-01): first occurrence kept; removed copies saved in `rejected_assessment_attempts.csv`.
- Text, negative or above-maximum scores and orphan courses are rejected (kept in the rejected file); missing max_score is recovered from the type rule.
- Missing / Submitted empties are by design and are **not imputed**; invalid time_spent is set to NULL; attempts with no submission date-time are kept but excluded from late/lead KPIs.

## SQL

`sql/03_analysis.sql` answers BQ-01 to BQ-15 (each block has a `-- BQ-xx` header) plus KPI-01 to KPI-04; BQ-15 creates the view `vw_student_summary`. Window functions: ROW_NUMBER, RANK, DENSE_RANK, NTILE, LAG and moving AVG.
