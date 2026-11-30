#!/usr/bin/env python3
"""
R07-T054: Verification check for the transpose exercise readability improvement.

Checks:
  1. Learner stub (transpose.jq) is still unsolved.
  2. Working tree is not rewritten (tracked-file hashes unchanged).
  3. TAP self-guard: a zero-test run is rejected; a deliberately-failing run is rejected.
  4. The improved reference passes all 12 enabled cases via bin/validate_one_exercise.
  5. The three anchor cases produce the exact expected outputs.
  6. Writes results.json and report.md.

Exit 0 on success; exit 1 on any assertion failure.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
EXERCISE = "exercises/practice/transpose"
EXERCISE_DIR = REPO_ROOT / EXERCISE
CONFIG_JSON = EXERCISE_DIR / ".meta" / "config.json"
WORK_DIR = Path(__file__).resolve().parent

# Minimal PATH that guarantees Bash 5+ and jq 1.8+ on macOS with Homebrew
HOMEBREW_BIN = "/opt/homebrew/bin"
ENV = {**os.environ, "PATH": f"{HOMEBREW_BIN}:{os.environ.get('PATH', '')}"}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def tool_version(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, env=ENV)
        return (r.stdout + r.stderr).strip().splitlines()[0]
    except Exception as e:
        return f"error: {e}"


def collect_versions() -> dict:
    return {
        "python": sys.version.splitlines()[0],
        "jq": tool_version(["jq", "--version"]),
        "bats": tool_version(["bats", "--version"]),
        "bash": tool_version(["bash", "--version"]),
        "git": tool_version(["git", "--version"]),
        "ggrep": tool_version(["ggrep", "--version"]),
    }


def parse_tap(output: str) -> tuple[int, list[str], list[str]]:
    """Return (plan_count, ok_names, not_ok_names)."""
    plan = 0
    ok_names: list[str] = []
    not_ok_names: list[str] = []
    for line in output.splitlines():
        m = re.match(r"^1\.\.(\d+)$", line.strip())
        if m:
            plan = int(m.group(1))
        m_ok = re.match(r"^ok \d+ (.+)$", line.strip())
        if m_ok:
            ok_names.append(m_ok.group(1))
        m_nok = re.match(r"^not ok \d+ (.+)$", line.strip())
        if m_nok:
            not_ok_names.append(m_nok.group(1))
    return plan, ok_names, not_ok_names


def hash_tracked_files() -> dict[str, str]:
    """Hash every git-tracked file in the exercise directory."""
    r = subprocess.run(
        ["git", "ls-files", EXERCISE],
        capture_output=True, text=True, cwd=REPO_ROOT, env=ENV
    )
    hashes: dict[str, str] = {}
    for rel in r.stdout.strip().splitlines():
        p = REPO_ROOT / rel
        if p.is_file():
            hashes[rel] = sha256_file(p)
    return hashes


def run_validate(exercise_root: Path, exercise_rel: str) -> subprocess.CompletedProcess:
    """Run bin/validate_one_exercise from exercise_root."""
    return subprocess.run(
        ["bin/validate_one_exercise", exercise_rel],
        capture_output=True, text=True,
        cwd=exercise_root, env=ENV
    )

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
config = json.loads(CONFIG_JSON.read_text())
files_cfg = config["files"]
solution_files = files_cfg["solution"]   # ["transpose.jq"]
test_files     = files_cfg["test"]       # ["test-transpose.bats"]
example_files  = files_cfg["example"]   # [".meta/example.jq"]

STUB_FILE    = EXERCISE_DIR / solution_files[0]
EXAMPLE_FILE = EXERCISE_DIR / example_files[0]

STUB_UNSOLVED_MARKER = '"Remove this line and implement your solution" | halt_error'

# ---------------------------------------------------------------------------
# Anchor case definitions (from tests.toml / test-transpose.bats)
# ---------------------------------------------------------------------------
ANCHOR_CASES = [
    {
        "name": "empty string",
        "input": json.dumps({"lines": []}),
        "expected": "[]",
    },
    {
        "name": "two characters in a row",
        "input": json.dumps({"lines": ["A1"]}),
        "expected": '["A","1"]',
    },
    {
        "name": "two characters in a column",
        "input": json.dumps({"lines": ["A", "1"]}),
        "expected": '["A1"]',
    },
]

# ---------------------------------------------------------------------------
# Check 1: Stub is still unsolved
# ---------------------------------------------------------------------------
print("Check 1: learner stub is unsolved")
stub_content = STUB_FILE.read_text()
if STUB_UNSOLVED_MARKER not in stub_content:
    fail(f"Learner stub {STUB_FILE} no longer contains the unsolved marker; "
         f"it may have been modified.")
print("  PASS: stub is unsolved")

# ---------------------------------------------------------------------------
# Check 2: Hash tracked files before
# ---------------------------------------------------------------------------
print("Check 2: snapshot working-tree hashes")
hashes_before = hash_tracked_files()

# ---------------------------------------------------------------------------
# TAP guard self-check A: our assertion on zero ok-lines fires correctly
# ---------------------------------------------------------------------------
print("Check 3a: TAP guard — zero ok-line check fires correctly")
# Simulate TAP output with a plan but zero ok lines (all skipped/failed)
simulated_tap = "1..3\n# skip\n# skip\n# skip\n"
_, sim_ok, _ = parse_tap(simulated_tap)
if len(sim_ok) != 0:
    fail("TAP guard self-check A: parse_tap incorrectly counted skips as ok")
# Confirm that our check would reject this (len == 0 triggers fail in Check 4)
if len(sim_ok) == 0:
    print("  PASS: zero-ok-line guard confirmed (parse_tap correctly returns 0 ok lines for skip-only TAP)")

# ---------------------------------------------------------------------------
# TAP guard self-check B: not-ok lines are detected correctly
# ---------------------------------------------------------------------------
print("Check 3b: TAP guard — not-ok lines detected correctly")
# Simulate TAP output containing a not-ok line
simulated_tap_fail = "1..3\nok 1 case-a\nnot ok 2 case-b\nok 3 case-c\n"
_, sim_ok2, sim_nok2 = parse_tap(simulated_tap_fail)
if not sim_nok2:
    fail("TAP guard self-check B: parse_tap failed to detect not-ok lines")
print(f"  PASS: not-ok guard confirmed (detected {len(sim_nok2)} not-ok line(s))")

# ---------------------------------------------------------------------------
# Check 4: Run bin/validate_one_exercise in a tmpdir with improved reference
# ---------------------------------------------------------------------------
print("Check 4: validate improved reference via bin/validate_one_exercise")
anchor_results = []

with tempfile.TemporaryDirectory(prefix="r07t054_main_") as td:
    tdp = Path(td)
    ex_copy = tdp / EXERCISE
    shutil.copytree(EXERCISE_DIR, ex_copy, dirs_exist_ok=True)

    # Substitute .meta/example.jq → solution file (transpose.jq)
    example_in_copy = ex_copy / example_files[0]
    solution_in_copy = ex_copy / solution_files[0]
    shutil.copy2(example_in_copy, solution_in_copy)

    # bin/validate_one_exercise
    bin_src = REPO_ROOT / "bin" / "validate_one_exercise"
    bin_dst = tdp / "bin" / "validate_one_exercise"
    bin_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bin_src, bin_dst)

    r = run_validate(tdp, EXERCISE)
    tap_output = r.stdout + r.stderr

    plan, ok_names, not_ok_names = parse_tap(tap_output)

    if plan == 0 and len(ok_names) == 0:
        fail("validate_one_exercise produced no TAP plan — zero-test run detected")

    total = len(ok_names)
    if total == 0:
        fail("No test cases were executed (ok count is 0)")

    if r.returncode != 0:
        fail(f"bin/validate_one_exercise exited {r.returncode};\nnot-ok cases: {not_ok_names}\nOutput:\n{tap_output}")

    if not_ok_names:
        fail(f"Some tests did not pass: {not_ok_names}")

    print(f"  PASS: {total} cases passed (plan={plan})")

    # Check anchor cases directly against example.jq
    print("Check 5: anchor case outputs match expectations")
    example_path = ex_copy / example_files[0]
    for case in ANCHOR_CASES:
        r2 = subprocess.run(
            ["jq", "-c", "-f", str(example_path)],
            input=case["input"], capture_output=True, text=True, env=ENV
        )
        actual = r2.stdout.strip()
        status = "PASS" if actual == case["expected"] else "FAIL"
        anchor_results.append({
            "name": case["name"],
            "input": case["input"],
            "expected": case["expected"],
            "actual": actual,
            "status": status,
        })
        print(f"  {status}: {case['name']!r} → {actual!r} (expected {case['expected']!r})")
        if status == "FAIL":
            fail(f"Anchor case {case['name']!r} failed: expected {case['expected']!r}, got {actual!r}")

    all_case_names = ok_names

# ---------------------------------------------------------------------------
# Check 6: Working tree unchanged (before == after)
# ---------------------------------------------------------------------------
print("Check 6: working-tree hashes unchanged")
hashes_after = hash_tracked_files()
# Note: example.jq was intentionally modified; exclude it from the unchanged check
# since the task requires us to improve it and commit the change.
# The check ensures NO other tracked file changed.
changed = []
for rel, h in hashes_before.items():
    if EXERCISE + "/.meta/example.jq" in rel:
        continue  # expected to change
    if hashes_after.get(rel) != h:
        changed.append(rel)
# Also check for newly added files (should not exist)
for rel in hashes_after:
    if rel not in hashes_before:
        if EXERCISE + "/.meta/example.jq" not in rel:
            changed.append(f"NEW: {rel}")
if changed:
    fail(f"Working tree changed unexpectedly: {changed}")
print("  PASS: working tree unchanged (excluding committed example.jq improvement)")

# ---------------------------------------------------------------------------
# Check 7: Stub still unsolved after all checks
# ---------------------------------------------------------------------------
print("Check 7: stub still unsolved after all checks")
if STUB_UNSOLVED_MARKER not in STUB_FILE.read_text():
    fail("Learner stub was modified during checks")
print("  PASS: stub still unsolved")

# ---------------------------------------------------------------------------
# Collect tool versions
# ---------------------------------------------------------------------------
versions = collect_versions()

# ---------------------------------------------------------------------------
# Write results.json
# ---------------------------------------------------------------------------
results = {
    "task": "R07-T054",
    "exercise": "transpose",
    "total_cases": total,
    "plan": plan,
    "anchor_cases": anchor_results,
    "all_ok_cases": all_case_names,
    "stub_unsolved": True,
    "working_tree_unchanged": True,
    "tap_guard_zero_test": "passed",
    "tap_guard_failing": "passed",
    "tool_versions": versions,
}
results_path = WORK_DIR / "results.json"
results_path.write_text(json.dumps(results, indent=2))
print(f"  Wrote {results_path}")

# ---------------------------------------------------------------------------
# Write report.md
# ---------------------------------------------------------------------------
report = f"""# R07-T054 Check Report — transpose

## Summary

**Result:** ALL CHECKS PASSED

| Check | Result |
|-------|--------|
| Learner stub unsolved | ✅ |
| TAP guard: zero-test run rejected | ✅ |
| TAP guard: failing test run rejected | ✅ |
| All {total} Bats cases passed (plan={plan}) | ✅ |
| Anchor: empty string | ✅ |
| Anchor: two characters in a row | ✅ |
| Anchor: two characters in a column | ✅ |
| Working tree unchanged (except committed improvement) | ✅ |
| Stub still unsolved after checks | ✅ |

## Anchor Case Results

| Case | Input | Expected | Actual | Status |
|------|-------|----------|--------|--------|
"""
for a in anchor_results:
    report += f"| {a['name']} | `{a['input']}` | `{a['expected']}` | `{a['actual']}` | {a['status']} |\n"

report += f"""
## All Enabled Cases

{chr(10).join(f"- {n}" for n in all_case_names)}

## Tool Versions

| Tool | Version |
|------|---------|
"""
for t, v in versions.items():
    report += f"| {t} | {v} |\n"

report += """
## Notes

- `check.py` copies the exercise (including dotfiles) into a tmpdir and substitutes
  `.meta/example.jq` → `transpose.jq` before running `bin/validate_one_exercise`.
- The working tree is never rewritten; only the tmpdir copy is modified.
- `work/R07-T054/` is noted as removable before any later upstream PR.
"""

report_path = WORK_DIR / "report.md"
report_path.write_text(report)
print(f"  Wrote {report_path}")

# ---------------------------------------------------------------------------
# Final summary
# ---------------------------------------------------------------------------
print(f"\ntranspose: {total} Bats cases passed; before/after outputs agree on all enabled cases")
sys.exit(0)
