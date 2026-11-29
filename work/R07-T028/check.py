#!/usr/bin/env python3
"""Assignment evidence check for proverb; never edits learner files."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = "proverb"
EXERCISE = ROOT / "exercises/practice" / SLUG
CHECKER = ROOT / "tools/course_checks/r07-t028.py"
OUT = Path(__file__).resolve().parent


def run(command, cwd=ROOT):
    return subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    config_path = EXERCISE / ".meta/config.json"
    config = json.loads(config_path.read_text())
    roles = config["files"]
    learner_paths = [EXERCISE / roles[k][0] for k in ("solution", "test", "example")]
    before = {str(p.relative_to(ROOT)): sha(p) for p in learner_paths}

    real = run([sys.executable, str(CHECKER), "--config", str(config_path),
                "--exercise-root", str(EXERCISE)])
    assert real.returncode == 0, real.stdout

    fixtures = []
    with tempfile.TemporaryDirectory(prefix="r07-t028-fixtures-") as tmp:
        base = Path(tmp)
        source_cfg = json.loads(config_path.read_text())
        for label, mutation, expected in (
            ("missing-example", lambda d: d["files"].update(example=[".meta/absent.jq"]), "does not exist"),
            ("missing-test", lambda d: d["files"].update(test=["absent.bats"]), "does not exist"),
            ("outside-exercise", lambda d: d["files"].update(solution=["../outside.jq"]), "escapes exercise"),
        ):
            root = base / label
            shutil.copytree(EXERCISE, root, dirs_exist_ok=True)
            data = json.loads(json.dumps(source_cfg))
            mutation(data)
            cfg = root / ".meta/config.json"
            cfg.write_text(json.dumps(data), encoding="utf-8")
            result = run([sys.executable, str(CHECKER), "--config", str(cfg),
                          "--exercise-root", str(root)])
            assert result.returncode != 0 and expected in result.stdout, (label, result.stdout)
            fixtures.append({"name": label, "expected_failure": expected,
                             "returncode": result.returncode, "actual": result.stdout.strip()})

    with tempfile.TemporaryDirectory(prefix="r07-t028-") as tmp:
        isolated = Path(tmp) / SLUG
        shutil.copytree(EXERCISE, isolated)
        stub = isolated / roles["solution"][0]
        example = isolated / roles["example"][0]
        shutil.copy2(example, stub)
        test_file = isolated / roles["test"][0]
        case_count = len(re.findall(r"^\s*@test\b", test_file.read_text(), re.M))
        assert case_count > 0, "zero Bats cases"
        validation = run([str(ROOT / "bin/validate_one_exercise"), str(isolated)])
        assert validation.returncode == 0, validation.stdout
        plan = re.search(r"^1\.\.(\d+)\s*$", validation.stdout, re.M)
        assert plan and int(plan.group(1)) == case_count, validation.stdout
        actual = validation.stdout

    after = {str(p.relative_to(ROOT)): sha(p) for p in learner_paths}
    assert before == after, "learner files changed during the isolated check"
    versions = {}
    for command in (["python3", "--version"], ["jq", "--version"], ["bats", "--version"], ["bash", "--version"]):
        r = run(command)
        versions[command[0]] = r.stdout.splitlines()[0] if r.returncode == 0 else "unavailable"
    result = {
        "exercise": SLUG,
        "declared_paths": roles,
        "invalid_fixtures": fixtures,
        "validation_returncode": 0,
        "executed_cases": case_count,
        "expected": "All enabled proverb cases pass; invalid path fixtures fail for their stated reason.",
        "actual": actual,
        "learner_file_sha256_before": before,
        "learner_file_sha256_after": after,
        "tool_versions": versions,
    }
    OUT.joinpath("results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"proverb: {case_count} cases passed; 3 invalid metadata fixtures rejected")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
