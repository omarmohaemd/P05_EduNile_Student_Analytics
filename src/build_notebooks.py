"""
Build the two Jupyter notebooks (notebooks/*.ipynb) from the '# %%' percent-format sources in src/, EXECUTING every cell so the
saved notebooks contain their outputs and charts (no Jupyter installation needed).

    python src/build_notebooks.py

Order: 01 notebook (cleaning) -> sql/load_db.py -> sql/run_analysis.py -> 02 notebook (EDA).
You can also open the .ipynb files in Jupyter and use Run All - the notebooks are plain Python cells and give the same results.
"""
import base64
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import traceback
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
NB_DIR = ROOT / "notebooks"


def parse(path):
    """Split a percent-format script into (cell_type, source) tuples."""
    cells, cur_type, cur = [], None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# %%"):
            if cur_type is not None:
                cells.append((cur_type, "\n".join(cur).strip("\n")))
            cur_type = "markdown" if "[markdown]" in line else "code"
            cur = []
        else:
            cur.append(line)
    if cur_type is not None:
        cells.append((cur_type, "\n".join(cur).strip("\n")))
    out = []
    for t, src in cells:
        if t == "markdown":
            src = "\n".join(re.sub(r"^# ?", "", l) for l in src.splitlines())
        if src.strip():
            out.append((t, src))
    return out


def lines(src):
    parts = src.split("\n")
    return [p + "\n" for p in parts[:-1]] + [parts[-1]]


def build(script, notebook):
    ns = {"__name__": "__main__"}
    nb_cells, count = [], 0
    os.chdir(NB_DIR)
    for ctype, src in parse(script):
        if ctype == "markdown":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": lines(src)})
            continue
        count += 1
        buf, outputs = io.StringIO(), []
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(src, f"{script.name}[cell {count}]", "exec"), ns)
        except Exception:
            print(buf.getvalue())
            traceback.print_exc()
            raise SystemExit(f"cell {count} failed in {script.name}")
        text = buf.getvalue()
        if text:
            outputs.append({"output_type": "stream", "name": "stdout", "text": lines(text.rstrip("\n"))})
        for num in plt.get_fignums():
            b = io.BytesIO()
            plt.figure(num).savefig(b, format="png", dpi=90, bbox_inches="tight")
            outputs.append({"output_type": "display_data", "metadata": {},
                            "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        nb_cells.append({"cell_type": "code", "metadata": {}, "execution_count": count, "source": lines(src), "outputs": outputs})
    nb = {"cells": nb_cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python", "version": sys.version.split()[0]}}}
    notebook.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    print(f"built {notebook.relative_to(ROOT)}  ({count} code cells)")


if __name__ == "__main__":
    NB_DIR.mkdir(exist_ok=True)
    build(ROOT / "src" / "01_profiling_cleaning.py", NB_DIR / "01_profiling_cleaning.ipynb")
    subprocess.run([sys.executable, str(ROOT / "sql" / "load_db.py")], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(ROOT / "sql" / "run_analysis.py")], check=True, stdout=subprocess.DEVNULL)
    build(ROOT / "src" / "02_eda_visualisation.py", NB_DIR / "02_eda_visualisation.ipynb")
