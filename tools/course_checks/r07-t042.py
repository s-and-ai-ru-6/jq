from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[2] / "work/R07-T042/check.py"), run_name="__main__")
