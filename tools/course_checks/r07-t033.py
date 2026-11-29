#!/usr/bin/env python3
"""Confirm a deliberate reverse-string mutant is killed by the Bats suite."""
import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.repo_root.resolve()
    exercise = root / "exercises/practice/reverse-string"
    config = json.loads((exercise / ".meta/config.json").read_text())
    roles = config["files"]
    example = exercise / roles["example"][0]
    tests = exercise / roles["test"][0]
    cases = len(re.findall(r"^\s*@test\b", tests.read_text(), re.M))
    if not cases:
        parser.error("zero-test suite")
    with tempfile.TemporaryDirectory(prefix="r07-t033-") as temp:
        isolated = Path(temp) / "reverse-string"
        shutil.copytree(exercise, isolated)
        cfg = json.loads((isolated / ".meta/config.json").read_text())
        stub = isolated / cfg["files"]["solution"][0]
        ref = isolated / cfg["files"]["example"][0]
        shutil.copy2(ref, stub)
        original = subprocess.run([str(root / "bin/validate_one_exercise"), str(isolated)],
                                  cwd=root, text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, check=False)
        if original.returncode:
            raise SystemExit(f"reference failed ({original.returncode}):\n{original.stdout}")

        mutant = isolated / ".meta/mutant.jq"
        mutant.write_text('.value | split("") | join("")\n', encoding="utf-8")
        shutil.copy2(mutant, stub)
        killed = subprocess.run([str(root / "bin/validate_one_exercise"), str(isolated)],
                                cwd=root, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, check=False)
        if killed.returncode == 0:
            raise SystemExit("forward-order mutant unexpectedly passed the suite")

    result = {
        "reference_cases": cases,
        "reference_returncode": original.returncode,
        "mutant": "replace reverse accumulation with unchanged character order",
        "mutant_returncode": killed.returncode,
        "expected": {"robot": "tobor", "ab": "ba"},
        "actual": {"mutant_suite_output": killed.stdout},
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
