#!/usr/bin/env python3
"""Automated verification for R07-T059 (exercises/practice/flower-field)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_REL = Path("exercises/practice/flower-field")
EXERCISE_DIR = REPO_ROOT / EXERCISE_REL
RUNNER_SCRIPT = REPO_ROOT / "tools/course_checks/r07-t059.py"
WORK_DIR = REPO_ROOT / "work/R07-T059"

NAMED_CASES = [
    "no columns",
    "no flowers",
    "garden full of flowers",
]

EXPECTED_STUB = '"Remove this line and implement your solution" | halt_error'


def hash_exercise() -> dict[str, str]:
    hashes: dict[str, str] = {}
    for item in sorted(EXERCISE_DIR.rglob("*")):
        if item.is_file() or item.is_symlink():
            rel = item.relative_to(EXERCISE_DIR).as_posix()
            hashes[rel] = hashlib.sha256(item.read_bytes()).hexdigest()
    return hashes


def list_runner_tempdirs() -> set[str]:
    tmp_root = Path(tempfile.gettempdir())
    return {p.name for p in tmp_root.glob("r07-t059-runner-*")}


def collect_tool_versions() -> dict[str, str]:
    commands = {
        "git": ["git", "--version"],
        "jq": ["jq", "--version"],
        "grep": ["ggrep", "--version"] if shutil.which("ggrep") else ["grep", "--version"],
        "bats": ["bats", "--version"],
        "bash": ["bash", "--version"],
        "python3": ["python3", "--version"],
    }
    versions: dict[str, str] = {}
    for name, cmd in commands.items():
        proc = subprocess.run(cmd, cwd=REPO_ROOT, text=True, capture_output=True, check=False)
        out = (proc.stdout or proc.stderr).strip()
        versions[name] = out.splitlines()[0] if out else f"exit {proc.returncode}"
    return versions


def run_case(
    name: str,
    args: list[str],
    before_tempdirs: set[str],
) -> tuple[subprocess.CompletedProcess[str], dict[str, str], dict[str, str], bool]:
    before_hashes = hash_exercise()
    proc = subprocess.run(
        [sys.executable, str(RUNNER_SCRIPT), *args],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    after_hashes = hash_exercise()
    after_tempdirs = list_runner_tempdirs()
    leaked = bool(after_tempdirs - before_tempdirs)
    if before_hashes != after_hashes:
        raise AssertionError(f"Case {name}: learner exercise hashes changed!")
    if leaked:
        raise AssertionError(f"Case {name}: leaked temporary directories: {after_tempdirs - before_tempdirs}")
    return proc, before_hashes, after_hashes, not leaked


def main() -> int:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    tool_versions = collect_tool_versions()
    baseline_tempdirs = list_runner_tempdirs()
    case_records: list[dict[str, object]] = []

    # Case (a): Real reference
    proc_a, h_before_a, h_after_a, clean_a = run_case(
        "a_real_reference",
        ["--json"],
        baseline_tempdirs,
    )
    if proc_a.returncode != 0:
        raise AssertionError(f"Case (a) failed with exit {proc_a.returncode}:\n{proc_a.stdout}\n{proc_a.stderr}")
    summary_a = json.loads(proc_a.stdout)
    if summary_a["executed"] <= 0 or summary_a["passed"] != summary_a["executed"] or summary_a["failed"] != 0 or summary_a["skipped"] != 0:
        raise AssertionError(f"Case (a) unexpected counts: {summary_a}")
    for cname in NAMED_CASES:
        if cname not in summary_a["passed_names"]:
            raise AssertionError(f"Case (a) missing named case: {cname}")
    case_records.append(
        {
            "case": "a_real_reference",
            "expected": "exit 0, all 12 enabled cases pass including named cases",
            "actual_exit": proc_a.returncode,
            "counts": {k: summary_a[k] for k in ("plan", "executed", "passed", "failed", "skipped")},
            "named_cases_verified": NAMED_CASES,
            "hashes_identical": h_before_a == h_after_a,
            "tempdirs_cleaned": clean_a,
            "passed": True,
        }
    )

    with tempfile.TemporaryDirectory(prefix="r07-t059-inputs-") as tmp_in_str:
        tmp_in = Path(tmp_in_str)

        # Case (b): Deliberately failing reference
        bad_ref = tmp_in / "failing.jq"
        bad_ref.write_text('["deliberate-failure"]\n', encoding="utf-8")
        proc_b, h_before_b, h_after_b, clean_b = run_case(
            "b_failing_reference",
            ["--reference", str(bad_ref), "--json"],
            baseline_tempdirs,
        )
        if proc_b.returncode == 0:
            raise AssertionError("Case (b) unexpectedly exited 0")
        summary_b = json.loads(proc_b.stdout)
        if summary_b["failed"] <= 0:
            raise AssertionError(f"Case (b) did not fail on test assertions: {summary_b}")
        case_records.append(
            {
                "case": "b_failing_reference",
                "input": str(bad_ref),
                "expected": "non-zero exit caused by test assertion failure (failed > 0)",
                "actual_exit": proc_b.returncode,
                "counts": {k: summary_b[k] for k in ("plan", "executed", "passed", "failed", "skipped")},
                "hashes_identical": h_before_b == h_after_b,
                "tempdirs_cleaned": clean_b,
                "passed": True,
            }
        )

        # Case (c): Empty test selection
        proc_c, h_before_c, h_after_c, clean_c = run_case(
            "c_empty_tests",
            ["--empty-tests", "--json"],
            baseline_tempdirs,
        )
        if proc_c.returncode == 0 or "zero-test run" not in proc_c.stderr:
            raise AssertionError(
                f"Case (c) unexpected result: exit={proc_c.returncode}, stderr={proc_c.stderr}"
            )
        summary_c = json.loads(proc_c.stdout)
        case_records.append(
            {
                "case": "c_empty_tests",
                "expected": "non-zero exit with zero-test run message",
                "actual_exit": proc_c.returncode,
                "counts": {k: summary_c[k] for k in ("plan", "executed", "passed", "failed", "skipped")},
                "stderr": proc_c.stderr.strip(),
                "hashes_identical": h_before_c == h_after_c,
                "tempdirs_cleaned": clean_c,
                "passed": True,
            }
        )

        # Case (d): Child process exiting non-zero
        bad_child = tmp_in / "fail_child.sh"
        bad_child.write_text("#!/usr/bin/env bash\necho 'simulated child failure' >&2\nexit 2\n", encoding="utf-8")
        bad_child.chmod(0o755)
        proc_d, h_before_d, h_after_d, clean_d = run_case(
            "d_child_nonzero",
            ["--validate-script", str(bad_child), "--json"],
            baseline_tempdirs,
        )
        if proc_d.returncode != 2:
            raise AssertionError(f"Case (d) expected exit 2, got {proc_d.returncode}")
        case_records.append(
            {
                "case": "d_child_nonzero",
                "expected": "exit 2 propagated from child script",
                "actual_exit": proc_d.returncode,
                "stderr": proc_d.stderr.strip(),
                "hashes_identical": h_before_d == h_after_d,
                "tempdirs_cleaned": clean_d,
                "passed": True,
            }
        )

        # Case (e): Interrupted run (SIGTERM while running)
        slow_child = tmp_in / "slow_child.sh"
        slow_child.write_text("#!/usr/bin/env bash\nsleep 15\n", encoding="utf-8")
        slow_child.chmod(0o755)
        before_hashes_e = hash_exercise()
        child_proc = subprocess.Popen(
            [sys.executable, str(RUNNER_SCRIPT), "--validate-script", str(slow_child)],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(0.6)
        child_proc.send_signal(signal.SIGTERM)
        out_e, err_e = child_proc.communicate(timeout=10)
        after_hashes_e = hash_exercise()
        after_tempdirs_e = list_runner_tempdirs()
        if child_proc.returncode == 0:
            raise AssertionError("Case (e) unexpectedly exited 0 after SIGTERM")
        if before_hashes_e != after_hashes_e:
            raise AssertionError("Case (e) modified learner exercise hashes!")
        if after_tempdirs_e - baseline_tempdirs:
            raise AssertionError(f"Case (e) leaked tempdirs: {after_tempdirs_e - baseline_tempdirs}")
        case_records.append(
            {
                "case": "e_interrupted_sigterm",
                "expected": "non-zero exit, child group stopped, tempdirs cleaned, hashes identical",
                "actual_exit": child_proc.returncode,
                "stderr": err_e.strip(),
                "hashes_identical": before_hashes_e == after_hashes_e,
                "tempdirs_cleaned": True,
                "passed": True,
            }
        )

    # Verify learner stub is still unsolved
    stub_text = (EXERCISE_DIR / "flower-field.jq").read_text(encoding="utf-8").strip()
    if stub_text != EXPECTED_STUB:
        raise AssertionError(f"Learner stub was altered: {stub_text!r}")

    results = {
        "task": "R07-T059",
        "exercise": EXERCISE_REL.as_posix(),
        "tool_versions": tool_versions,
        "learner_stub_unsolved": True,
        "exercise_file_hashes_sha256": h_after_a,
        "cases": case_records,
    }
    (WORK_DIR / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    report_lines = [
        "# R07-T059 Verification Report",
        "",
        "## Tool Versions",
        "",
        *[f"- `{k}`: `{v}`" for k, v in tool_versions.items()],
        "",
        "## Cases (a to e)",
        "",
        *[
            f"- **{c['case']}**: **PASS** (exit `{c['actual_exit']}`, hashes identical: `{c['hashes_identical']}`, tempdirs cleaned: `{c['tempdirs_cleaned']}`)"
            for c in case_records
        ],
        "",
        "## Exercise File SHA-256 Hashes (Unchanged Before & After All Runs)",
        "",
        *[f"- `{path}`: `{digest}`" for path, digest in h_after_a.items()],
        "",
    ]
    (WORK_DIR / "report.md").write_text("\n".join(report_lines), encoding="utf-8")

    print(
        f"ALL CHECKS PASSED: {summary_a['passed']}/{summary_a['executed']} cases passed in real run; "
        "cases (a)-(e) verified with identical SHA-256 hashes and clean tempdirs."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
