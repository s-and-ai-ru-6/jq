#!/usr/bin/env python3
"""Run one jq exercise's maintained reference in a disposable exercise copy."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Optional
from pathlib import Path


def digest(paths):
    return {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def run_validation(repo_root: Path, slug: str, reference: Optional[Path] = None,
                   empty_selection: bool = False) -> dict:
    repo_root = repo_root.resolve()
    exercise = repo_root / "exercises/practice" / slug
    config_path = exercise / ".meta/config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    roles = config["files"]
    def declared(role):
        values = roles.get(role, [])
        if not isinstance(values, list) or not values:
            raise ValueError(f"config files.{role} is missing")
        path = (exercise / values[0]).resolve()
        if exercise.resolve() not in path.parents:
            raise ValueError(f"config files.{role} escapes the exercise")
        if not path.is_file():
            raise ValueError(f"config files.{role} does not exist: {values[0]}")
        return path

    stub, tests, example = declared("solution"), declared("test"), declared("example")
    tracked = [stub, tests, example]
    before = digest(tracked)
    original_cases = len(re.findall(r"^\s*@test\b", tests.read_text(encoding="utf-8"), re.M))

    try:
        if empty_selection:
            if original_cases == 0:
                raise ValueError("exercise already has zero Bats cases")
            selected_cases = 0
        else:
            selected_cases = original_cases
        if selected_cases == 0:
            raise ValueError("zero-test selection; refusing to report success")

        with tempfile.TemporaryDirectory(prefix=f"course-check-{slug}-") as tmp:
            isolated = Path(tmp) / slug
            shutil.copytree(exercise, isolated)
            isolated_roles = json.loads((isolated / ".meta/config.json").read_text())["files"]
            isolated_stub = isolated / isolated_roles["solution"][0]
            isolated_example = isolated / isolated_roles["example"][0]
            isolated_tests = isolated / isolated_roles["test"][0]
            shutil.copy2(reference or example, isolated_stub)
            if empty_selection:
                isolated_tests.write_text("", encoding="utf-8")
                raise ValueError("zero-test selection; refusing to run an empty suite")
            child = subprocess.run(
                [str(repo_root / "bin/validate_one_exercise"), str(isolated)],
                cwd=repo_root, text=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, check=False,
            )
            if child.returncode != 0:
                raise RuntimeError(f"validator exited {child.returncode}:\n{child.stdout}")
            plan = re.search(r"^1\.\.(\d+)\s*$", child.stdout, re.M)
            results = re.findall(r"^(?:ok|not ok) \d+\b", child.stdout, re.M)
            if not plan or int(plan.group(1)) != selected_cases or len(results) != selected_cases:
                raise RuntimeError(f"could not verify a non-zero TAP count ({selected_cases} expected):\n{child.stdout}")
            actual = child.stdout

        return {"exercise": slug, "executed_cases": selected_cases,
                "returncode": child.returncode, "output": actual}
    finally:
        after = digest(tracked)
        if before != after:
            raise RuntimeError("learner solution, test, or reference file changed during the run")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exercise", nargs="?", default="diamond")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--reference", type=Path, help="use this reference file instead of .meta/example.jq")
    parser.add_argument("--empty-selection", action="store_true", help="exercise the zero-test guard")
    args = parser.parse_args()
    try:
        result = run_validation(args.repo_root, args.exercise,
                                args.reference.resolve() if args.reference else None,
                                args.empty_selection)
    except (OSError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        print(f"course check failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
