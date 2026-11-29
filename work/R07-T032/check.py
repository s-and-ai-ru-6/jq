#!/usr/bin/env python3
"""Assignment evidence check for atbash-cipher."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = "atbash-cipher"
EXERCISE = ROOT / "exercises/practice" / SLUG
TOOL = ROOT / "tools/course_checks/r07-t032.py"
OUT = Path(__file__).resolve().parent


def run(command, cwd=ROOT):
    return subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def main():
    config = json.loads((EXERCISE / ".meta/config.json").read_text())
    roles = config["files"]
    paths = [EXERCISE / roles[k][0] for k in ("solution", "test", "example")]
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    source_cases = set(re.findall(r"^\s*@test\s+['\"]([^'\"]+)['\"]",
                                  (EXERCISE / roles["test"][0]).read_text(), re.M))
    assert len(source_cases) > 0, "zero source cases"

    with tempfile.TemporaryDirectory(prefix="r07-t032-") as tmp:
        isolated = Path(tmp) / SLUG
        shutil.copytree(EXERCISE, isolated)
        shutil.copy2(isolated / roles["example"][0], isolated / roles["solution"][0])
        child = run([str(ROOT / "bin/validate_one_exercise"), str(isolated)])
        assert child.returncode == 0, child.stdout
        plan = re.search(r"^1\.\.(\d+)\s*$", child.stdout, re.M)
        count = len(re.findall(r"^(?:ok|not ok) \d+\b", child.stdout, re.M))
        assert plan and int(plan.group(1)) == len(source_cases) == count, child.stdout

    generation = run([sys.executable, str(TOOL), "--repo-root", str(ROOT)])
    assert generation.returncode == 0, generation.stdout
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    assert before == after, "learner or maintained files were modified"
    versions = {}
    for command in (["python3", "--version"], ["jq", "--version"], ["bats", "--version"], ["bash", "--version"]):
        result = run(command)
        versions[command[0]] = result.stdout.splitlines()[0] if result.returncode == 0 else "unavailable"
    report = {
        "exercise": SLUG,
        "inputs": sorted(source_cases),
        "expected": {"reference": "all enabled cases pass", "generation": "two normalized outputs match"},
        "actual": {"validator_returncode": child.returncode, "validator_output": child.stdout,
                   "generator_output": generation.stdout},
        "executed_cases": count,
        "tool_versions": versions,
        "learner_and_source_sha256_before": before,
        "learner_and_source_sha256_after": after,
    }
    (OUT / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"atbash-cipher: {count} cases passed; two normalized generations match")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
