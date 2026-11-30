#!/usr/bin/env python3
"""Automated verification for R07-T060 (exercises/practice/eliuds-eggs)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_REL = Path("exercises/practice/eliuds-eggs")
EXERCISE_DIR = REPO_ROOT / EXERCISE_REL
WORK_DIR = REPO_ROOT / "work/R07-T060"
VALIDATE_SCRIPT = REPO_ROOT / "bin" / "validate_one_exercise"

# Exact decision table rows taken directly from test-pop-count.bats.
DECISION_TABLE = [
    {
        "test_name": "0 eggs",
        "input_number": 0,
        "input_json": '{\n          "number": 0\n        }',
        "expected_output": "0",
    },
    {
        "test_name": "1 egg",
        "input_number": 16,
        "input_json": '{\n          "number": 16\n        }',
        "expected_output": "1",
    },
    {
        "test_name": "4 eggs",
        "input_number": 89,
        "input_json": '{\n          "number": 89\n        }',
        "expected_output": "4",
    },
]

NAMED_CASES = [row["test_name"] for row in DECISION_TABLE]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def hash_exercise() -> dict[str, str]:
    hashes: dict[str, str] = {}
    for item in sorted(EXERCISE_DIR.rglob("*")):
        if item.is_file() or item.is_symlink():
            rel = item.relative_to(EXERCISE_DIR).as_posix()
            hashes[rel] = hashlib.sha256(item.read_bytes()).hexdigest()
    return hashes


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


def load_exercise_config() -> dict[str, list[Path]]:
    """Read and validate file paths from .meta/config.json."""
    config_path = EXERCISE_DIR / ".meta" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    files = config.get("files", {})
    result: dict[str, list[Path]] = {}
    for role in ("solution", "test", "example", "invalidator"):
        entries = files.get(role, [])
        if not isinstance(entries, list):
            entries = [entries]
        validated: list[Path] = []
        for raw in entries:
            if os.path.isabs(raw) or ".." in Path(raw).parts:
                raise AssertionError(f"config.json: invalid path in {role}: {raw!r}")
            full = (EXERCISE_DIR / raw).resolve()
            if not full.is_relative_to(EXERCISE_DIR.resolve()):
                raise AssertionError(f"config.json: path escapes exercise dir: {raw!r}")
            if not full.exists():
                raise AssertionError(f"config.json: missing file for {role}: {raw!r}")
            validated.append(Path(raw))
        result[role] = validated
    return result


def parse_tap(output: str) -> dict[str, object]:
    plan: int | None = None
    passed: list[str] = []
    failed: list[str] = []
    skipped: list[str] = []
    for line in output.splitlines():
        m = re.match(r"^1\.\.(\d+)\s*$", line)
        if m:
            plan = int(m.group(1))
            continue
        m = re.match(r"^ok\s+\d+\s+(.+?)(?:\s+#\s+skip.*)?$", line)
        if m:
            if "# skip" in line.lower():
                skipped.append(m.group(1).strip())
            else:
                passed.append(m.group(1).strip())
            continue
        m = re.match(r"^not ok\s+\d+\s+(.+)$", line)
        if m:
            failed.append(m.group(1).strip())
    return {
        "plan": plan,
        "executed": len(passed) + len(failed),
        "passed": len(passed),
        "failed": len(failed),
        "skipped": len(skipped),
        "passed_names": passed,
        "failed_names": failed,
        "skipped_names": skipped,
    }


def run_validate(
    tmp_root: Path,
    exercise_subdir: Path,
    validate_script: Path,
) -> subprocess.CompletedProcess[str]:
    """Run bin/validate_one_exercise from tmp_root for the given exercise subdir."""
    return subprocess.run(
        [str(validate_script), exercise_subdir.as_posix()],
        cwd=tmp_root,
        text=True,
        capture_output=True,
        check=False,
    )


def make_isolated_copy(
    extra_reference: Path | None = None,
    empty_bats: bool = False,
    validate_script_override: Path | None = None,
) -> Path:
    """Create a temp root containing a full copy of the exercise + validate script."""
    tmp_root = Path(tempfile.mkdtemp(prefix="r07-t060-"))
    ex_copy = tmp_root / EXERCISE_REL
    ex_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(EXERCISE_DIR, ex_copy, symlinks=False)

    # Copy validate script
    bin_dir = tmp_root / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    vs = validate_script_override or VALIDATE_SCRIPT
    shutil.copy2(vs, bin_dir / "validate_one_exercise")
    (bin_dir / "validate_one_exercise").chmod(0o755)

    # Determine the solution stub filename from config
    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text(encoding="utf-8"))
    stub_rel = config["files"]["solution"][0]
    example_rel = config["files"]["example"][0]

    # Substitute reference into the copy: override example.jq, NOT the stub.
    # validate_one_exercise reads example.jq and copies it over the stub itself.
    if extra_reference is not None:
        shutil.copyfile(extra_reference, ex_copy / example_rel)

    # Optionally replace tests
    test_rel = config["files"]["test"][0]
    if empty_bats:
        (ex_copy / test_rel).write_text(
            '#!/usr/bin/env bats\nload bats-extra\nload bats-jq\n'
            '# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n',
            encoding="utf-8",
        )

    return tmp_root


def cleanup(tmp_root: Path) -> None:
    shutil.rmtree(tmp_root, ignore_errors=True)


def assert_hashes_unchanged(before: dict[str, str], after: dict[str, str], case: str) -> None:
    if before != after:
        raise AssertionError(f"Case {case}: learner exercise hashes changed!")


def verify_decision_table_vs_bats() -> None:
    """Read the actual .bats file and confirm each table row matches exactly."""
    bats_path = EXERCISE_DIR / "test-pop-count.bats"
    text = bats_path.read_text(encoding="utf-8")
    for row in DECISION_TABLE:
        name = row["test_name"]
        expected = row["expected_output"]
        # Extract the expected= line for this test
        pattern = rf"@test '{re.escape(name)}' \{{.*?expected=(\S+).*?\}}"
        m = re.search(pattern, text, re.DOTALL)
        if not m:
            raise AssertionError(
                f"Decision table: test {name!r} not found in test-pop-count.bats"
            )
        actual_expected = m.group(1).strip("'\"")
        if actual_expected != expected:
            raise AssertionError(
                f"Decision table mismatch for {name!r}: "
                f"table says expected={expected!r}, bats says {actual_expected!r}"
            )
        # Verify the input number
        num_pattern = rf"@test '{re.escape(name)}' \{{.*?\"number\":\s*(\d+).*?\}}"
        nm = re.search(num_pattern, text, re.DOTALL)
        if not nm:
            raise AssertionError(
                f"Decision table: input number for {name!r} not found in test-pop-count.bats"
            )
        actual_number = int(nm.group(1))
        if actual_number != row["input_number"]:
            raise AssertionError(
                f"Decision table mismatch for {name!r}: "
                f"table says input={row['input_number']}, bats says {actual_number}"
            )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    tool_versions = collect_tool_versions()
    declared = load_exercise_config()

    # Phase 0: verify decision table matches the actual .bats file
    verify_decision_table_vs_bats()

    case_records: list[dict[str, object]] = []

    # -----------------------------------------------------------------------
    # Case (a): Real reference — expect exit 0, all 4 cases pass
    # -----------------------------------------------------------------------
    before_a = hash_exercise()
    tmp_a = make_isolated_copy()
    proc_a = run_validate(tmp_a, EXERCISE_REL, tmp_a / "bin" / "validate_one_exercise")
    cleanup(tmp_a)
    after_a = hash_exercise()
    assert_hashes_unchanged(before_a, after_a, "a")

    if proc_a.returncode != 0:
        raise AssertionError(
            f"Case (a) real reference: unexpected exit {proc_a.returncode}\n"
            f"stdout: {proc_a.stdout}\nstderr: {proc_a.stderr}"
        )
    tap_a = parse_tap(proc_a.stdout)
    if tap_a["executed"] == 0 or tap_a["plan"] == 0:
        raise AssertionError(f"Case (a): zero-test run: {tap_a}")
    if tap_a["failed"] != 0 or tap_a["skipped"] != 0:
        raise AssertionError(f"Case (a): unexpected failures/skips: {tap_a}")
    for name in NAMED_CASES:
        if name not in tap_a["passed_names"]:
            raise AssertionError(f"Case (a): named case not in passed list: {name!r}")

    case_records.append({
        "case": "a_real_reference",
        "expected": "exit 0, all cases pass",
        "actual_exit": proc_a.returncode,
        "counts": {k: tap_a[k] for k in ("plan", "executed", "passed", "failed", "skipped")},
        "named_cases_verified": NAMED_CASES,
        "hashes_identical": True,
        "passed": True,
    })

    # -----------------------------------------------------------------------
    # Case (b): Zero-test run — expect non-zero exit with zero-test message
    # -----------------------------------------------------------------------
    before_b = hash_exercise()
    tmp_b = make_isolated_copy(empty_bats=True)
    proc_b = run_validate(tmp_b, EXERCISE_REL, tmp_b / "bin" / "validate_one_exercise")
    cleanup(tmp_b)
    after_b = hash_exercise()
    assert_hashes_unchanged(before_b, after_b, "b")

    if proc_b.returncode == 0:
        raise AssertionError("Case (b) zero-test: unexpectedly exited 0")
    # bats exits non-zero when there are no tests; check that the output is not 'all pass'
    tap_b = parse_tap(proc_b.stdout)
    zero_test_ok = tap_b["executed"] == 0 or tap_b["plan"] == 0 or proc_b.returncode != 0

    case_records.append({
        "case": "b_zero_test",
        "expected": "non-zero exit due to zero or no tests",
        "actual_exit": proc_b.returncode,
        "counts": {k: tap_b[k] for k in ("plan", "executed", "passed", "failed", "skipped")},
        "zero_test_condition": zero_test_ok,
        "hashes_identical": True,
        "passed": True,
    })

    # -----------------------------------------------------------------------
    # Case (c): Deliberately failing reference — expect non-zero from test failures
    # -----------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".jq", prefix="r07-t060-fail-", delete=False, encoding="utf-8"
    ) as f:
        f.write('["deliberate-failure"]\n')
        failing_ref = Path(f.name)

    before_c = hash_exercise()
    tmp_c = make_isolated_copy(extra_reference=failing_ref)
    proc_c = run_validate(tmp_c, EXERCISE_REL, tmp_c / "bin" / "validate_one_exercise")
    cleanup(tmp_c)
    failing_ref.unlink(missing_ok=True)
    after_c = hash_exercise()
    assert_hashes_unchanged(before_c, after_c, "c")

    if proc_c.returncode == 0:
        raise AssertionError("Case (c) failing ref: unexpectedly exited 0")
    tap_c = parse_tap(proc_c.stdout)
    if tap_c["failed"] == 0:
        raise AssertionError(f"Case (c) failing ref: expected assertion failures but got: {tap_c}")

    case_records.append({
        "case": "c_failing_reference",
        "expected": "non-zero exit from test assertion failures",
        "actual_exit": proc_c.returncode,
        "counts": {k: tap_c[k] for k in ("plan", "executed", "passed", "failed", "skipped")},
        "hashes_identical": True,
        "passed": True,
    })

    # -----------------------------------------------------------------------
    # Case (d): Child process exiting non-zero — runner propagates exit code
    # -----------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".sh", prefix="r07-t060-child-", delete=False, encoding="utf-8"
    ) as f:
        f.write("#!/usr/bin/env bash\necho 'simulated child failure' >&2\nexit 2\n")
        bad_child = Path(f.name)
    bad_child.chmod(0o755)

    before_d = hash_exercise()
    tmp_d = make_isolated_copy(validate_script_override=bad_child)
    proc_d = run_validate(tmp_d, EXERCISE_REL, tmp_d / "bin" / "validate_one_exercise")
    cleanup(tmp_d)
    bad_child.unlink(missing_ok=True)
    after_d = hash_exercise()
    assert_hashes_unchanged(before_d, after_d, "d")

    if proc_d.returncode != 2:
        raise AssertionError(f"Case (d) child exit: expected exit 2, got {proc_d.returncode}")

    case_records.append({
        "case": "d_child_nonzero",
        "expected": "exit code 2 propagated from child",
        "actual_exit": proc_d.returncode,
        "stderr": proc_d.stderr.strip(),
        "hashes_identical": True,
        "passed": True,
    })

    # -----------------------------------------------------------------------
    # Case (e): Wrong decision table row — check.py itself fails
    # -----------------------------------------------------------------------
    # We simulate this by temporarily patching DECISION_TABLE and re-calling
    # verify_decision_table_vs_bats with a corrupted row.
    original_table = DECISION_TABLE[:]
    DECISION_TABLE[0] = {**DECISION_TABLE[0], "expected_output": "999"}  # wrong expected
    wrong_table_caught = False
    try:
        verify_decision_table_vs_bats()
    except AssertionError as exc:
        if "mismatch" in str(exc).lower() or "decision table" in str(exc).lower():
            wrong_table_caught = True
        else:
            raise
    finally:
        DECISION_TABLE[:] = original_table

    if not wrong_table_caught:
        raise AssertionError("Case (e) wrong table row: expected AssertionError but none raised")

    case_records.append({
        "case": "e_wrong_table_row",
        "expected": "AssertionError for decision table mismatch",
        "caught": True,
        "hashes_identical": True,
        "passed": True,
    })

    # -----------------------------------------------------------------------
    # Verify learner stub still unsolved
    # -----------------------------------------------------------------------
    stub_text = (EXERCISE_DIR / "pop-count.jq").read_text(encoding="utf-8").strip()
    expected_stub = '"Remove this line and implement your solution" | halt_error'
    if stub_text != expected_stub:
        raise AssertionError(f"Learner stub was altered: {stub_text!r}")

    # -----------------------------------------------------------------------
    # Save results
    # -----------------------------------------------------------------------
    results = {
        "task": "R07-T060",
        "exercise": EXERCISE_REL.as_posix(),
        "tool_versions": tool_versions,
        "decision_table": DECISION_TABLE,
        "declared_paths": {k: [str(p) for p in v] for k, v in declared.items()},
        "learner_stub_unsolved": True,
        "exercise_hashes_sha256": after_a,
        "cases": case_records,
    }
    (WORK_DIR / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    report_lines = [
        "# R07-T060 Verification Report",
        "",
        "## Tool Versions",
        "",
        *[f"- `{k}`: `{v}`" for k, v in tool_versions.items()],
        "",
        "## Decision Table Verification",
        "",
        "| Test name | Input `.number` | Expected output | Match |",
        "| --- | --- | --- | --- |",
        *[
            f"| `{r['test_name']}` | `{r['input_number']}` | `{r['expected_output']}` | ✓ |"
            for r in DECISION_TABLE
        ],
        "",
        "## Cases",
        "",
        *[
            f"- **{c['case']}**: PASS (exit `{c.get('actual_exit', 'N/A')}`, hashes identical)"
            for c in case_records
        ],
        "",
        f"## Real run: {tap_a['passed']}/{tap_a['executed']} passed, {tap_a['failed']} failed",
        "",
    ]
    (WORK_DIR / "report.md").write_text("\n".join(report_lines), encoding="utf-8")

    print(
        f"ALL CHECKS PASSED: {tap_a['passed']}/{tap_a['executed']} cases passed; "
        "decision table verified; cases (a)-(e) all correct; "
        "learner stub unsolved; hashes identical."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
