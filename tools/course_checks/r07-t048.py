#!/usr/bin/env python3
"""Check that roman-numerals metadata resolves only to files in the exercise."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = Path("exercises/practice/roman-numerals")


def check_files(exercise):
    exercise = Path(exercise).resolve()
    config_path = exercise / ".meta/config.json"
    config = json.loads(config_path.read_text())
    roles = config.get("files")
    if not isinstance(roles, dict):
        raise ValueError("config.files must be an object")
    checked = []
    for role, names in roles.items():
        if not isinstance(names, list):
            raise ValueError(f"files.{role} must be an array")
        for name in names:
            if not isinstance(name, str):
                raise ValueError(f"files.{role} contains a non-string path")
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"files.{role} escapes the exercise: {name}")
            resolved = (exercise / relative).resolve()
            try:
                resolved.relative_to(exercise)
            except ValueError:
                raise ValueError(f"files.{role} escapes the exercise: {name}")
            if not resolved.is_file():
                raise ValueError(f"files.{role} does not exist: {name}")
            checked.append((role, name))
    for required in ("solution", "test", "example"):
        if not roles.get(required):
            raise ValueError(f"files.{required} must declare at least one file")
    return checked


def validate(root=ROOT):
    source = Path(root) / EXERCISE
    checked = check_files(source)
    config = json.loads((source / ".meta/config.json").read_text())
    with tempfile.TemporaryDirectory(prefix="r07-t048-") as tmp:
        copy = Path(tmp) / EXERCISE
        shutil.copytree(source, copy, dirs_exist_ok=True)
        cfg = json.loads((copy / ".meta/config.json").read_text())
        shutil.copyfile(copy / cfg["files"]["example"][0], copy / cfg["files"]["solution"][0])
        result = subprocess.run([str(Path(root) / "bin/validate_one_exercise"), str(copy)],
                                cwd=root, text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError(f"validator failed ({result.returncode})\n{result.stdout}\n{result.stderr}")
        count = re.search(r"^1\.\.([0-9]+)$", result.stdout, re.M)
        if not count or int(count.group(1)) == 0:
            raise AssertionError("reference validation returned zero or no Bats tests")
        return checked, int(count.group(1))


if __name__ == "__main__":
    paths, total = validate()
    print(f"Validated {len(paths)} declared paths and executed {total} Bats cases.")
    print(f"Python: {sys.version.split()[0]}")
    print(subprocess.run(["jq", "--version"], text=True, capture_output=True, check=True).stdout.strip())
