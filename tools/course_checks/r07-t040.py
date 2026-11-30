#!/usr/bin/env python3
"""Focused command-line entry point for R07-T040."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[2] / "work/R07-T040/check.py"), run_name="__main__")
