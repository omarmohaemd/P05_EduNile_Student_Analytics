"""
Run every block of sql/03_analysis.sql against data/edunile.db and save each result to reports/sql_results/<id>.csv.

    python sql/run_analysis.py
"""
import re
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB, SQL_FILE, OUT = ROOT / "data" / "edunile.db", ROOT / "sql" / "03_analysis.sql", ROOT / "reports" / "sql_results"


def split_blocks(text):
    """Blocks start with '-- BQ-xx | level | question' or '-- KPI-xx | ...'."""
    parts = re.split(r"(?m)^(?=-- (?:BQ|KPI)-\w+ \|)", text)
    blocks = []
    for p in parts:
        m = re.match(r"-- ((?:BQ|KPI)-\w+) \| ([^|]*)\| ([^\n]*)", p)
        if m:
            blocks.append(dict(id=m.group(1), level=m.group(2).strip(), question=m.group(3).strip(), sql=p))
    return blocks


def statements(sql):
    """Split a block into statements on ';' - but never inside a quoted string, and ignoring '--' comments."""
    code = re.sub(r"(?m)^\s*--[^\n]*", "", sql)        # full-line comments
    out, buf, in_str = [], [], False
    for ch in code:
        if ch == "'":
            in_str = not in_str
        if ch == ";" and not in_str:
            stmt = "".join(buf).strip()
            if stmt:
                out.append(stmt)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def run_all(verbose=True):
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    results = {}
    for b in split_blocks(SQL_FILE.read_text(encoding="utf-8")):
        stmts = statements(b["sql"])
        for s in stmts[:-1]:
            con.execute(s)                           # e.g. DROP VIEW / CREATE VIEW
        df = pd.read_sql_query(stmts[-1], con)
        df.to_csv(OUT / f"{b['id']}.csv", index=False)
        results[b["id"]] = df
        if verbose:
            print(f"\n=== {b['id']} | {b['level']} | {b['question']}  ({len(df)} rows)")
            print(df.head(12).to_string(index=False))
    con.commit(); con.close()
    return results


if __name__ == "__main__":
    run_all()
