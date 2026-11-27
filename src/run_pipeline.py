"""Run the whole project from the raw files without Jupyter:  python src/run_pipeline.py"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
steps = [("01 profiling + cleaning", ROOT / "src" / "01_profiling_cleaning.py"),
         ("load database + validation", ROOT / "sql" / "load_db.py"),
         ("SQL business analysis", ROOT / "sql" / "run_analysis.py"),
         ("ERD", ROOT / "src" / "make_erd.py"),
         ("02 EDA + insights", ROOT / "src" / "02_eda_visualisation.py")]
for name, script in steps:
    print(f"==> {name}")
    subprocess.run([sys.executable, str(script)], check=True, stdout=subprocess.DEVNULL)
print("Pipeline finished OK")
