#!/usr/bin/env python3
"""Assignment evidence check for the isolated diamond runner."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/course_checks/r07-t029.py"
EXERCISE = ROOT / "exercises/practice/diamond"
OUT = Path(__file__).resolve().parent


def run(args):
    return subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def hashes():
    config = json.loads((EXERCISE / ".meta/config.json").read_text())
    return {name: hashlib.sha256((EXERCISE / config["files"][role][0]).read_bytes()).hexdigest()
            for name, role in (("solution", "solution"), ("test", "test"), ("example", "example"))}


def main():
    before = hashes()
    success = run([sys.executable, str(TOOL), "diamond", "--repo-root", str(ROOT)])
    assert success.returncode == 0, success.stdout
    passed = json.loads(success.stdout)
    assert passed["executed_cases"] > 0
    assert passed["returncode"] == 0

    with tempfile.TemporaryDirectory(prefix="r07-t029-") as tmp:
        wrong = Path(tmp) / "wrong.jq"
        wrong.write_text("empty\n", encoding="utf-8")
        mutant = run([sys.executable, str(TOOL), "diamond", "--repo-root", str(ROOT),
                      "--reference", str(wrong)])
        assert mutant.returncode != 0, "deliberately failing reference was accepted"
        empty = run([sys.executable, str(TOOL), "diamond", "--repo-root", str(ROOT),
                    "--empty-selection"])
        assert empty.returncode != 0 and "zero-test" in empty.stdout, empty.stdout

    after = hashes()
    assert before == after, "learner files changed during success or failure checks"
    versions = {}
    for command in (["python3", "--version"], ["jq", "--version"], ["bats", "--version"], ["bash", "--version"]):
        result = run(command)
        versions[command[0]] = result.stdout.splitlines()[0] if result.returncode == 0 else "unavailable"
    report = {
        "exercise": "diamond",
        "expected": {"reference": "pass with non-zero case count", "mutant": "fail",
                     "empty_selection": "fail before validation"},
        "actual": {"reference": passed, "mutant_returncode": mutant.returncode,
                   "mutant_output": mutant.stdout, "empty_returncode": empty.returncode,
                   "empty_output": empty.stdout},
        "learner_sha256_before": before,
        "learner_sha256_after": after,
        "tool_versions": versions,
    }
    (OUT / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"diamond: {passed['executed_cases']} cases passed; mutant and empty selection rejected")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
