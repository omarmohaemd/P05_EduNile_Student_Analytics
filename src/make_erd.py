"""Draw the star-schema ERD (sql/erd.png) with matplotlib."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
fig, ax = plt.subplots(figsize=(17, 11))
ax.set_xlim(0, 170); ax.set_ylim(0, 110); ax.axis("off")

def table(x, y, w, title, rows, color, fact=False):
    h = 5 + 3.2 * len(rows)
    ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="round,pad=0.2,rounding_size=1", fc="white", ec=color, lw=2.2))
    ax.add_patch(FancyBboxPatch((x, y - 5), w, 5, boxstyle="round,pad=0.2,rounding_size=1", fc=color, ec=color))
    ax.text(x + w / 2, y - 2.5, title, ha="center", va="center", color="white", fontsize=12, fontweight="bold")
    pos = {}
    for i, (name, typ, tag) in enumerate(rows):
        yy = y - 5 - 3.2 * (i + 0.6)
        weight = "bold" if tag in ("PK", "FK") else "normal"
        ax.text(x + 1.2, yy, f"{tag:<3}" if tag else "   ", fontsize=8.5, family="monospace", color="#b03030" if tag == "PK" else "#1f5f9f", va="center", fontweight="bold")
        ax.text(x + 5, yy, name, fontsize=9, va="center", fontweight=weight)
        ax.text(x + w - 1.2, yy, typ, fontsize=8, va="center", ha="right", color="#555")
        pos[name] = (x, x + w, yy)
    return pos

students = table(3, 104, 42, "students  (dimension)", [
    ("student_id", "TEXT", "PK"), ("full_name", "TEXT", ""), ("gender", "M/F", ""), ("birth_date", "DATE", ""),
    ("governorate", "TEXT (20 official)", ""), ("program", "TEXT (5)", ""), ("enrollment_date", "DATE", ""),
    ("scholarship", "Yes/No", ""), ("study_mode", "Online/Hybrid/On-Campus", ""), ("age_at_enrollment", "REAL", "")], "#2E75B6")
courses = table(3, 62, 42, "courses  (dimension)", [
    ("course_id", "TEXT", "PK"), ("course_name", "TEXT", ""), ("program", "TEXT (5)", ""), ("level", "Beg/Int/Adv", ""),
    ("instructor", "TEXT", ""), ("credit_hours", "INT > 0", "")], "#2E75B6")
dates = table(125, 104, 42, "dim_date  (generated)", [
    ("full_date", "DATE", "PK"), ("year", "INT", ""), ("quarter", "INT 1-4", ""), ("month", "INT 1-12", ""),
    ("month_name", "TEXT", ""), ("week", "INT", ""), ("weekday", "TEXT", ""), ("is_weekend", "0/1", "")], "#2E75B6")
fact_rows = [
    ("attempt_id", "TEXT", "PK"), ("student_id", "TEXT NOT NULL", "FK"), ("course_id", "TEXT NOT NULL", "FK"),
    ("due_date", "DATE NOT NULL", "FK"), ("submission_date", "DATE (NULL if Missing)", "FK"),
    ("assessment_type", "Quiz|Assignment|Midterm|Final|Project", ""), ("due_datetime", "DATETIME", ""),
    ("submission_datetime", "DATETIME", ""), ("attempt_no", "1,2,3", ""), ("score", "REAL 0..max_score", ""),
    ("max_score", "10/20/30/40/50 by type", ""), ("score_pct", "REAL", ""), ("is_passed", "0/1", ""),
    ("time_spent_min", "REAL (0, 2880]", ""), ("device", "Laptop|Mobile|Tablet|Lab PC", ""),
    ("status", "Graded|Submitted|Missing", ""), ("is_late", "0/1", ""), ("lead_time_hours", "REAL", ""),
    ("submission_hour", "0-23", ""), ("due_year / due_month / due_month_name / due_weekday", "derived", ""),
    ("sub_year / sub_month / sub_month_name / sub_weekday", "derived", "")]
fact = table(55, 104, 60, "assessment_attempts  (FACT)", fact_rows, "#C55A11", fact=True)

def link(p_from, x_from_side, p_to, x_to_side, color="#444"):
    x1 = p_from[0] if x_from_side == "L" else p_from[1]
    x2 = p_to[0] if x_to_side == "L" else p_to[1]
    ax.annotate("", xy=(x2, p_to[2]), xytext=(x1, p_from[2]),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, connectionstyle="arc3,rad=0.0"))

link(fact["student_id"], "L", students["student_id"], "R")
link(fact["course_id"], "L", courses["course_id"], "R")
link(fact["due_date"], "R", dates["full_date"], "L")
link(fact["submission_date"], "R", dates["full_date"], "L")
ax.text(50, 88, "N : 1", fontsize=9, color="#444", fontweight="bold")
ax.text(50, 56, "N : 1", fontsize=9, color="#444", fontweight="bold")
ax.text(116, 91, "N:1 due", fontsize=7.5, color="#444", fontweight="bold")
ax.text(116, 79, "N:1 submitted", fontsize=7.5, color="#444", fontweight="bold")
ax.text(85, 108.5, "P05 EduNile Online Academy - Star Schema (ERD)", ha="center", fontsize=16, fontweight="bold")
ax.text(3, 17, "Constraints derived from business rules\n"
        "BR-01 PK on attempt_id    BR-02 max_score fixed per type (CHECK)    BR-03 score BETWEEN 0 AND max_score\n"
        "BR-04 Missing => no submission/score/time; Submitted => no score; Graded => score present (CHECKs)\n"
        "BR-06 time_spent_min in (0, 2880]    BR-07 foreign keys to students / courses    BR-08 scholarship Yes/No, official governorates\n"
        "Indexes: student_id, course_id, due_date, submission_date, status, assessment_type, (student_id, due_datetime)",
        fontsize=9.5, va="top", family="DejaVu Sans", bbox=dict(boxstyle="round", fc="#F4F8FC", ec="#2E75B6"))
ax.text(167, 2, "PK = primary key   FK = foreign key", ha="right", fontsize=8.5, color="#555")
fig.savefig(ROOT / "sql" / "erd.png", dpi=130, bbox_inches="tight")
print("saved sql/erd.png")
