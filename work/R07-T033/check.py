#!/usr/bin/env python3
"""Assignment evidence for reverse-string's mutation diagnostic."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TOOL = ROOT / "tools/course_checks/r07-t033.py"


def run(command):
    return subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def main():
    result = run([sys.executable, str(TOOL), "--repo-root", str(ROOT)])
    assert result.returncode == 0, result.stdout
    report = json.loads(result.stdout)
    assert report["reference_returncode"] == 0
    assert report["mutant_returncode"] != 0
    assert report["expected"] == {"robot": "tobor", "ab": "ba"}
    evidence = {
        "inputs": [{"value": "robot"}, {"value": "ab"}],
        "expected": report["expected"],
        "actual": report["actual"],
        "reference_cases": report["reference_cases"],
        "tool_versions": {
            name: (run([name, "--version"]).stdout.splitlines() or ["unavailable"])[0]
            for name in ("python3", "jq", "bats")
        },
    }
    (OUT / "results.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"reverse-string: reference passed {report['reference_cases']} cases; mutant was rejected")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
