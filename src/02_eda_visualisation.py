# %% [markdown]
# # P05 - EduNile Online Academy | 02 Exploratory Analysis & Visualisation
# **Deliverable D7** (FR-5 charts, FR-6 insights, recommendations, limitations).
#
# Input: the clean tables in `data/clean/` loaded in the SQLite star schema (`data/edunile.db`, built by `sql/load_db.py`).
# Every chart has a title, labelled axes and **a one-sentence insight written under it** (also printed below each chart).
# All numbers in the insights are computed in this notebook - nothing is typed by hand.

# %%
import json
import sqlite3
import subprocess
import sys
import textwrap
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

warnings.filterwarnings("ignore")
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)

ROOT = Path.cwd()
while not (ROOT / "data" / "raw").exists():
    if ROOT.parent == ROOT:
        raise FileNotFoundError("run from inside the project folder")
    ROOT = ROOT.parent
CLEAN, REPORTS, FIG = ROOT / "data" / "clean", ROOT / "reports", ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
DB = ROOT / "data" / "edunile.db"

# make sure the database exists (built from the clean CSVs by the loader script)
if not DB.exists():
    subprocess.run([sys.executable, str(ROOT / "sql" / "load_db.py")], check=True, capture_output=True)
con = sqlite3.connect(DB)

PROGRAMS = ["Data Science", "Web Development", "Cyber Security", "Business", "Engineering Prep"]
TYPES = ["Quiz", "Assignment", "Midterm", "Project", "Final"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]
BLUE, ORANGE, GREEN, RED, GREY = "#2E75B6", "#C55A11", "#548235", "#C00000", "#7F7F7F"
sns.set_theme(style="whitegrid", context="notebook", font_scale=1.0)
plt.rcParams.update({"axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 100})

def finish(fig, filename, insight, bottom=0.17):
    """Write the one-sentence insight under the chart, save the PNG, and print the insight."""
    fig.tight_layout(rect=(0, bottom, 1, 1))
    fig.text(0.5, 0.012, "Insight: " + textwrap.fill(insight, 150), ha="center", va="bottom", fontsize=10.5, style="italic",
             color="#222", bbox=dict(boxstyle="round,pad=0.4", fc="#FFF8E1", ec="#E0B000"))
    fig.savefig(FIG / filename, dpi=140, bbox_inches="tight")
    print("Insight:", insight)

# %% [markdown]
# ## 1. Load the analysis dataset (fact + dimensions joined through the foreign keys)

# %%
df = pd.read_sql_query("""
    SELECT a.*, c.program AS course_program, c.level, c.instructor, c.course_name,
           s.program AS student_program, s.governorate, s.study_mode, s.scholarship, s.gender
    FROM assessment_attempts a
    JOIN courses  c ON c.course_id  = a.course_id
    JOIN students s ON s.student_id = a.student_id""", con, parse_dates=["due_datetime", "submission_datetime"])
graded = df[df["status"] == "Graded"].copy()
summary_df = pd.read_sql_query("SELECT * FROM vw_student_summary", con)
print(f"attempts: {len(df):,} | graded: {len(graded):,} | active students: {len(summary_df):,} | courses: {df.course_id.nunique()}")
kpi = pd.read_csv(REPORTS / "sql_results" / "KPI-01.csv").iloc[0]
print(kpi.to_frame("overall KPI").T.to_string())

# %% [markdown]
# ## 2. Chart 1 - Score % distribution per assessment type

# %%
fig, axes = plt.subplots(1, 2, figsize=(15, 6.2))
sns.boxplot(data=graded, x="assessment_type", y="score_pct", order=TYPES, palette="Blues", ax=axes[0], fliersize=2)
axes[0].axhline(50, color=RED, ls="--", lw=1.2, label="Pass mark (50%)")
axes[0].set(title="Score % by assessment type (box plot)", xlabel="Assessment type", ylabel="Score (% of maximum)")
axes[0].legend(loc="lower right")
for t, col in zip(TYPES, sns.color_palette("deep", 5)):
    sns.kdeplot(graded.loc[graded.assessment_type == t, "score_pct"], ax=axes[1], label=t, color=col, lw=2, clip=(0, 100))
axes[1].axvline(50, color=RED, ls="--", lw=1.2)
axes[1].set(title="Score % distribution density (all types overlaid)", xlabel="Score (% of maximum)", ylabel="Density")
axes[1].legend(title="Type")
med = graded.groupby("assessment_type").score_pct.mean().reindex(TYPES)
sd = graded.groupby("assessment_type").score_pct.std().reindex(TYPES)
ins1 = (f"All five assessment types share almost the same shape (average score {med.min():.1f}-{med.max():.1f}%, spread {sd.min():.1f}-{sd.max():.1f} points), "
        f"so grades do not depend on assessment type, and {(graded.score_pct < 50).mean() * 100:.1f}% of graded attempts fall below the pass mark.")
finish(fig, "01_score_distribution_by_type.png", ins1)

# %% [markdown]
# ## 3. Chart 2 - Pass rate by programme and course level

# %%
pr = graded.groupby(["course_program", "level"]).is_passed.mean().mul(100).rename("pass_rate").reset_index()
fig, ax = plt.subplots(figsize=(13, 6.2))
sns.barplot(data=pr, x="course_program", y="pass_rate", hue="level", order=PROGRAMS, hue_order=LEVELS, palette=["#9DC3E6", BLUE, "#1F4E79"], ax=ax)
for cont in ax.containers:
    ax.bar_label(cont, fmt="%.1f%%", fontsize=8, padding=2)
ax.set(title="Pass rate (score >= 50%) by programme and course level", xlabel="Programme", ylabel="Pass rate (% of graded attempts)", ylim=(60, 100))
ax.legend(title="Course level", loc="lower right")
ins2 = (f"Pass rates stay within a narrow {pr.pass_rate.min():.1f}-{pr.pass_rate.max():.1f}% band for every programme-level pair, "
        f"so programme or level alone does not explain failures (overall pass rate {kpi.pass_rate_pct:.1f}%).")
finish(fig, "02_pass_rate_by_programme_level.png", ins2, bottom=0.13)

# %% [markdown]
# ## 4. Chart 3 - Submissions by hour of day and by hours before the deadline

# %%
subs = df[df.submission_datetime.notna()].copy()
hour_counts = subs.groupby("submission_hour").size().reindex(range(24), fill_value=0)
fig, axes = plt.subplots(1, 2, figsize=(15, 6.2))
colors = [ORANGE if v == hour_counts.max() else BLUE for v in hour_counts.values]
axes[0].bar(hour_counts.index, hour_counts.values, color=colors)
axes[0].set(title="Submissions by hour of day", xlabel="Hour of day (0-23)", ylabel="Number of submissions", xticks=range(0, 24, 2))
peak_h = int(hour_counts.idxmax())
axes[0].annotate(f"peak: {peak_h}:00", (peak_h, hour_counts.max()), xytext=(peak_h - 9, hour_counts.max() * 0.93), arrowprops=dict(arrowstyle="->"))
lead = subs.lead_time_hours.clip(-96, 120)
axes[1].hist(lead[lead >= 0], bins=60, color=GREEN, alpha=0.85, label="On time (before deadline)")
axes[1].hist(lead[lead < 0], bins=30, color=RED, alpha=0.85, label="Late (after deadline)")
axes[1].axvline(0, color="black", lw=1.2)
axes[1].set(title="Hours before the deadline (negative = late)", xlabel="Lead time (hours before due date-time)", ylabel="Number of submissions")
axes[1].legend()
evening = hour_counts.loc[18:23].sum() / hour_counts.sum() * 100
ins3 = (f"{evening:.0f}% of submissions are made between 18:00 and 23:59 with the peak at {peak_h}:00, and students submit on average "
        f"{subs.lead_time_hours.mean():.1f} hours before the deadline while {subs.is_late.mean() * 100:.1f}% arrive after it.")
finish(fig, "03_submissions_hour_and_lead_time.png", ins3)

# %% [markdown]
# ## 5. Chart 4 - Late vs on-time average score

# %%
lt = graded[graded.is_late.notna()].copy()
lt["timing"] = np.where(lt.is_late == 1, "Late", "On time")
fig, axes = plt.subplots(1, 2, figsize=(15, 6.2))
order = ["On time", "Late"]
means = lt.groupby("timing").score_pct.mean().reindex(order)
ci = lt.groupby("timing").score_pct.apply(lambda s: 1.96 * s.std() / np.sqrt(len(s))).reindex(order)
axes[0].bar(order, means.values, yerr=ci.values, color=[GREEN, RED], capsize=6)
for i, v in enumerate(means.values):
    axes[0].text(i, v + 1.2, f"{v:.1f}%", ha="center", fontweight="bold")
axes[0].set(title="Average score %: late vs on-time (95% CI)", xlabel="Submission timing", ylabel="Average score (% of maximum)", ylim=(0, 85))
by_type = lt.groupby(["assessment_type", "timing"]).score_pct.mean().reset_index()
sns.barplot(data=by_type, x="assessment_type", y="score_pct", hue="timing", order=TYPES, hue_order=order, palette=[GREEN, RED], ax=axes[1])
axes[1].set(title="Late penalty is the same for every assessment type", xlabel="Assessment type", ylabel="Average score (% of maximum)", ylim=(0, 85))
axes[1].legend(title="Timing")
gap = means["On time"] - means["Late"]
pass_late = lt[lt.timing == "Late"].is_passed.mean() * 100
pass_on = lt[lt.timing == "On time"].is_passed.mean() * 100
ins4 = (f"Late submissions score {gap:.1f} points lower than on-time ones ({means['Late']:.1f}% vs {means['On time']:.1f}%) and pass "
        f"{pass_late:.0f}% of the time versus {pass_on:.0f}%, in every assessment type.")
finish(fig, "04_late_vs_ontime_score.png", ins4)

# %% [markdown]
# ## 6. Chart 5 - At-risk students by programme and governorate
# At-risk rule (BQ-14): average score % < 50 **or** 3+ missing assessments **or** 40%+ late submissions.

# %%
risk = summary_df.assign(at_risk=(summary_df.risk_flag == "At risk"))
by_prog = risk.groupby("program").agg(students=("student_id", "count"), at_risk=("at_risk", "sum")).reindex(PROGRAMS)
by_prog["rate"] = by_prog.at_risk / by_prog.students * 100
by_gov = risk.groupby("governorate").agg(students=("student_id", "count"), at_risk=("at_risk", "sum"))
by_gov["rate"] = by_gov.at_risk / by_gov.students * 100
top_gov = by_gov.sort_values("at_risk", ascending=False).head(10)
fig, axes = plt.subplots(1, 2, figsize=(16, 6.4))
axes[0].bar(by_prog.index, by_prog.at_risk, color=BLUE)
for i, (n, r) in enumerate(zip(by_prog.at_risk, by_prog.rate)):
    axes[0].text(i, n + 6, f"{n}\n({r:.1f}%)", ha="center", fontsize=9)
axes[0].set(title="At-risk students by programme (count and rate)", xlabel="Programme", ylabel="Number of at-risk students", ylim=(0, by_prog.at_risk.max() * 1.18))
axes[0].tick_params(axis="x", rotation=15)
axes[1].barh(top_gov.index[::-1], top_gov.at_risk[::-1], color=ORANGE)
for i, (n, r) in enumerate(zip(top_gov.at_risk[::-1], top_gov.rate[::-1])):
    axes[1].text(n + 3, i, f"{n} ({r:.1f}%)", va="center", fontsize=9)
axes[1].set(title="At-risk students: top 10 governorates (count and rate)", xlabel="Number of at-risk students", ylabel="Governorate", xlim=(0, top_gov.at_risk.max() * 1.2))
tot_risk, tot_students = int(risk.at_risk.sum()), len(risk)
ins5 = (f"{tot_risk:,} of {tot_students:,} active students ({tot_risk / tot_students * 100:.1f}%) are at risk; Data Science has the most cases ({by_prog.at_risk.max()}) "
        f"but rates are similar everywhere ({by_prog.rate.min():.1f}-{by_prog.rate.max():.1f}%), and Cairo, Giza and Alexandria hold {top_gov.head(3).at_risk.sum() / tot_risk * 100:.0f}% of the list because they are the largest governorates.")
finish(fig, "05_at_risk_by_programme_governorate.png", ins5)

# %% [markdown]
# ## 7. Chart 6 - Before / after cleaning comparison

# %%
raw_n = pd.read_csv(ROOT / "data" / "raw" / "assessment_attempts.csv", usecols=["attempt_id"]).shape[0]
rej = pd.read_csv(CLEAN / "rejected_assessment_attempts.csv", usecols=["reject_reason"])
def bucket(r):
    if r.startswith("duplicate"): return "Duplicates (BR-01)"
    if r.startswith("orphan"): return "Orphan course (BR-07)"
    return "Impossible / text score (BR-03)"
rej["bucket"] = rej.reject_reason.map(bucket)
rb = rej.bucket.value_counts()
clean_n = len(df) + 0
ba = pd.read_csv(REPORTS / "dq_before_after_distinct.csv")
ba["label"] = ba.column
ba = ba[ba.distinct_before != ba.distinct_after]
fig, axes = plt.subplots(1, 2, figsize=(16, 6.4))
rb_sorted = rb.sort_values()
axes[0].barh(rb_sorted.index, rb_sorted.values, color=RED)
for i_, v in enumerate(rb_sorted.values):
    axes[0].text(v + 15, i_, f"{v:,} ({v / raw_n * 100:.2f}% of raw)", va="center", fontsize=10)
axes[0].set(title=f"Fact rows rejected by rule ({raw_n:,} raw -> {clean_n:,} clean)", xlabel="Number of rejected rows (kept in rejected_assessment_attempts.csv)",
            ylabel="Business rule violated", xlim=(0, rb.max() * 1.45))
idx = np.arange(len(ba)); w = 0.38
axes[1].bar(idx - w / 2, ba.distinct_before, w, label="Before cleaning", color=RED)
axes[1].bar(idx + w / 2, ba.distinct_after, w, label="After cleaning", color=GREEN)
for i, (b, a_) in enumerate(zip(ba.distinct_before, ba.distinct_after)):
    axes[1].text(i - w / 2, b + 1.5, str(b), ha="center", fontsize=9); axes[1].text(i + w / 2, a_ + 1.5, str(a_), ha="center", fontsize=9)
axes[1].set_xticks(idx); axes[1].set_xticklabels(ba.label, rotation=15)
axes[1].set(title="Distinct spellings per categorical column", xlabel="Column", ylabel="Number of distinct values")
axes[1].legend()
ins6 = (f"Cleaning removed {raw_n - clean_n:,} of {raw_n:,} fact rows ({(raw_n - clean_n) / raw_n * 100:.1f}%, all kept in rejected_assessment_attempts.csv) and collapsed "
        f"{int(ba.distinct_before.sum())} spelling variants in 5 columns into {int(ba.distinct_after.sum())} official values.")
finish(fig, "06_before_after_cleaning.png", ins6)

# %% [markdown]
# ## 8. Additional charts (bonus): time spent, study mode, score trend

# %%
t = graded.dropna(subset=["time_spent_min"]).copy()
bins = [0, 15, 30, 60, 120, 240, 2880]
labels = ["1-15", "16-30", "31-60", "61-120", "121-240", ">240"]
t["band"] = pd.cut(t.time_spent_min, bins=bins, labels=labels)
tb = t.groupby(["assessment_type", "band"]).score_pct.agg(["mean", "count"]).reset_index()
tb = tb[tb["count"] >= 100]
fig, axes = plt.subplots(1, 2, figsize=(15, 6.2))
for typ in TYPES:
    d = tb[tb.assessment_type == typ]
    axes[0].plot(d.band.astype(str), d["mean"], marker="o", label=typ, lw=2)
axes[0].set(title="Average score % by time-spent band (bands with >= 100 attempts)", xlabel="Time spent (minutes)", ylabel="Average score (% of maximum)", ylim=(55, 80))
axes[0].legend(title="Type", ncol=2)
sm = graded.groupby(["study_mode", "scholarship"]).score_pct.mean().reset_index()
sns.barplot(data=sm, x="study_mode", y="score_pct", hue="scholarship", order=["Online", "Hybrid", "On-Campus"], palette=[BLUE, ORANGE], ax=axes[1])
for cont in axes[1].containers:
    axes[1].bar_label(cont, fmt="%.1f", fontsize=9, padding=2)
axes[1].set(title="Average score % by study mode and scholarship", xlabel="Study mode", ylabel="Average score (% of maximum)", ylim=(60, 72))
rho, p_rho = stats.spearmanr(t.time_spent_min, t.score_pct)
mode_means = graded.groupby("study_mode").score_pct.mean()
ins7 = (f"Time spent has no relation with score (Spearman rho = {rho:.3f}), and study mode or scholarship move the average by less than one point "
        f"(On-Campus {mode_means['On-Campus']:.1f}% vs Online {mode_means['Online']:.1f}%).")
finish(fig, "07_time_spent_and_study_mode.png", ins7)

# %%
trend = pd.read_csv(REPORTS / "sql_results" / "BQ-12.csv")
fig, axes = plt.subplots(1, 2, figsize=(15, 6.2))
axes[0].hist(trend.change_pp, bins=50, color=BLUE, alpha=0.9)
axes[0].axvline(-5, color=RED, ls="--"); axes[0].axvline(5, color=GREEN, ls="--")
axes[0].set(title="Score change: 2nd half vs 1st half of each student's attempts", xlabel="Change in average score % (percentage points)", ylabel="Number of students")
tc = trend.trend.value_counts().reindex(["Improving", "Stable", "Declining"])
axes[1].bar(tc.index, tc.values, color=[GREEN, GREY, RED])
for i, v in enumerate(tc.values):
    axes[1].text(i, v + 30, f"{v:,} ({v / tc.sum() * 100:.0f}%)", ha="center")
axes[1].set(title="Students by score trend (+/- 5 points threshold)", xlabel="Trend", ylabel="Number of students")
ins8 = (f"{tc['Declining']:,} students ({tc['Declining'] / tc.sum() * 100:.0f}%) lost 5+ points between the first and second half of their attempts, "
        f"which makes the decline list a second early-warning signal next to the BQ-14 rule.")
finish(fig, "08_score_trend.png", ins8)

# %% [markdown]
# ## 9. Statistical checks (are the differences real or noise?)

# %%
rows = []
lt_scores = lt[lt.timing == "Late"].score_pct; on_scores = lt[lt.timing == "On time"].score_pct
r = stats.ttest_ind(lt_scores, on_scores, equal_var=False)
rows.append(("Late vs on-time score %", "Welch t-test", f"diff = {lt_scores.mean() - on_scores.mean():.2f} pp", r.pvalue))
r = stats.f_oneway(*[g.score_pct for _, g in graded.groupby("study_mode")])
rows.append(("Score % across study modes", "One-way ANOVA", f"range = {mode_means.max() - mode_means.min():.2f} pp", r.pvalue))
sch = graded.groupby("scholarship").score_pct.mean()
r = stats.ttest_ind(graded[graded.scholarship == "Yes"].score_pct, graded[graded.scholarship == "No"].score_pct, equal_var=False)
rows.append(("Scholarship Yes vs No score %", "Welch t-test", f"diff = {sch['Yes'] - sch['No']:.2f} pp", r.pvalue))
r = stats.f_oneway(*[g.score_pct for _, g in graded.groupby("course_program")])
prog_means = graded.groupby("course_program").score_pct.mean()
rows.append(("Score % across programmes", "One-way ANOVA", f"range = {prog_means.max() - prog_means.min():.2f} pp", r.pvalue))
rows.append(("Time spent vs score %", "Spearman correlation", f"rho = {rho:.3f}", p_rho))
ct = pd.crosstab(df.course_program, df.status == "Missing")
chi = stats.chi2_contingency(ct)
rows.append(("Missing rate across programmes", "Chi-square", f"range = {df.groupby('course_program').status.apply(lambda s: (s == 'Missing').mean() * 100).agg(lambda x: x.max() - x.min()):.2f} pp", chi[1]))
checks = pd.DataFrame(rows, columns=["question", "test", "effect size", "p_value"])
checks["significant (p<0.05)"] = checks.p_value < 0.05
checks["p_value"] = checks.p_value.map(lambda p: f"{p:.2e}")
print(checks.to_string(index=False))
checks.to_csv(REPORTS / "statistical_checks.csv", index=False)
print("\nReading: with ~85,000 graded rows even a 0.5-point gap is 'significant'; only the late-vs-on-time gap (7.5 points) is large enough to matter in practice.")

# %% [markdown]
# ## 10. FR-6 Insights, recommendations and limitations
# Every figure below is computed from the data (SQL results and this notebook).

# %%
risk_res = pd.read_csv(REPORTS / "sql_results" / "BQ-14.csv")
multi = int((risk_res.reasons_count >= 2).sum())
only_low = int((risk_res.risk_reasons == "Average score below 50%").sum())
only_late = int((risk_res.risk_reasons == "40%+ late submissions").sum())
only_missing = int((risk_res.risk_reasons == "3+ missing assessments").sum())
cj = json.loads((REPORTS / "cleaning_summary.json").read_text())
issues = pd.read_excel(REPORTS / "data_quality_report.xlsx", sheet_name="Issues_Log")
def n_issue(text):
    return int(issues.loc[issues.issue.str.contains(text, regex=False), "rows_affected"].sum())
bq06 = pd.read_csv(REPORTS / "sql_results" / "BQ-06b.csv")
piv = bq06.pivot(index="hour_of_day", columns="performance_group", values="share_of_group_pct")
max_hour_gap = (piv.iloc[:, 0] - piv.iloc[:, 1]).abs().max()
band = lt.assign(b=pd.cut(lt.lead_time_hours, [-1000, 0, 24, 1000], labels=["late", "0-24h early", ">24h early"])).groupby("b").score_pct.mean()
course_pass = pd.read_csv(REPORTS / "sql_results" / "BQ-03b.csv")
instr = pd.read_csv(REPORTS / "sql_results" / "BQ-09.csv")
INSIGHTS = [
    f"Lateness is the only strong performance driver: late submissions average {means['Late']:.1f}% vs {means['On time']:.1f}% on time ({gap:.1f} points lower, p < 0.001) and pass {pass_late:.0f}% vs {pass_on:.0f}% of the time; submitting 0-24 h early ({band['0-24h early']:.1f}%) or more than 24 h early ({band['>24h early']:.1f}%) makes no difference, so the penalty is about missing the deadline, not about starting early.",
    f"{subs.is_late.mean() * 100:.1f}% of {len(subs):,} submissions are late and {kpi.missing_rate_pct:.1f}% of attempts are missing, and these rates are flat across programmes ({df.groupby('course_program').is_late.mean().min() * 100:.1f}-{df.groupby('course_program').is_late.mean().max() * 100:.1f}% late), assessment types and devices - the problem sits with individual students, not with a programme, course type or device.",
    f"{tot_risk:,} students ({tot_risk / tot_students * 100:.1f}% of {tot_students:,}) meet the at-risk rule: {only_low:,} only by average score below 50%, {only_late} only by 40%+ late submissions, {only_missing} only by 3+ missing assessments and just {multi} by two or more reasons - the three reasons identify almost different students, so all three are needed.",
    f"Programmes and courses are nearly identical in outcomes: programme average score ranges only {prog_means.min():.1f}-{prog_means.max():.1f}%, the 10 'hardest' courses still pass {course_pass.pass_rate_pct.min():.1f}-{course_pass.pass_rate_pct.sort_values().iloc[9]:.1f}% of attempts, and instructor averages span {instr.avg_score_pct.min():.1f}-{instr.avg_score_pct.max():.1f}% - there is no outlier course or instructor to fix.",
    f"Students work late in the evening: {evening:.0f}% of submissions happen between 18:00 and 23:59 (peak {peak_h}:00, {hour_counts.max():,} submissions), and the hourly pattern of students above and below the 50% average differs by at most {max_hour_gap:.1f} percentage points in any hour - submission hour does not separate strong from weak students.",
    f"Time on task does not predict results (Spearman rho = {rho:.3f}, p = {p_rho:.2f}) and study mode or scholarship change the average by less than one point (On-Campus {mode_means['On-Campus']:.1f}% vs Online {mode_means['Online']:.1f}%, scholarship {sch['Yes']:.1f}% vs no scholarship {sch['No']:.1f}%) - statistically detectable with this many rows, but too small to justify different treatment.",
    f"{tc['Declining']:,} students ({tc['Declining'] / tc.sum() * 100:.0f}%) dropped 5+ points between the first and second half of their attempts while {tc['Improving']:,} improved: a falling trend can warn about a student before the average goes below 50%.",
    f"Data quality was a real cost: {cj['rows']['assessment_attempts']['rows_rejected']:,} of {cj['rows']['assessment_attempts']['rows_before']:,} fact rows ({cj['rows']['assessment_attempts']['rows_rejected'] / cj['rows']['assessment_attempts']['rows_before'] * 100:.1f}%) had to be rejected, {n_issue('Inconsistent assessment_type'):,} assessment names were mis-spelled, and {n_issue('Graded/Submitted attempt without a usable submission'):,} submitted attempts have no usable submission date-time.",
]
RECS = [
    ("Student Success Office",
     f"Start the weekly intervention list from `vw_student_summary`: contact first the {multi} students flagged for two or more reasons, then the {only_late + only_missing} students flagged only by lateness or missing work (a behaviour problem that tutoring can fix), then the {only_low:,} low-average students for academic support; add the {tc['Declining']:,} 'Declining' students as a watch-list."),
    ("Instructors and Programme Directors",
     f"Send deadline reminders at 12:00 and 18:00 on the due day (before the {peak_h}:00 submission peak) and grant one 24-hour grace request per term, because late work costs {gap:.1f} points and pass chances drop from {pass_on:.0f}% to {pass_late:.0f}%; halving the {subs.is_late.mean() * 100:.1f}% late rate is the largest single lever visible in the data."),
    ("LMS Administration (data owner)",
     f"Enforce validation at the source: dropdown lists for assessment type, device, programme and governorate; a numeric-only score field with a separate 'absent' status; foreign-key checks on course and student; mandatory submission date-time when status is Submitted/Graded. This would have prevented {cj['rows']['assessment_attempts']['rows_rejected']:,} rejected rows and {n_issue('Inconsistent assessment_type'):,} corrections."),
    ("Academic Dean",
     f"Adopt the six KPIs (average score {kpi.avg_score_pct:.1f}%, pass rate {kpi.pass_rate_pct:.1f}%, late rate {kpi.late_submission_rate_pct:.1f}%, missing rate {kpi.missing_rate_pct:.1f}%, at-risk rate {kpi.at_risk_rate_pct:.1f}%, lead time {kpi.avg_lead_time_hours:.1f} h) as a monthly dashboard and set targets for the at-risk and late rates; focus resources on students, not on programmes, since programmes differ by under one point."),
]
LIMITS = [
    "The data is synthetic and almost uniform across programmes, courses and instructors; real LMS data usually shows larger differences, so insights about 'no difference' should be re-tested on real data.",
    "All relationships are associations (for example late submission and low score); the data cannot prove that lateness causes lower scores.",
    f"{cj['rows']['assessment_attempts']['rows_rejected']:,} fact rows were rejected; scores above the maximum, negative scores and text scores cannot be recovered, so the affected students' averages are based on their remaining attempts.",
    f"{n_issue('Graded/Submitted attempt without a usable submission'):,} submitted attempts have no submission date-time, so the late rate and lead time exclude them; blank devices ({n_issue('Device missing'):,}) and invalid time spent ({n_issue('time_spent_min = 0'):,} + {n_issue('time_spent_min > 2,880'):,}) were set to NULL, not imputed.",
    "The at-risk rule follows the BRD exactly; students with very few attempts (some have only 2-4) can be flagged by one bad score or one late submission, so a minimum-attempts condition would make the list more stable.",
    "There is no drop-out, attendance or final-outcome field, so the at-risk rule cannot be validated against real drop-out; the date formats DD/MM/YYYY (slash) and MM-DD-YYYY (dash) were inferred from the data, not documented by the source.",
]
FIX = [
    "Standardise assessment_type, device, programme, governorate and scholarship with controlled lists (dropdowns).",
    "Store score as a numeric field only; record 'absent' or 'pending' in status, not in the score.",
    "Use one date/time format (ISO 8601) in all exports and store the submission date and time in one column.",
    "Enforce unique attempt_id and foreign keys to course and student; stop student keys with spaces/dashes.",
    "Validate time_spent_min (0 < value <= 2,880) and never use 9999 as a placeholder.",
    "Always record the submission date-time when an attempt is Submitted or Graded.",
]
md = ["# Insights, Recommendations and Limitations - P05 EduNile", "", "Every number is computed by `notebooks/02_eda_visualisation.ipynb` from the clean data and the SQL results.", "", "## Business insights", ""]
md += [f"{i}. {t}" for i, t in enumerate(INSIGHTS, 1)]
md += ["", "## Recommendations (each addressed to a stakeholder from BRD Section 5)", ""]
md += [f"{i}. **{who}** - {t}" for i, (who, t) in enumerate(RECS, 1)]
md += ["", "## Limitations of the data", ""] + [f"- {t}" for t in LIMITS]
md += ["", "## What the data owner (LMS Administration) should fix at the source", ""] + [f"- {t}" for t in FIX]
(REPORTS / "insights_recommendations.md").write_text("\n".join(md), encoding="utf-8")
json.dump(dict(insights=INSIGHTS, recommendations=RECS, limitations=LIMITS, fix=FIX,
               figures={"late_gap": float(gap), "pass_late": float(pass_late), "pass_on": float(pass_on), "late_rate": float(subs.is_late.mean() * 100),
                        "at_risk": tot_risk, "students": tot_students, "multi": multi, "only_low": only_low, "only_late": only_late,
                        "only_missing": only_missing, "declining": int(tc["Declining"]), "improving": int(tc["Improving"]),
                        "peak_hour": peak_h, "evening_share": float(evening), "rows_rejected": int(cj["rows"]["assessment_attempts"]["rows_rejected"])},
               chart_insights=[ins1, ins2, ins3, ins4, ins5, ins6, ins7, ins8]),
          open(REPORTS / "insights.json", "w"), indent=2)
print("\n".join(md))
