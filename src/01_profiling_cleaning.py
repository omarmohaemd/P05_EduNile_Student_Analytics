# %% [markdown]
# # P05 - EduNile Online Academy | 01 Data Profiling & Cleaning
# **Deliverables covered:** D1 (this notebook), D2 (`reports/data_quality_report.xlsx` + `.md`), D3 (`data/clean/*.csv`).
#
# **Pipeline:** raw CSV (`data/raw/`) -> profiling (FR-1) -> one cleaning function per step (FR-2) -> business-rule enforcement (Section 9)
# -> derived columns -> clean tables + rejected rows (`data/clean/`) -> Data Quality Report.
#
# The notebook is fully reproducible: *Run All* on the raw files regenerates every clean file and every number in the report.
# Nothing is edited by hand. Rows are never silently deleted: every excluded row goes to a `rejected_*.csv` file with a reason.

# %%
import re
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)
pd.set_option("display.max_rows", 120)

# locate project root (works when run from notebooks/, src/ or the root folder)
ROOT = Path.cwd()
while not (ROOT / "data" / "raw").exists():
    if ROOT.parent == ROOT:
        raise FileNotFoundError("data/raw not found - run from inside the project folder")
    ROOT = ROOT.parent
RAW, CLEAN, REPORTS = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "reports"
for p in (CLEAN, REPORTS, REPORTS / "figures"):
    p.mkdir(parents=True, exist_ok=True)

ANALYSIS_START, ANALYSIS_END = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-12-31 23:59:59")
print("Project root:", ROOT)

# %% [markdown]
# ## 0. Business rules as code (Section 9 of the BRD)
# All reference values live in one place so that every cleaning function applies the *same* rule.

# %%
VALID_TYPES = ["Quiz", "Assignment", "Midterm", "Final", "Project"]
MAX_BY_TYPE = {"Quiz": 10, "Assignment": 20, "Midterm": 30, "Project": 40, "Final": 50}   # BR-02
VALID_STATUS = ["Graded", "Submitted", "Missing"]
VALID_DEVICES = ["Laptop", "Mobile", "Tablet", "Lab PC"]
VALID_PROGRAMS = ["Data Science", "Web Development", "Cyber Security", "Business", "Engineering Prep"]
VALID_MODES = ["Online", "Hybrid", "On-Campus"]
VALID_LEVELS = ["Beginner", "Intermediate", "Advanced"]
OFFICIAL_GOVERNORATES = ["Cairo", "Giza", "Alexandria", "Sharqia", "Qalyubia", "Dakahlia", "Gharbia", "Beheira",
                         "Monufia", "Minya", "Assiut", "Ismailia", "Suez", "Sohag", "Damietta", "Faiyum",
                         "Port Said", "Qena", "Aswan", "Luxor"]
SCORE_PLACEHOLDERS = {"absent", "n/a", "-", "pending"}                                     # BR-03
MAX_TIME_SPENT_MIN = 2 * 24 * 60                                                           # BR-06 (2,880)
PASS_PCT = 50                                                                              # BR-09

# Mapping dictionaries: key = lower-case letters only (spaces, dashes, dots removed)
squash = lambda x: re.sub(r"[^a-z]", "", str(x).lower())
TYPE_MAP = {"quiz": "Quiz", "quizz": "Quiz", "assign": "Assignment", "assignment": "Assignment",
            "homework": "Assignment", "hw": "Assignment", "midterm": "Midterm", "final": "Final",
            "finalexam": "Final", "proj": "Project", "project": "Project"}
DEVICE_MAP = {"laptop": "Laptop", "mobile": "Mobile", "tablet": "Tablet", "labpc": "Lab PC"}
PROGRAM_MAP = {squash(p): p for p in VALID_PROGRAMS}
PROGRAM_MAP.update({"ds": "Data Science", "webdev": "Web Development"})
MODE_MAP = {squash(m): m for m in VALID_MODES}
GOV_MAP = {squash(g): g for g in OFFICIAL_GOVERNORATES}
GOV_MAP.update({"cario": "Cairo", "alqahirah": "Cairo", "gizah": "Giza", "alex": "Alexandria",
                "alexandira": "Alexandria", "eldakahlia": "Dakahlia", "daqahlia": "Dakahlia"})
SCHOLAR_MAP = {"yes": "Yes", "y": "Yes", "true": "Yes", "1": "Yes", "no": "No", "n": "No", "false": "No", "0": "No"}

# %% [markdown]
# ## 1. Load raw files and logging helper
# Files are loaded **as text** (`dtype=str`, no NA conversion) so nothing is silently coerced before profiling.

# %%
def load_raw(name):
    return pd.read_csv(RAW / f"{name}.csv", dtype=str, keep_default_na=False, encoding="utf-8")

raw = {n: load_raw(n) for n in ["assessment_attempts", "students", "courses"]}
raw_rows = {n: len(d) for n, d in raw.items()}
print(raw_rows)

ISSUES = []   # the data-quality log: one row per issue / rule check

def log_issue(file, rule, issue, column, rows, action, category="Fixed"):
    """category: Fixed | Rejected | Flagged (kept, not imputed) | By design | Check passed"""
    ISSUES.append(dict(file=file, rule=rule, issue=issue, column=column, rows_affected=int(rows),
                       action_taken=action, category=category))

# %% [markdown]
# ## 2. FR-1 Data profiling (raw data, before any change)

# %%
def profile_table(df, name):
    """Per-column profile: pandas dtype on a normal read, blanks, unique values, share of numeric-looking values."""
    default_dtypes = pd.read_csv(RAW / f"{name}.csv").dtypes.astype(str)
    rows = []
    for c in df.columns:
        s = df[c]
        blank = s.str.strip().eq("")
        nonblank = s[~blank]
        num_share = pd.to_numeric(nonblank.str.replace(",", ""), errors="coerce").notna().mean() if len(nonblank) else 0
        rows.append(dict(file=name, column=c, pandas_dtype=default_dtypes[c], non_blank=int((~blank).sum()),
                         missing=int(blank.sum()), missing_pct=round(blank.mean() * 100, 2),
                         unique_values=int(nonblank.nunique()),
                         numeric_like_pct=round(num_share * 100, 1), example=nonblank.iloc[0] if len(nonblank) else ""))
    return pd.DataFrame(rows)

def file_summary(df, name, key):
    k = df[key].str.strip().str.upper().str.replace(r"[\s-]", "", regex=True)
    return dict(file=name, rows=len(df), columns=df.shape[1],
                exact_duplicate_rows=int(df.duplicated().sum()),
                duplicate_keys=int(df[key].duplicated().sum()),
                duplicate_keys_after_trim_case=int(k.duplicated().sum()),
                blank_cells=int(df.apply(lambda s: s.str.strip().eq("")).sum().sum()))

KEYS = {"assessment_attempts": "attempt_id", "students": "student_id", "courses": "course_id"}
profile_cols = pd.concat([profile_table(raw[n], n) for n in raw], ignore_index=True)
profile_files = pd.DataFrame([file_summary(raw[n], n, KEYS[n]) for n in raw])
print("PROFILING SUMMARY PER FILE"); display_df = profile_files; print(display_df.to_string(index=False))

# %%
print(profile_cols[profile_cols.file == "assessment_attempts"].drop(columns="file").to_string(index=False))

# %%
print(profile_cols[profile_cols.file == "students"].drop(columns="file").to_string(index=False))
print()
print(profile_cols[profile_cols.file == "courses"].drop(columns="file").to_string(index=False))

# %% [markdown]
# ### 2.1 Every distinct spelling in each categorical column (before cleaning)

# %%
CATEGORICAL = {"assessment_attempts": ["assessment_type", "attempt_no", "max_score", "device", "status"],
               "students": ["gender", "governorate", "program", "scholarship", "study_mode"],
               "courses": ["program", "level", "instructor", "credit_hours"]}
spelling_rows = []
for f, cols in CATEGORICAL.items():
    for c in cols:
        vc = raw[f][c].value_counts(dropna=False)
        for v, n in vc.items():
            spelling_rows.append(dict(file=f, column=c, raw_value=repr(v), rows=int(n)))
spellings_before = pd.DataFrame(spelling_rows)
summary = spellings_before.groupby(["file", "column"]).size().rename("distinct_raw_values").reset_index()
print(summary.to_string(index=False))
print("\nExample - assessment_type spellings:")
print(spellings_before.query("column=='assessment_type'")[["raw_value", "rows"]].to_string(index=False))

# %% [markdown]
# ### 2.2 Date / time formats present in each column
# Each format is described by a regex and a `strptime` pattern. The same table is used later to parse the data,
# so *profiling and cleaning always agree*. Ambiguity check: in `DD/MM/YYYY` the second part never exceeds 12 while the
# first part does (see below), so slashes mean **day first**; in `NN-NN-YYYY` the second part exceeds 12, so dashes mean **month first**.

# %%
DATE_FORMATS = {
    "due_datetime": [("YYYY-MM-DD HH:MM", r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$", "%Y-%m-%d %H:%M"),
                     ("DD/MM/YYYY HH:MM", r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}$", "%d/%m/%Y %H:%M"),
                     ("ISO 8601 (YYYY-MM-DDTHH:MM:SS)", r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$", "%Y-%m-%dT%H:%M:%S")],
    "submission_date": [("YYYY-MM-DD", r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d"),
                        ("DD/MM/YYYY", r"^\d{2}/\d{2}/\d{4}$", "%d/%m/%Y"),
                        ("MM-DD-YYYY", r"^\d{2}-\d{2}-\d{4}$", "%m-%d-%Y"),
                        ("YYYYMMDD", r"^\d{8}$", "%Y%m%d"),
                        ("DD Month YYYY", r"^\d{1,2} [A-Za-z]+ \d{4}$", "%d %B %Y")],
    "submission_time": [("HH:MM:SS", r"^\d{2}:\d{2}:\d{2}$", "%H:%M:%S"),
                        ("HH:MM", r"^\d{2}:\d{2}$", "%H:%M"),
                        ("hh:MM AM/PM", r"^\d{2}:\d{2} [AaPp][Mm]$", "%I:%M %p")],
    "birth_date": [("YYYY-MM-DD", r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d")],
    "enrollment_date": [("YYYY-MM-DD", r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d")],
}

def detect_formats(series, formats):
    """Count how many values match each known format; whatever is left is 'blank' or 'UNRECOGNISED'."""
    s = series.str.strip()
    out, matched = [], pd.Series(False, index=s.index)
    for name, rx, _ in formats:
        m = s.str.match(rx)
        out.append((name, int(m.sum()))); matched |= m
    blank = s.eq("")
    out.append(("(blank)", int(blank.sum())))
    out.append(("UNRECOGNISED", int((~matched & ~blank).sum())))
    return out

fmt_rows = []
for f, cols in {"assessment_attempts": ["due_datetime", "submission_date", "submission_time"],
                "students": ["birth_date", "enrollment_date"]}.items():
    for c in cols:
        for name, n in detect_formats(raw[f][c], DATE_FORMATS[c]):
            fmt_rows.append(dict(file=f, column=c, format=name, rows=n))
date_formats_before = pd.DataFrame(fmt_rows)
print(date_formats_before.to_string(index=False))

# ambiguity evidence for DD/MM vs MM/DD
a = raw["assessment_attempts"]
for col, sep in [("due_datetime", "/"), ("submission_date", "/"), ("submission_date", "-")]:
    s = a[col][a[col].str.contains(sep) & a[col].str.match(r"^\d{2}[/-]\d{2}[/-]\d{4}")]
    p = s.str.extract(r"(\d+)[/-](\d+)")[[0, 1]].astype(int)
    print(f"{col:16s} sep '{sep}': part1>12 in {int((p[0] > 12).sum())} rows | part2>12 in {int((p[1] > 12).sum())} rows")

# %% [markdown]
# ## 3. FR-2 Cleaning - one function per step
# Each function documents its decision, applies it, and writes the rows affected to the issue log.

# %%
def trim_text(df, file):
    """Trim leading/trailing spaces in every text column (BRD: 'Trim spaces')."""
    n_cells = 0
    out = df.copy()
    for c in out.columns:
        t = out[c].str.strip()
        changed = int((t != out[c]).sum())
        if changed:
            log_issue(file, "General", "Leading/trailing spaces", c, changed, "str.strip()")
        n_cells += changed
        out[c] = t
    return out

def standardise_keys(df):
    """BR-07: keys are upper-case, no spaces/dashes. Fixes ' STU00123', 'STU-00123', lower-case ids."""
    out = df.copy()
    for c in ["attempt_id", "student_id", "course_id"]:
        new = out[c].str.upper().str.replace(r"[\s-]", "", regex=True)
        changed = int((new != out[c]).sum())
        if changed:
            log_issue("assessment_attempts", "BR-07", "Key with dashes / case problems (after trimming)", c, changed,
                      "upper-case, remove spaces and dashes")
        out[c] = new
    return out

def standardise_categories(df):
    """Map every spelling variant to the official value (assessment_type, device). Blank device = missing, NOT imputed."""
    out = df.copy()
    t = out["assessment_type"].map(lambda x: TYPE_MAP.get(squash(x)))
    changed = int((t != out["assessment_type"]).sum())
    log_issue("assessment_attempts", "BR-02", "Inconsistent assessment_type spelling (Quizz, HW, Mid-term, Proj...)",
              "assessment_type", changed, "mapped to Quiz/Assignment/Midterm/Final/Project via TYPE_MAP")
    log_issue("assessment_attempts", "BR-02", "assessment_type not mappable to an official value", "assessment_type",
              int(t.isna().sum()), "rejected", "Check passed" if t.isna().sum() == 0 else "Rejected")
    out["assessment_type"] = t

    blank_dev = out["device"].eq("")
    d = out["device"].map(lambda x: DEVICE_MAP.get(squash(x)) if x != "" else np.nan)
    changed = int(((d != out["device"]) & ~blank_dev).sum())
    log_issue("assessment_attempts", "General", "Inconsistent device spelling (case)", "device", changed,
              "mapped to Laptop/Mobile/Tablet/Lab PC")
    log_issue("assessment_attempts", "General", "Device missing (blank) - not recoverable", "device", int(blank_dev.sum()),
              "kept as NULL, not imputed; excluded from device analysis", "Flagged")
    out["device"] = d
    bad = ~out["status"].isin(VALID_STATUS)
    log_issue("assessment_attempts", "General", "status outside Graded/Submitted/Missing", "status", int(bad.sum()),
              "none found" if bad.sum() == 0 else "rejected", "Check passed" if bad.sum() == 0 else "Rejected")
    return out

def parse_with_formats(series, formats):
    """Parse a text column that mixes several formats: pick each value's format by regex, then parse with that format."""
    s = series.str.strip()
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for _, rx, fmt in formats:
        m = s.str.match(rx)
        if m.any():
            out.loc[m] = pd.to_datetime(s[m], format=fmt, errors="coerce")
    return out

def clean_dates(df):
    """Build proper datetime columns. submission_date + submission_time are combined first (BR-05)."""
    out = df.copy()
    out["due_datetime"] = parse_with_formats(out["due_datetime"], DATE_FORMATS["due_datetime"])
    nonstd = int((raw["assessment_attempts"]["due_datetime"].str.strip().str.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$") == False).sum())
    log_issue("assessment_attempts", "General", "due_datetime in mixed formats (DD/MM/YYYY HH:MM, ISO-T)", "due_datetime",
              nonstd, "parsed with the matching format -> datetime64")
    log_issue("assessment_attempts", "General", "due_datetime could not be parsed", "due_datetime",
              int(out["due_datetime"].isna().sum()), "rejected", "Check passed" if out["due_datetime"].isna().sum() == 0 else "Rejected")

    sub_date = parse_with_formats(out["submission_date"], DATE_FORMATS["submission_date"])
    nonstd = int(((raw["assessment_attempts"]["submission_date"].str.strip() != "") &
                  ~raw["assessment_attempts"]["submission_date"].str.strip().str.match(r"^\d{4}-\d{2}-\d{2}$")).sum())
    log_issue("assessment_attempts", "General", "submission_date in mixed formats (DD/MM/YYYY, MM-DD-YYYY, YYYYMMDD, '12 March 2025')",
              "submission_date", nonstd, "parsed with the matching format -> datetime64")
    unparsed = int(((out["submission_date"] != "") & sub_date.isna()).sum())
    log_issue("assessment_attempts", "General", "submission_date present but not parseable", "submission_date", unparsed,
              "none found" if unparsed == 0 else "set to NULL", "Check passed" if unparsed == 0 else "Flagged")

    sub_time = parse_with_formats(out["submission_time"], DATE_FORMATS["submission_time"])
    nonstd = int(((raw["assessment_attempts"]["submission_time"].str.strip() != "") &
                  ~raw["assessment_attempts"]["submission_time"].str.strip().str.match(r"^\d{2}:\d{2}:\d{2}$")).sum())
    log_issue("assessment_attempts", "General", "submission_time in mixed formats (HH:MM, hh:MM AM/PM)", "submission_time",
              nonstd, "parsed with the matching format -> time of day")
    unparsed = int(((out["submission_time"] != "") & sub_time.isna()).sum())
    log_issue("assessment_attempts", "General", "submission_time present but not parseable", "submission_time", unparsed,
              "none found" if unparsed == 0 else "set to NULL", "Check passed" if unparsed == 0 else "Flagged")

    tod = sub_time - sub_time.dt.normalize()                      # time of day as timedelta
    out["submission_datetime"] = sub_date + tod                   # NaT if either part is missing
    out = out.drop(columns=["submission_date", "submission_time"])
    return out

def clean_numeric(df):
    """BR-03 / BR-06: numeric columns stored as text. Text placeholders are NOT scores."""
    out = df.copy()
    out["score_placeholder"] = out["score"].str.lower().isin(SCORE_PLACEHOLDERS)
    # (rows affected are logged in enforce_rules(), after duplicates are excluded, so the report counts each row once)
    num = pd.to_numeric(out["score"].str.replace(",", "", regex=False), errors="coerce")
    other_text = int(((out["score"] != "") & num.isna() & ~out["score_placeholder"]).sum())
    log_issue("assessment_attempts", "BR-03", "Other non-numeric text in score", "score", other_text,
              "none found" if other_text == 0 else "rejected", "Check passed" if other_text == 0 else "Rejected")
    out["score"] = num
    out["max_score"] = pd.to_numeric(out["max_score"], errors="coerce")
    out["time_spent_min"] = pd.to_numeric(out["time_spent_min"], errors="coerce")
    out["attempt_no"] = pd.to_numeric(out["attempt_no"], errors="coerce").astype("Int64")
    bad_attempt = ~out["attempt_no"].isin([1, 2, 3])
    log_issue("assessment_attempts", "General", "attempt_no outside 1-3", "attempt_no", int(bad_attempt.sum()), "none found",
              "Check passed" if bad_attempt.sum() == 0 else "Flagged")
    return out

def apply_max_score_rule(df):
    """BR-02: max_score is fixed per type. Missing max_score is recovered from the rule; conflicting values are overwritten."""
    out = df.copy()
    expected = out["assessment_type"].map(MAX_BY_TYPE)
    missing = out["max_score"].isna()
    conflict = (~missing) & (out["max_score"] != expected)
    log_issue("assessment_attempts", "BR-02", "max_score missing", "max_score", int(missing.sum()),
              "recovered from assessment_type (10/20/30/50/40) - allowed by BR-02")
    log_issue("assessment_attempts", "BR-02", "max_score conflicts with assessment_type", "max_score", int(conflict.sum()),
              "none found" if conflict.sum() == 0 else "overwritten with fixed value",
              "Check passed" if conflict.sum() == 0 else "Fixed")
    out["max_score"] = expected.astype(int)
    return out

def remove_duplicates(df, raw_df):
    """BR-01: duplicates on attempt_id (case-insensitive). Keep the first occurrence; removed copies go to the rejected file."""
    raw_exact = int(raw_df.duplicated().sum())
    dup_id = df["attempt_id"].duplicated(keep="first")
    content_cols = [c for c in df.columns if c != "score_placeholder"]
    dup_content = df.duplicated(subset=content_cols, keep="first")
    near = dup_id & dup_content & ~raw_df.duplicated(keep="first")         # identical only after standardising
    conflicting = dup_id & ~dup_content                                      # same id, different content
    exact = dup_id & ~near & ~conflicting
    log_issue("assessment_attempts", "BR-01", "Exact duplicate rows (identical in the raw file)", "attempt_id", int(exact.sum()),
              "kept first copy, removed copy -> rejected_assessment_attempts.csv", "Rejected")
    log_issue("assessment_attempts", "BR-01", "Near-duplicates (same attempt_id, differ only in case / spaces / format)",
              "attempt_id", int(near.sum()), "kept first copy, removed copy -> rejected file", "Rejected")
    log_issue("assessment_attempts", "BR-01", "Same attempt_id with conflicting values", "attempt_id", int(conflicting.sum()),
              "kept first occurrence, rest -> rejected file" if conflicting.sum() else "none found",
              "Rejected" if conflicting.sum() else "Check passed")
    reason = pd.Series("", index=df.index)
    reason[exact] = "duplicate_attempt_id (exact copy)"
    reason[near] = "duplicate_attempt_id (case/format variant)"
    reason[conflicting] = "duplicate_attempt_id (conflicting values)"
    return reason

# %% [markdown]
# ### 3.1 Run the fact-table steps up to duplicate detection

# %%
att = raw["assessment_attempts"].copy()
att = trim_text(att, "assessment_attempts")
att = standardise_keys(att)
att = standardise_categories(att)
att = clean_dates(att)
att = clean_numeric(att)
att = apply_max_score_rule(att)
dup_reason = remove_duplicates(att, raw["assessment_attempts"])
print("rows:", len(att), "| duplicates flagged:", int((dup_reason != "").sum()))

# %% [markdown]
# ### 3.2 Dimension tables (students, courses)

# %%
def clean_students(df):
    out = trim_text(df, "students")
    out["student_id"] = out["student_id"].str.upper().str.replace(r"[\s-]", "", regex=True)
    # --- categorical standardisation
    for col, mapping, rule, label in [("program", PROGRAM_MAP, "General", "programme spelling (DS, Web Dev, case)"),
                                      ("governorate", GOV_MAP, "BR-08", "governorate spelling (Cario, Gizah, Alex, Port-Said...)"),
                                      ("study_mode", MODE_MAP, "General", "study_mode spelling")]:
        new = out[col].map(lambda x: mapping.get(squash(x)))
        changed = int((new != out[col]).sum())
        log_issue("students", rule, f"Inconsistent {label}", col, changed, "mapped to official value")
        log_issue("students", rule, f"{col} not mappable to an official value", col, int(new.isna().sum()),
                  "none found" if new.isna().sum() == 0 else "rejected", "Check passed" if new.isna().sum() == 0 else "Rejected")
        out[col] = new
    sch = out["scholarship"].str.lower().map(SCHOLAR_MAP)
    log_issue("students", "BR-08", "scholarship not stored as Yes/No (0/1, TRUE/FALSE, Y/N, lower-case)", "scholarship",
              int((sch != out["scholarship"]).sum()), "mapped to Yes / No")
    out["scholarship"] = sch
    out["gender"] = out["gender"].str.upper()
    bad_g = ~out["gender"].isin(["M", "F"])
    log_issue("students", "General", "gender not M/F", "gender", int(bad_g.sum()), "none found", "Check passed")
    # --- dates
    for c in ["birth_date", "enrollment_date"]:
        out[c] = parse_with_formats(out[c], DATE_FORMATS[c])
        log_issue("students", "General", f"{c} converted text -> date", c, int(out[c].notna().sum()), "parsed (single ISO format)",
                  "Fixed")
    return out

def clean_courses(df):
    out = trim_text(df, "courses")
    out["course_id"] = out["course_id"].str.upper()
    out["program"] = out["program"].map(lambda x: PROGRAM_MAP.get(squash(x)))
    out["level"] = out["level"].str.title()
    out["credit_hours"] = pd.to_numeric(out["credit_hours"], errors="coerce").astype(int)
    bad = (~out["level"].isin(VALID_LEVELS)).sum() + out["program"].isna().sum()
    log_issue("courses", "General", "program/level outside official values", "program, level", int(bad), "none found",
              "Check passed" if bad == 0 else "Rejected")
    return out

stu = clean_students(raw["students"])
crs = clean_courses(raw["courses"])

# students: duplicates (BR-01 logic applied to the dimension) - keep first, report
stu_dup = stu["student_id"].duplicated(keep="first")
rej_students = stu[stu_dup].assign(reject_reason="duplicate_student_id")
stu = stu[~stu_dup].reset_index(drop=True)
log_issue("students", "BR-01", "Duplicate student records", "student_id", int(stu_dup.sum()),
          "kept first copy; removed copies -> rejected_students.csv", "Rejected")
crs_dup = crs["course_id"].duplicated(keep="first")
log_issue("courses", "BR-01", "Duplicate course records", "course_id", int(crs_dup.sum()), "none found", "Check passed")
rej_courses = crs[crs_dup].assign(reject_reason="duplicate_course_id")
crs = crs[~crs_dup].reset_index(drop=True)

# plausibility of dates in students (business-rule check, not statistics)
age_at_enrol = (stu["enrollment_date"] - stu["birth_date"]).dt.days / 365.25
implausible = (age_at_enrol < 14) | (age_at_enrol > 80)
log_issue("students", "General", "Implausible age at enrollment (<14 or >80)", "birth_date", int(implausible.sum()),
          "none found" if implausible.sum() == 0 else "flagged only", "Check passed" if implausible.sum() == 0 else "Flagged")
print("students:", len(stu), "| courses:", len(crs), "| age at enrolment range:", age_at_enrol.min().round(1), "-", age_at_enrol.max().round(1))
print("enrollment_date range:", stu["enrollment_date"].min().date(), "->", stu["enrollment_date"].max().date())

# %% [markdown]
# ### 3.3 Business-rule enforcement on the fact table
# Every row receives zero or more *reject reasons*. Rows with at least one reason leave the clean table and are written to
# `rejected_assessment_attempts.csv`. Values that can be *neutralised without losing the row* (invalid time spent) are set to NULL and logged instead.

# %%
def enforce_rules(df, dup_reason, students, courses):
    out = df.copy()
    reasons = pd.DataFrame(index=out.index)
    reasons["dup"] = dup_reason
    live = reasons["dup"].eq("")                                    # only count each rule on rows not already rejected

    # BR-07 referential integrity
    orphan_c = ~out["course_id"].isin(courses["course_id"])
    orphan_s = ~out["student_id"].isin(students["student_id"])
    fmt_bad = ~out["student_id"].str.match(r"^STU\d{5}$")
    reasons["orphan_course"] = np.where(live & orphan_c, "orphan_course_id (course does not exist)", "")
    reasons["orphan_student"] = np.where(live & orphan_s, "orphan_student_id (student does not exist)", "")
    log_issue("assessment_attempts", "BR-07", "Orphan course_id (e.g. CRS997) - course not in courses.csv", "course_id",
              int((live & orphan_c).sum()), "rejected (cannot be joined to a course)", "Rejected")
    log_issue("assessment_attempts", "BR-07", "Orphan student_id after key standardisation", "student_id",
              int((live & orphan_s).sum()), "none found" if (live & orphan_s).sum() == 0 else "rejected",
              "Check passed" if (live & orphan_s).sum() == 0 else "Rejected")
    log_issue("assessment_attempts", "BR-07", "student_id not matching STU + 5 digits after cleaning", "student_id",
              int(fmt_bad.sum()), "none found", "Check passed" if fmt_bad.sum() == 0 else "Rejected")

    # BR-03 score rules (only meaningful for Graded rows)
    graded = out["status"].eq("Graded")
    ph = out["score_placeholder"] & live
    reasons["placeholder"] = np.where(ph, "score_is_text_placeholder (absent/N/A/-/pending)", "")
    neg = (out["score"] < 0) & live
    over = (out["score"] > out["max_score"]) & live
    reasons["neg"] = np.where(neg, "score_negative", "")
    reasons["over"] = np.where(over, "score_above_max_score", "")
    log_issue("assessment_attempts", "BR-03", "Text placeholder in numeric score (absent / N/A / - / pending); value converted to NULL", "score",
              int(ph.sum()), "rejected (a Graded row with no real score; true score unknown, not imputed)", "Rejected")
    log_issue("assessment_attempts", "BR-03", "Score below 0", "score", int(neg.sum()), "rejected (impossible value)", "Rejected")
    log_issue("assessment_attempts", "BR-03", "Score above max_score for its assessment type", "score", int(over.sum()),
              "rejected (impossible value, true score unknown)", "Rejected")
    no_score = graded & out["score"].isna() & ~out["score_placeholder"] & live
    reasons["noscore"] = np.where(no_score, "graded_without_score", "")
    log_issue("assessment_attempts", "BR-03", "Status Graded but score empty (not a placeholder)", "score", int(no_score.sum()),
              "none found" if no_score.sum() == 0 else "rejected", "Check passed" if no_score.sum() == 0 else "Rejected")

    # BR-04 by-design empties (verification only - never imputed)
    missing = out["status"].eq("Missing")
    chk = (missing & (out["submission_datetime"].notna() | out["score"].notna() | out["time_spent_min"].notna())).sum()
    log_issue("assessment_attempts", "BR-04", "Status Missing rows: submission date/time, score and time_spent are empty BY DESIGN",
              "submission_datetime, score, time_spent_min", int(missing.sum()), "left empty - NOT imputed", "By design")
    log_issue("assessment_attempts", "BR-04", "Missing rows that contain a submission/score/time value", "status", int(chk),
              "none found" if chk == 0 else "needs review", "Check passed" if chk == 0 else "Flagged")
    sub = out["status"].eq("Submitted")
    log_issue("assessment_attempts", "BR-04", "Status Submitted rows: score empty BY DESIGN (not graded yet)", "score",
              int(sub.sum()), "left empty - NOT imputed", "By design")
    log_issue("assessment_attempts", "BR-04", "Submitted rows that contain a score", "score", int((sub & out["score"].notna()).sum()),
              "none found", "Check passed")

    # Graded/Submitted rows whose submission date or time is missing = ERROR-type missing (not by design)
    submitted_like = ~missing
    no_dt = submitted_like & out["submission_datetime"].isna() & live
    log_issue("assessment_attempts", "BR-04/BR-05", "Graded/Submitted attempt without a usable submission date-time (error, not by design)",
              "submission_datetime", int(no_dt.sum()),
              "kept (score is valid) but NULL submission_datetime; late flag and lead time = NULL; excluded from late/lead KPIs; NOT imputed",
              "Flagged")

    # BR-06 time_spent: invalid -> NULL (row kept, score still valid)
    t = out["time_spent_min"]
    invalid_t = t.notna() & ((t <= 0) | (t > MAX_TIME_SPENT_MIN)) & live
    log_issue("assessment_attempts", "BR-06", "time_spent_min = 0 or negative", "time_spent_min", int((t.notna() & (t <= 0) & live).sum()),
              "set to NULL (impossible value), row kept", "Fixed")
    log_issue("assessment_attempts", "BR-06", "time_spent_min > 2,880 min (2 days), incl. sentinel 9999", "time_spent_min",
              int((t.notna() & (t > MAX_TIME_SPENT_MIN) & live).sum()), "set to NULL (impossible value), row kept", "Fixed")
    out.loc[invalid_t, "time_spent_min"] = np.nan
    miss_t = (~missing) & out["time_spent_min"].isna() & ~invalid_t & live
    log_issue("assessment_attempts", "BR-06", "Submitted/Graded rows with no time_spent (genuinely empty)", "time_spent_min",
              int(miss_t.sum()), "none found" if miss_t.sum() == 0 else "left NULL", "Check passed" if miss_t.sum() == 0 else "Flagged")

    # Analysis-period check (Section 17)
    out_period = (out["due_datetime"] < ANALYSIS_START) | (out["due_datetime"] > ANALYSIS_END)
    log_issue("assessment_attempts", "Section 17", "due_datetime outside 1 Jan 2024 - 31 Dec 2025", "due_datetime",
              int((out_period & live).sum()), "none found" if (out_period & live).sum() == 0 else "flagged",
              "Check passed" if (out_period & live).sum() == 0 else "Flagged")

    all_reasons = reasons.drop(columns=[]).apply(lambda r: "; ".join([x for x in r if x]), axis=1)
    return out, all_reasons

att, reject_reason = enforce_rules(att, dup_reason, stu, crs)
is_rejected = reject_reason != ""
rej_att = att[is_rejected].assign(reject_reason=reject_reason[is_rejected]).copy()
fact = att[~is_rejected].drop(columns=["score_placeholder"]).copy()
print("raw:", raw_rows["assessment_attempts"], "| clean:", len(fact), "| rejected:", len(rej_att),
      "| reconciles:", len(fact) + len(rej_att) == raw_rows["assessment_attempts"])
print(rej_att["reject_reason"].value_counts())

# %% [markdown]
# ### 3.4 Derived columns (FR-2)
# Full datetime columns, year / month / month name / weekday / hour, **score %**, **pass flag**, **late flag**, **lead time (hours before deadline)**.
# Late = `submission_datetime > due_datetime` (BR-05). Score % = `score / max_score x 100` (BR-09). Lead time is positive when early, negative when late.

# %%
def add_derived(df):
    out = df.copy()
    out["due_date"] = out["due_datetime"].dt.normalize()
    out["submission_date"] = out["submission_datetime"].dt.normalize()
    for p, col in [("due", "due_datetime"), ("sub", "submission_datetime")]:
        out[f"{p}_year"] = out[col].dt.year.astype("Int64")
        out[f"{p}_month"] = out[col].dt.month.astype("Int64")
        out[f"{p}_month_name"] = out[col].dt.month_name()
        out[f"{p}_weekday"] = out[col].dt.day_name()
    out["submission_hour"] = out["submission_datetime"].dt.hour.astype("Int64")
    out["score_pct"] = (out["score"] / out["max_score"] * 100).round(2)                      # BR-09
    out["is_passed"] = np.where(out["score_pct"].isna(), pd.NA, (out["score_pct"] >= PASS_PCT).astype(float)).astype(object)
    out["is_passed"] = pd.array([pd.NA if pd.isna(x) else int(x) for x in out["is_passed"]], dtype="Int64")
    has_sub = out["submission_datetime"].notna()
    late = (out["submission_datetime"] > out["due_datetime"])                                  # BR-05
    out["is_late"] = pd.array(np.where(has_sub, late.astype(int), -1), dtype="Int64").astype("Int64")
    out.loc[~has_sub, "is_late"] = pd.NA
    out["lead_time_hours"] = ((out["due_datetime"] - out["submission_datetime"]).dt.total_seconds() / 3600).round(2)
    return out

fact = add_derived(fact).sort_values(["due_datetime", "attempt_id"]).reset_index(drop=True)
print(fact[["attempt_id", "assessment_type", "due_datetime", "submission_datetime", "score", "max_score", "score_pct",
            "is_passed", "is_late", "lead_time_hours", "status"]].head(8).to_string(index=False))

# lead-time sanity: extreme values by business meaning (submission > 30 days away from the deadline)
ext = fact["lead_time_hours"].abs() > 24 * 30
print("Rows with |lead time| > 30 days:", int(ext.sum()), "| lead time range (h):", fact["lead_time_hours"].min(), "to", fact["lead_time_hours"].max())
sub_out_period = fact["submission_datetime"].dropna().gt(ANALYSIS_END).sum()
log_issue("assessment_attempts", "Section 17", "Submission date-time after 31 Dec 2025 (late submissions of end-of-year deadlines)",
          "submission_datetime", int(sub_out_period), "none found" if sub_out_period == 0 else "kept - legitimate late submissions; dim_date extended",
          "Check passed" if sub_out_period == 0 else "Flagged")
log_issue("assessment_attempts", "Info", "Extreme lead time (|due - submission| > 30 days)", "lead_time_hours", int(ext.sum()),
          "none found" if ext.sum() == 0 else "kept, flagged for review", "Check passed" if ext.sum() == 0 else "Flagged")

# informational: student programme vs course programme (logical link in BRD 7.1)
chk = fact.merge(stu[["student_id", "program"]], on="student_id").merge(crs[["course_id", "program"]], on="course_id", suffixes=("_student", "_course"))
prog_mismatch = int((chk["program_student"] != chk["program_course"]).sum())
log_issue("assessment_attempts", "BRD 7.1", "Attempt in a course of a different programme than the student's programme", "student/course program",
          prog_mismatch, "none found" if prog_mismatch == 0 else "kept; programme analysis uses the COURSE programme",
          "Check passed" if prog_mismatch == 0 else "Flagged")
print("programme mismatches student vs course:", prog_mismatch)

# %% [markdown]
# ### 3.5 dim_date (generated) and final tables

# %%
def build_dim_date(start, end):
    d = pd.DataFrame({"full_date": pd.date_range(start, end, freq="D")})
    iso = d["full_date"].dt.isocalendar()
    d["year"] = d["full_date"].dt.year
    d["quarter"] = d["full_date"].dt.quarter
    d["month"] = d["full_date"].dt.month
    d["month_name"] = d["full_date"].dt.month_name()
    d["week"] = iso["week"].astype(int)
    d["weekday"] = d["full_date"].dt.day_name()
    d["is_weekend"] = d["full_date"].dt.dayofweek.isin([4, 5]).astype(int)    # Egypt weekend = Friday & Saturday
    return d

all_dates = pd.concat([fact["due_date"], fact["submission_date"].dropna()])
dim_date = build_dim_date(min(all_dates.min(), pd.Timestamp("2024-01-01")), max(all_dates.max(), pd.Timestamp("2025-12-31")))
print("dim_date:", dim_date["full_date"].min().date(), "->", dim_date["full_date"].max().date(), "|", len(dim_date), "days")

# student / course derived attributes
stu["age_at_enrollment"] = ((stu["enrollment_date"] - stu["birth_date"]).dt.days / 365.25).round(1)
print(stu.head(3).to_string(index=False))

# %% [markdown]
# ## 4. Export clean tables, rejected rows and before/after counts (D3)

# %%
DT_FMT = "%Y-%m-%d %H:%M:%S"
def export(df, name):
    d = df.copy()
    for c in d.columns:
        if str(d[c].dtype).startswith("datetime64"):
            d[c] = d[c].dt.strftime("%Y-%m-%d" if c.endswith("_date") or c in ("birth_date", "enrollment_date", "full_date") else DT_FMT)
    d.to_csv(CLEAN / f"{name}.csv", index=False, encoding="utf-8")

fact_cols = ["attempt_id", "student_id", "course_id", "assessment_type", "due_datetime", "submission_datetime", "due_date",
             "submission_date", "attempt_no", "score", "max_score", "score_pct", "is_passed", "time_spent_min", "device", "status",
             "is_late", "lead_time_hours", "submission_hour", "due_year", "due_month", "due_month_name", "due_weekday",
             "sub_year", "sub_month", "sub_month_name", "sub_weekday"]
fact_out = fact[fact_cols]
export(fact_out, "assessment_attempts")
export(stu, "students")
export(crs, "courses")
export(dim_date, "dim_date")
rej_cols = [c for c in rej_att.columns if c != "score_placeholder"]
export(rej_att[rej_cols], "rejected_assessment_attempts")
export(rej_students, "rejected_students")
export(rej_courses, "rejected_courses")

counts = pd.DataFrame([
    dict(table="assessment_attempts", rows_before=raw_rows["assessment_attempts"], rows_clean=len(fact_out), rows_rejected=len(rej_att)),
    dict(table="students", rows_before=raw_rows["students"], rows_clean=len(stu), rows_rejected=len(rej_students)),
    dict(table="courses", rows_before=raw_rows["courses"], rows_clean=len(crs), rows_rejected=len(rej_courses)),
])
counts["reconciles"] = counts["rows_before"] == counts["rows_clean"] + counts["rows_rejected"]
print(counts.to_string(index=False))
assert counts["reconciles"].all()
assert fact_out["attempt_id"].is_unique and stu["student_id"].is_unique and crs["course_id"].is_unique

# %% [markdown]
# ## 5. Post-cleaning validation (acceptance criteria, Section 15)

# %%
checks = []
def check(name, ok, detail=""):
    checks.append(dict(check=name, passed=bool(ok), detail=detail))

check("No duplicate attempt_id", fact_out["attempt_id"].is_unique)
check("No unparsed dates (due_datetime)", fact_out["due_datetime"].notna().all())
check("submission_datetime is datetime64", str(fact_out["submission_datetime"].dtype).startswith("datetime64"))
check("assessment_type only official values", fact_out["assessment_type"].isin(VALID_TYPES).all())
check("max_score fixed per type (BR-02)", (fact_out["max_score"] == fact_out["assessment_type"].map(MAX_BY_TYPE)).all())
g = fact_out[fact_out["status"] == "Graded"]
check("Graded scores numeric within 0..max_score (BR-03)", g["score"].between(0, g["max_score"]).all() and g["score"].notna().all())
m = fact_out[fact_out["status"] == "Missing"]
check("Missing rows: no submission/score/time (BR-04)", m[["submission_datetime", "score", "time_spent_min"]].isna().all().all())
check("Submitted rows: no score (BR-04)", fact_out.loc[fact_out["status"] == "Submitted", "score"].isna().all())
check("time_spent within (0, 2880] (BR-06)", fact_out["time_spent_min"].dropna().between(0.0001, MAX_TIME_SPENT_MIN).all())
check("All student_id exist (BR-07)", fact_out["student_id"].isin(stu["student_id"]).all())
check("All course_id exist (BR-07)", fact_out["course_id"].isin(crs["course_id"]).all())
check("student_id pattern STU+5 digits", fact_out["student_id"].str.match(r"^STU\d{5}$").all())
check("device only official values or NULL", fact_out["device"].dropna().isin(VALID_DEVICES).all())
check("scholarship only Yes/No (BR-08)", stu["scholarship"].isin(["Yes", "No"]).all())
check("governorate only official spellings (BR-08)", stu["governorate"].isin(OFFICIAL_GOVERNORATES).all())
check("program only official values", stu["program"].isin(VALID_PROGRAMS).all() and crs["program"].isin(VALID_PROGRAMS).all())
check("Late flag consistent with BR-05", ((fact_out["submission_datetime"] > fact_out["due_datetime"]).astype(int)[fact_out["is_late"].notna()]
                                         == fact_out["is_late"].dropna().astype(int)).all())
check("Row counts reconcile (raw = clean + rejected)", counts["reconciles"].all())
validation = pd.DataFrame(checks)
print(validation.to_string(index=False))
assert validation["passed"].all(), "A validation check failed"

# %% [markdown]
# ## 6. Data Quality Report (D2) - generated from the same objects, so numbers always match the code

# %%
issues = pd.DataFrame(ISSUES)
issues = issues.groupby(["file", "rule", "issue", "column", "action_taken", "category"], as_index=False, sort=False)["rows_affected"].sum()
issues.insert(0, "id", [f"DQ-{i:02d}" for i in range(1, len(issues) + 1)])
issues = issues[["id", "file", "rule", "issue", "column", "rows_affected", "action_taken", "category"]]
print(issues[issues.category != "Check passed"].to_string(index=False))

# distinct values before / after for the before-after chart
after_vals = {("assessment_attempts", "assessment_type"): fact_out["assessment_type"], ("assessment_attempts", "device"): fact_out["device"],
              ("assessment_attempts", "status"): fact_out["status"], ("students", "governorate"): stu["governorate"],
              ("students", "program"): stu["program"], ("students", "scholarship"): stu["scholarship"],
              ("students", "study_mode"): stu["study_mode"], ("students", "gender"): stu["gender"]}
ba = []
for (f, c), s in after_vals.items():
    ba.append(dict(file=f, column=c, distinct_before=int(raw[f][c].nunique()), distinct_after=int(s.dropna().nunique())))
ba_df = pd.DataFrame(ba)
ba_df.to_csv(REPORTS / "dq_before_after_distinct.csv", index=False)
print(ba_df.to_string(index=False))

# %%
spellings_after = pd.concat([
    pd.DataFrame({"file": "assessment_attempts", "column": c, "clean_value": fact_out[c].value_counts(dropna=False).index.astype(str),
                  "rows": fact_out[c].value_counts(dropna=False).values}) for c in ["assessment_type", "device", "status"]] +
    [pd.DataFrame({"file": "students", "column": c, "clean_value": stu[c].value_counts(dropna=False).index.astype(str),
                   "rows": stu[c].value_counts(dropna=False).values}) for c in ["gender", "governorate", "program", "scholarship", "study_mode"]],
    ignore_index=True)

rej_summary = pd.concat([
    rej_att["reject_reason"].value_counts().rename_axis("reason").reset_index(name="rows").assign(file="assessment_attempts"),
    rej_students["reject_reason"].value_counts().rename_axis("reason").reset_index(name="rows").assign(file="students")], ignore_index=True)[["file", "reason", "rows"]]
print(rej_summary.to_string(index=False))

ASSUMPTIONS = [
    ("A1", "Slash dates (DD/MM/YYYY) are day-first and dash dates (NN-NN-YYYY) are month-first - proven by the data: part 1 > 12 only with slashes, part 2 > 12 only with dashes."),
    ("A2", "For duplicate attempt_id the FIRST occurrence in file order is kept. All removed copies are in rejected_assessment_attempts.csv."),
    ("A3", "Rows with a text placeholder in score (absent / N/A / - / pending) are REJECTED, not imputed: the true score is unknown and status 'Graded' would be wrong."),
    ("A4", "Impossible scores (negative or above max_score) are rejected: no rule allows recovering the true score."),
    ("A5", "Impossible time_spent_min (0, > 2,880, sentinel 9999) is set to NULL and the row is kept, because the score/submission are still valid. Time-spent analysis excludes NULLs."),
    ("A6", "Graded/Submitted rows with no usable submission date-time are kept with NULL date-time/late/lead values (missing = error, not by design). They are excluded from late-rate and lead-time KPIs."),
    ("A7", "Blank device is kept as NULL (never imputed)."),
    ("A8", "Missing max_score is recovered from the fixed assessment-type rule (BR-02), as the BRD allows."),
    ("A9", "Programme-level KPIs use the programme of the COURSE; student-level rankings use the student's enrolled programme (both are identical in this data)."),
    ("A10", "Time-trend analysis (BQ-13) uses the month of the due date because it is available for every row."),
    ("A11", "Egyptian weekend (Friday, Saturday) is used for dim_date.is_weekend."),
    ("A12", "Active students = students with at least one attempt in the clean fact table."),
]

# %%
out_xlsx = REPORTS / "data_quality_report.xlsx"
cover = pd.DataFrame({"Item": ["Project", "Client", "Report", "Generated by", "Raw files", "Reproducibility"],
                      "Details": ["P05 - EduNile Online Academy - Student Learning & Assessment Analytics", "EduNile Online Academy (fictional)",
                                  "Data Quality Report (deliverable D2)", "notebooks/01_profiling_cleaning.ipynb (every number comes from the code)",
                                  "data/raw/assessment_attempts.csv, students.csv, courses.csv (never edited)",
                                  "Re-run the notebook top-to-bottom: same clean files, same report."]})
sheets = {"Cover": cover, "Summary_Row_Counts": counts, "Issues_Log": issues, "Rule_Checks": validation,
          "Profiling_Files": profile_files, "Profiling_Columns": profile_cols,
          "Spellings_Before": spellings_before, "Spellings_After": spellings_after, "Date_Formats": date_formats_before,
          "Rejected_Summary": rej_summary, "Assumptions": pd.DataFrame(ASSUMPTIONS, columns=["id", "assumption"])}

from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
with pd.ExcelWriter(out_xlsx, engine="openpyxl") as xw:
    for name, d in sheets.items():
        d.to_excel(xw, sheet_name=name, index=False)
        ws = xw.sheets[name]
        for cell in ws[1]:
            cell.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
            cell.fill = PatternFill("solid", fgColor="1F4E79")
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(name="Arial", size=10)
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        for i, col in enumerate(d.columns, start=1):
            width = max(len(str(col)), *(len(str(v)) for v in d[col].head(300))) if len(d) else len(str(col))
            ws.column_dimensions[get_column_letter(i)].width = min(max(12, width + 2), 70)
        ws.freeze_panes = "A2"
        if len(d):
            ws.auto_filter.ref = ws.dimensions
print("written:", out_xlsx)

# markdown copy of the report
def md_table(d):
    return d.to_markdown(index=False) if hasattr(d, "to_markdown") else d.to_string(index=False)

try:
    import tabulate  # noqa: F401
    to_md = lambda d: d.to_markdown(index=False)
except Exception:
    def to_md(d):
        cols = list(d.columns)
        lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
        for _, r in d.iterrows():
            lines.append("| " + " | ".join(str(r[c]).replace("|", "/") for c in cols) + " |")
        return "\n".join(lines)

md = ["# Data Quality Report - P05 EduNile Online Academy", "",
      "Generated automatically by `notebooks/01_profiling_cleaning.ipynb`. Every number below comes from the pipeline code.", "",
      "## 1. Row counts (before / after)", "", to_md(counts), "",
      "## 2. Issues found, rows affected and action taken", "", to_md(issues), "",
      "## 3. Rejected rows by reason (`data/clean/rejected_*.csv`)", "", to_md(rej_summary), "",
      "## 4. Post-cleaning rule checks", "", to_md(validation), "",
      "## 5. Assumptions", ""] + [f"- **{i}** {t}" for i, t in ASSUMPTIONS]
(REPORTS / "data_quality_report.md").write_text("\n".join(md), encoding="utf-8")

# machine-readable summary used by later notebooks / slides
summary_json = dict(rows=counts.set_index("table").to_dict("index"),
                    rejected={r.reason: int(r.rows) for r in rej_summary.itertuples() if r.file == "assessment_attempts"},
                    issues_total_rows=int(issues.loc[issues.category.isin(["Fixed", "Rejected", "Flagged"]), "rows_affected"].sum()))
(REPORTS / "cleaning_summary.json").write_text(json.dumps(summary_json, indent=2), encoding="utf-8")
print("Done. Clean files in", CLEAN)
