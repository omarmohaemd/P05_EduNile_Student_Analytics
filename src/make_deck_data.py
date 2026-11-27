"""Collect every number used on the slides into reports/deck_data.json (so the deck always matches the analysis)."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "reports"
S = R / "sql_results"
ins = json.loads((R / "insights.json").read_text())
cs = json.loads((R / "cleaning_summary.json").read_text())
issues = pd.read_excel(R / "data_quality_report.xlsx", sheet_name="Issues_Log")

def n(text):
    return int(issues.loc[issues.issue.str.contains(text, regex=False), "rows_affected"].sum())

kpi = pd.read_csv(S / "KPI-01.csv").iloc[0].to_dict()
prog = pd.read_csv(S / "KPI-02.csv")
b05b = pd.read_csv(S / "BQ-05b.csv")
b06 = pd.read_csv(S / "BQ-06a.csv").sort_values("hour_of_day")
b14 = pd.read_csv(S / "BQ-14.csv")
b01 = pd.read_csv(S / "BQ-01.csv").iloc[0].to_dict()
b12 = pd.read_csv(S / "BQ-12.csv")
reasons = dict(low_only=ins["figures"]["only_low"], late_only=ins["figures"]["only_late"], missing_only=ins["figures"]["only_missing"],
               multi=ins["figures"]["multi"])
data = dict(
    kpi=kpi, bq01=b01, programmes=prog.to_dict("records"),
    late=b05b.to_dict("records"), hours=b06[["hour_of_day", "submissions"]].to_dict("records"),
    risk_by_program=b14.groupby("program").size().sort_values(ascending=False).to_dict(),
    risk_total=int(len(b14)), reasons=reasons,
    trend=b12.trend.value_counts().to_dict(),
    rows=cs["rows"], rejected=cs["rejected"],
    dq=[["Assessment type spelled 32 ways", n("Inconsistent assessment_type")],
        ["Submission date in 5 formats", n("submission_date in mixed")],
        ["Submission time in 3 formats", n("submission_time in mixed")],
        ["Missing max_score (recovered by rule)", n("max_score missing")],
        ["Duplicate attempts removed", n("Exact duplicate") + n("Near-duplicates")],
        ["Impossible scores (negative / above max)", n("Score below 0") + n("Score above max_score")],
        ["Text in score field", n("Text placeholder")],
        ["Orphan course keys", n("Orphan course_id")],
        ["Impossible time spent (set to NULL)", n("time_spent_min = 0") + n("time_spent_min > 2,880")],
        ["Submitted without date-time (kept, flagged)", n("Graded/Submitted attempt without a usable submission")]],
    insights=ins["insights"], recs=ins["recommendations"], limits=ins["limitations"], fix=ins["fix"], figures=ins["figures"],
)
(R / "deck_data.json").write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
print("deck_data.json written;", data["dq"])
