#!/usr/bin/env python3
"""Assignment evidence and isolated validation check for R07-T052 (spiral-matrix)."""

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
SLUG = "spiral-matrix"
EXERCISE_REL = Path("exercises/practice") / SLUG
EXERCISE_DIR = ROOT / EXERCISE_REL
TOOL_PATH = ROOT / "tools/course_checks/r07-t052.py"
WORK_DIR = Path(__file__).resolve().parent
ANCHOR_CASES = ("empty spiral", "trivial spiral", "spiral of size 2")
STUB_MARKER = "Remove this line and implement your solution"


def build_tool_env() -> dict:
    """Return environment ensuring Homebrew Bash 4+/jq/bats take precedence when present."""
    env = os.environ.copy()
    homebrew_bin = "/opt/homebrew/bin"
    if Path(homebrew_bin).is_dir():
        parts = env.get("PATH", "").split(":") if env.get("PATH") else []
        if parts[:1] != [homebrew_bin]:
            parts = [p for p in parts if p != homebrew_bin]
            env["PATH"] = ":".join([homebrew_bin] + parts)
    return env


def run(cmd: list, cwd: Path = ROOT, env: dict = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env if env is not None else build_tool_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )


def resolve_exercise_files(exercise_dir: Path) -> dict:
    """Resolve solution/test/example/invalidator paths safely from .meta/config.json."""
    resolved_root = exercise_dir.resolve()
    config_path = resolved_root / ".meta/config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    files = config.get("files")
    if not isinstance(files, dict):
        raise ValueError(".meta/config.json missing 'files' object")

    for role in ("solution", "test", "example"):
        entries = files.get(role)
        if not isinstance(entries, list) or not entries:
            raise ValueError(f".meta/config.json missing non-empty files.{role}")

    out = {}
    for role, entries in files.items():
        if not isinstance(entries, list):
            raise ValueError(f"files.{role} must be a list")
        role_paths = []
        for entry in entries:
            rel = Path(entry)
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError(f"files.{role} escapes exercise dir: {entry}")
            target = (resolved_root / rel).resolve()
            target.relative_to(resolved_root)
            if not target.is_file():
                raise FileNotFoundError(f"files.{role} target missing: {target}")
            role_paths.append(entry)
        out[role] = role_paths
    return out


def parse_tap_output(stdout: str, expected_names: list) -> int:
    """Parse TAP test output and fail on zero tests, missing plan, or test failures."""
    plan_match = re.search(r"^1\.\.(\d+)\s*$", stdout, re.M)
    if not plan_match:
        raise AssertionError(f"Missing TAP plan line in validator output:\n{stdout}")
    planned = int(plan_match.group(1))
    if planned <= 0:
        raise AssertionError(f"Zero-test run detected (1..{planned})")

    results = re.findall(r"^(ok|not ok)\s+(\d+)\s+(.+?)\s*$", stdout, re.M)
    if not results:
        raise AssertionError(f"No executed TAP cases found in output:\n{stdout}")
    if len(results) != planned:
        raise AssertionError(
            f"Planned {planned} cases but observed {len(results)} TAP result lines:\n{stdout}"
        )

    failures = [line for line in results if line[0] != "ok"]
    if failures:
        raise AssertionError(f"One or more Bats cases failed: {failures}\n{stdout}")

    executed_names = [name for _, _, name in results]
    if executed_names != expected_names:
        raise AssertionError(
            f"Executed cases {executed_names} do not match expected {expected_names}"
        )
    return len(results)


def run_tap_guard_self_checks() -> dict:
    """Verify TAP parser fails on zero-test runs and failing assertions."""
    guards = {}
    try:
        parse_tap_output("1..0\n", [])
    except AssertionError as exc:
        guards["zero_test_run_rejected"] = str(exc)
    else:
        raise AssertionError("parse_tap_output accepted a zero-test run")

    try:
        parse_tap_output("1..1\nnot ok 1 empty spiral\n", ["empty spiral"])
    except AssertionError as exc:
        guards["failing_test_rejected"] = str(exc).splitlines()[0]
    else:
        raise AssertionError("parse_tap_output accepted a failing test")
    return guards


def hash_tracked_files(file_map: dict) -> dict:
    """Compute SHA-256 digests of exercise solution, test, example, tests.toml, template.j2."""
    targets = [
        EXERCISE_DIR / file_map["solution"][0],
        EXERCISE_DIR / file_map["test"][0],
        EXERCISE_DIR / file_map["example"][0],
        EXERCISE_DIR / ".meta/tests.toml",
        EXERCISE_DIR / ".meta/template.j2",
    ]
    return {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in targets
    }


def evaluate_reference_cases(example_path: Path, cases: list) -> list:
    """Run jq against .meta/example.jq for each canonical case and assert expected output."""
    case_results = []
    for case in cases:
        input_json = json.dumps(case["input"])
        res = subprocess.run(
            ["jq", "-c", "-f", str(example_path)],
            input=input_json,
            env=build_tool_env(),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if res.returncode != 0:
            raise AssertionError(
                f"Reference jq failed on {case['description']}: {res.stderr.strip()}"
            )
        actual_value = json.loads(res.stdout)
        if actual_value != case["expected"]:
            raise AssertionError(
                f"Reference output mismatch for {case['description']}: "
                f"expected {case['expected']}, got {actual_value}"
            )
        case_results.append(
            {
                "uuid": case["uuid"],
                "description": case["description"],
                "anchor": case["description"] in ANCHOR_CASES,
                "input": case["input"],
                "expected": case["expected"],
                "actual": actual_value,
                "passed": True,
            }
        )
    return case_results


def collect_tool_versions(generator_python: str) -> dict:
    """Collect versions of tools used during generation and validation."""
    versions = {}
    commands = {
        "python3_check": [sys.executable, "--version"],
        "python3_generator": [generator_python, "--version"],
        "jq": ["jq", "--version"],
        "bats": ["bats", "--version"],
        "bash": ["bash", "--version"],
        "git": ["git", "--version"],
    }
    for name, cmd in commands.items():
        res = run(cmd)
        versions[name] = res.stdout.splitlines()[0] if res.returncode == 0 else "unavailable"

    jinja_res = run([generator_python, "-c", "import jinja2; print(jinja2.__version__)"])
    versions["jinja2"] = jinja_res.stdout.strip() if jinja_res.returncode == 0 else "unavailable"

    ggrep_bin = shutil.which("ggrep", path=build_tool_env()["PATH"]) or "grep"
    grep_res = run([ggrep_bin, "--version"])
    versions["gnu_grep"] = grep_res.stdout.splitlines()[0] if grep_res.returncode == 0 else "unavailable"

    configlet_path = ROOT / "bin/configlet"
    if configlet_path.is_file():
        cfg_res = run([str(configlet_path), "--version"])
        versions["configlet"] = cfg_res.stdout.splitlines()[0] if cfg_res.returncode == 0 else "unavailable"
    return versions


def write_report(report: dict) -> None:
    """Write human-readable evidence markdown in work/R07-T052/report.md."""
    lines = [
        "# R07-T052 Evidence Report (`spiral-matrix`)",
        "",
        "## Summary",
        "",
        f"- Exercise: `{report['exercise']}`",
        f"- Executed Bats cases via `bin/validate_one_exercise`: **{report['executed_cases']}**",
        f"- Anchor cases verified: {', '.join(f'`{c}`' for c in ANCHOR_CASES)}",
        f"- Learner stub unsolved in working tree: `{report['learner_stub_unsolved']}`",
        f"- Working tree hashes unchanged before/after: `{report['working_tree_unchanged']}`",
        f"- Two fresh test generations match after `# generated on <timestamp>` normalization: `{report['generation']['normalized_two_copies_match']}`",
        f"- Regenerated tests match checked-in `test-spiral-matrix.bats`: `{report['generation']['normalized_matches_checked_in']}`",
        "",
        "## Inputs, Expected vs. Actual Results",
        "",
        "| Case | Anchor | Input | Expected | Actual | Status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for item in report["case_results"]:
        anchor = "yes" if item["anchor"] else "no"
        status = "PASS" if item["passed"] else "FAIL"
        lines.append(
            f"| `{item['description']}` | {anchor} | `{json.dumps(item['input'])}` "
            f"| `{json.dumps(item['expected'])}` | `{json.dumps(item['actual'])}` | {status} |"
        )
    lines.extend(["", "## Tool Versions", ""])
    for tool, version in report["tool_versions"].items():
        lines.append(f"- `{tool}`: `{version}`")
    lines.extend(
        [
            "",
            "## Validator Output",
            "",
            "```text",
            report["validation"]["stdout"].rstrip(),
            "```",
            "",
        ]
    )
    (WORK_DIR / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    file_map = resolve_exercise_files(EXERCISE_DIR)
    solution_rel = file_map["solution"][0]
    test_rel = file_map["test"][0]
    example_rel = file_map["example"][0]

    stub_text = (EXERCISE_DIR / solution_rel).read_text(encoding="utf-8")
    if STUB_MARKER not in stub_text:
        raise AssertionError("Working-tree learner stub is no longer unsolved")

    before_hashes = hash_tracked_files(file_map)
    guards = run_tap_guard_self_checks()

    # Step 1: Run reusable two-copy test-generator reproducibility check.
    gen_proc = run([sys.executable, str(TOOL_PATH), "--repo-root", str(ROOT)])
    if gen_proc.returncode != 0:
        raise AssertionError(f"Generation check failed ({gen_proc.returncode}):\n{gen_proc.stdout}")
    gen_data = json.loads(gen_proc.stdout)
    expected_names = [case["description"] for case in gen_data["cases"]]

    # Step 2: Copy exercise including dotfiles into a temporary workspace,
    # substitute the reference only in that copy, and run bin/validate_one_exercise.
    with tempfile.TemporaryDirectory(prefix="r07-t052-val-") as tmp:
        tmp_repo = Path(tmp)
        tmp_exercise = tmp_repo / EXERCISE_REL
        shutil.copytree(EXERCISE_DIR, tmp_exercise)

        tmp_validator = tmp_repo / "bin/validate_one_exercise"
        tmp_validator.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "bin/validate_one_exercise", tmp_validator)

        shutil.copy2(tmp_exercise / example_rel, tmp_exercise / solution_rel)

        val_proc = run(
            ["bin/validate_one_exercise", str(EXERCISE_REL)],
            cwd=tmp_repo,
        )
        if val_proc.returncode != 0:
            raise AssertionError(
                f"bin/validate_one_exercise failed ({val_proc.returncode}):\n{val_proc.stdout}"
            )
        executed_count = parse_tap_output(val_proc.stdout, expected_names)

    # Step 3: Verify direct jq outputs for all canonical cases against .meta/example.jq.
    case_results = evaluate_reference_cases(EXERCISE_DIR / example_rel, gen_data["cases"])

    # Step 4: Verify working tree was not rewritten and stub remains unsolved.
    after_hashes = hash_tracked_files(file_map)
    if before_hashes != after_hashes:
        raise AssertionError("Working-tree exercise files changed during check")
    if STUB_MARKER not in (EXERCISE_DIR / solution_rel).read_text(encoding="utf-8"):
        raise AssertionError("Learner stub was modified")

    versions = collect_tool_versions(gen_data["generator_python"])
    report = {
        "task": "R07-T052",
        "exercise": SLUG,
        "resolved_config_paths": file_map,
        "anchor_cases": list(ANCHOR_CASES),
        "executed_cases": executed_count,
        "learner_stub_unsolved": True,
        "working_tree_unchanged": before_hashes == after_hashes,
        "guards": guards,
        "validation": {
            "command": "bin/validate_one_exercise exercises/practice/spiral-matrix",
            "returncode": val_proc.returncode,
            "stdout": val_proc.stdout,
        },
        "generation": gen_data,
        "case_results": case_results,
        "tool_versions": versions,
        "sha256_before": before_hashes,
        "sha256_after": after_hashes,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    write_report(report)
    print(
        f"{SLUG}: {executed_count} Bats cases passed; "
        f"two normalized generations match checked-in {test_rel}"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, FileNotFoundError, RuntimeError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
