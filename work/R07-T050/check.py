#!/usr/bin/env python3
"""Assignment evidence and isolated validation check for R07-T050 (yacht)."""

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
SLUG = "yacht"
EXERCISE_REL = Path("exercises/practice") / SLUG
EXERCISE_DIR = ROOT / EXERCISE_REL
WORK_DIR = Path(__file__).resolve().parent
STUB_MARKER = "Remove this line and implement your solution"

ANCHOR_CASES = {
    "Yacht": ({"dice": [5, 5, 5, 5, 5], "category": "yacht"}, 50),
    "Not Yacht": ({"dice": [1, 3, 3, 2, 5], "category": "yacht"}, 0),
    "Ones": ({"dice": [1, 1, 1, 3, 5], "category": "ones"}, 3),
}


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
    config = json.loads((resolved_root / ".meta/config.json").read_text(encoding="utf-8"))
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


def parse_bats_cases(bats_path: Path) -> list:
    """Extract @test name, JSON input, and expected integer from test-yacht.bats."""
    text = bats_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"@test\s+'([^']+)'\s*\{.*?"
        r"<<\s*'END_INPUT'\s*\n(.*?)\nEND_INPUT\s*\n.*?"
        r"expected=(\d+)",
        re.S,
    )
    cases = []
    for name, raw_input, raw_expected in pattern.findall(text):
        cases.append(
            {
                "description": name,
                "input": json.loads(raw_input),
                "expected": int(raw_expected),
                "anchor": name in ANCHOR_CASES,
            }
        )
    if not cases:
        raise AssertionError(f"No @test cases parsed from {bats_path}")
    return cases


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
        parse_tap_output("1..1\nnot ok 1 Yacht\n", ["Yacht"])
    except AssertionError as exc:
        guards["failing_test_rejected"] = str(exc).splitlines()[0]
    else:
        raise AssertionError("parse_tap_output accepted a failing test")
    return guards


def verify_hints_doc(hints_path: Path) -> None:
    """Verify .docs/hints.md documents the anchor cases and unspecified boundary."""
    if not hints_path.is_file():
        raise FileNotFoundError(f"Missing hints file: {hints_path}")
    text = hints_path.read_text(encoding="utf-8")
    for token in ("Yacht", "Not Yacht", "Ones", "50", "unspecified"):
        if token not in text:
            raise AssertionError(f"{hints_path} missing expected guidance token: {token}")


def hash_tracked_files(file_map: dict) -> dict:
    """Compute SHA-256 digests of working-tree exercise files."""
    targets = [
        EXERCISE_DIR / file_map["solution"][0],
        EXERCISE_DIR / file_map["test"][0],
        EXERCISE_DIR / file_map["example"][0],
        EXERCISE_DIR / ".meta/tests.toml",
        EXERCISE_DIR / ".docs/instructions.md",
        EXERCISE_DIR / ".docs/hints.md",
    ]
    return {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in targets
    }


def evaluate_reference_cases(example_path: Path, cases: list) -> list:
    """Run jq against .meta/example.jq for each case and assert expected output."""
    results = []
    for case in cases:
        res = subprocess.run(
            ["jq", "-r", "-f", str(example_path)],
            input=json.dumps(case["input"]),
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
        actual = int(res.stdout.strip())
        if actual != case["expected"]:
            raise AssertionError(
                f"Output mismatch for {case['description']}: "
                f"expected {case['expected']}, got {actual}"
            )
        results.append(
            {
                "description": case["description"],
                "anchor": case["anchor"],
                "input": case["input"],
                "expected": case["expected"],
                "actual": actual,
                "passed": True,
            }
        )
    return results


def collect_tool_versions() -> dict:
    """Collect versions of tools used during validation."""
    versions = {}
    commands = {
        "python3": [sys.executable, "--version"],
        "jq": ["jq", "--version"],
        "bats": ["bats", "--version"],
        "bash": ["bash", "--version"],
        "git": ["git", "--version"],
    }
    for name, cmd in commands.items():
        res = run(cmd)
        versions[name] = res.stdout.splitlines()[0] if res.returncode == 0 else "unavailable"

    ggrep_bin = shutil.which("ggrep", path=build_tool_env()["PATH"]) or "grep"
    grep_res = run([ggrep_bin, "--version"])
    versions["gnu_grep"] = grep_res.stdout.splitlines()[0] if grep_res.returncode == 0 else "unavailable"

    configlet_path = ROOT / "bin/configlet"
    if configlet_path.is_file():
        cfg_res = run([str(configlet_path), "--version"])
        versions["configlet"] = cfg_res.stdout.splitlines()[0] if cfg_res.returncode == 0 else "unavailable"
    return versions


def write_report(report: dict) -> None:
    """Write human-readable evidence markdown in work/R07-T050/report.md."""
    lines = [
        "# R07-T050 Evidence Report (`yacht`)",
        "",
        "## Summary",
        "",
        f"- Exercise: `{report['exercise']}`",
        f"- Executed Bats cases via `bin/validate_one_exercise`: **{report['executed_cases']}**",
        f"- Anchor cases verified: {', '.join(f'`{k}`' for k in ANCHOR_CASES)}",
        f"- Learner stub unsolved in working tree: `{report['learner_stub_unsolved']}`",
        f"- Working tree hashes unchanged before/after: `{report['working_tree_unchanged']}`",
        "",
        "## Anchor Case Decision Verification",
        "",
        "| Case | Input | Expected | Actual | Status |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for item in report["case_results"]:
        if item["anchor"]:
            lines.append(
                f"| `{item['description']}` | `{json.dumps(item['input'])}` "
                f"| `{item['expected']}` | `{item['actual']}` | PASS |"
            )

    lines.extend(["", "## All Executed Cases", ""])
    lines.append(f"All {len(report['case_results'])} cases in `test-yacht.bats` passed against `.meta/example.jq`.")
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

    verify_hints_doc(EXERCISE_DIR / ".docs/hints.md")

    cases = parse_bats_cases(EXERCISE_DIR / test_rel)
    by_name = {c["description"]: c for c in cases}
    for name, (expected_input, expected_score) in ANCHOR_CASES.items():
        if name not in by_name:
            raise AssertionError(f"Anchor case missing from {test_rel}: {name}")
        if by_name[name]["input"] != expected_input or by_name[name]["expected"] != expected_score:
            raise AssertionError(f"Anchor case {name} differs from expected contract")

    before_hashes = hash_tracked_files(file_map)
    guards = run_tap_guard_self_checks()

    with tempfile.TemporaryDirectory(prefix="r07-t050-") as tmp:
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
        executed_count = parse_tap_output(
            val_proc.stdout, [c["description"] for c in cases]
        )

    case_results = evaluate_reference_cases(EXERCISE_DIR / example_rel, cases)

    after_hashes = hash_tracked_files(file_map)
    if before_hashes != after_hashes:
        raise AssertionError("Working-tree exercise files changed during check")
    if STUB_MARKER not in (EXERCISE_DIR / solution_rel).read_text(encoding="utf-8"):
        raise AssertionError("Learner stub was modified")

    versions = collect_tool_versions()
    report = {
        "task": "R07-T050",
        "exercise": SLUG,
        "resolved_config_paths": file_map,
        "anchor_cases": list(ANCHOR_CASES.keys()),
        "executed_cases": executed_count,
        "learner_stub_unsolved": True,
        "working_tree_unchanged": before_hashes == after_hashes,
        "guards": guards,
        "validation": {
            "command": "bin/validate_one_exercise exercises/practice/yacht",
            "returncode": val_proc.returncode,
            "stdout": val_proc.stdout,
        },
        "case_results": case_results,
        "tool_versions": versions,
        "sha256_before": before_hashes,
        "sha256_after": after_hashes,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    write_report(report)
    print(f"{SLUG}: {executed_count} Bats cases passed against reference; stub unsolved")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, FileNotFoundError, RuntimeError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
