"""
Load the clean CSVs into the SQLite star schema and run the validation queries (Deliverable D5).

    python sql/load_db.py            # creates data/edunile.db

Uses the standard-library sqlite3 + pandas.to_sql(append) so the DDL constraints (sql/01_schema.sql) are enforced during the load.
For PostgreSQL / SQL Server / MySQL replace the connection with a SQLAlchemy engine:
    from sqlalchemy import create_engine; engine = create_engine("postgresql+psycopg2://user:pw@host/db")
and pass `engine` to DataFrame.to_sql(..., if_exists="append").
"""
import re
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN, DB = ROOT / "data" / "clean", ROOT / "data" / "edunile.db"
LOAD_ORDER = [("dim_date", "dim_date.csv"), ("students", "students.csv"), ("courses", "courses.csv"),
              ("assessment_attempts", "assessment_attempts.csv")]          # dimensions first, fact last (FK order)


def main():
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((ROOT / "sql" / "01_schema.sql").read_text(encoding="utf-8"))

    expected = {}
    for table, fname in LOAD_ORDER:
        df = pd.read_csv(CLEAN / fname)
        df.to_sql(table, con, if_exists="append", index=False, chunksize=20000)
        expected[table] = len(df)
        print(f"loaded {table:22s} {len(df):>7,} rows")
    con.commit()

    # ---- validation 1: row counts equal the clean files
    ok = True
    for table, n in expected.items():
        (db_n,) = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
        flag = "OK " if db_n == n else "FAIL"
        ok &= db_n == n
        print(f"[{flag}] row count {table}: db={db_n:,} csv={n:,}")

    # ---- validation 2: SQLite's own foreign-key check (expected: no rows)
    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    print(f"[{'OK ' if not fk else 'FAIL'}] PRAGMA foreign_key_check -> {len(fk)} violations")
    ok &= not fk

    # ---- validation 3: the queries in 02_load_validate.sql
    text = (ROOT / "sql" / "02_load_validate.sql").read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"(?m)^(?=-- V\d\d )", text) if b.strip().startswith("-- V")]
    for block in blocks:
        label = block.splitlines()[0].replace("--", "").strip()
        stmt = block.rstrip().rstrip(";")
        res = pd.read_sql_query(stmt, con)
        print("\n" + label); print(res.to_string(index=False))
        if label.startswith("V07"):
            ok &= res.empty                                   # no unexpected category values
        elif not label.startswith("V01"):
            ok &= bool((res.select_dtypes("number").to_numpy().ravel() == 0).all())   # all problem counters = 0
    print("\nVALIDATION", "PASSED" if ok else "FAILED")
    con.close()
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
