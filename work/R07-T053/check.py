#!/usr/bin/env python3
"""Assignment evidence and mutation-driven regression check for R07-T053 (protein-translation)."""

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
SLUG = "protein-translation"
EXERCISE_REL = Path("exercises/practice") / SLUG
EXERCISE_DIR = ROOT / EXERCISE_REL
WORK_DIR = Path(__file__).resolve().parent
STUB_MARKER = "Remove this line and implement your solution"

ANCHOR_CASES = (
    "Empty RNA sequence results in no proteins",
    "Methionine RNA sequence",
    "Phenylalanine RNA sequence 1",
)
REJECTING_CASE = "Translation stops if STOP codon at beginning of sequence"
REJECTING_UUID = "e30e8505-97ec-4e5f-a73e-5726a1faa1f4"
MUTANT_FROM = 'if . == "STOP" then break $translate'
MUTANT_TO = 'if . == "STOP" then empty'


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


def parse_bats_test_names(bats_path: Path) -> list:
    """Extract @test descriptions in order from test-protein-translation.bats."""
    text = bats_path.read_text(encoding="utf-8")
    names = re.findall(r'^\s*@test\s+"([^"]+)"', text, re.M)
    if not names:
        raise AssertionError(f"No @test cases found in {bats_path}")
    return names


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
        parse_tap_output("1..1\nnot ok 1 Methionine RNA sequence\n", ["Methionine RNA sequence"])
    except AssertionError as exc:
        guards["failing_test_rejected"] = str(exc).splitlines()[0]
    else:
        raise AssertionError("parse_tap_output accepted a failing test")
    return guards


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


def run_jq_case(jq_file: Path, payload: dict) -> list:
    """Run jq -c -f <jq_file> on a JSON payload and return parsed JSON output."""
    res = subprocess.run(
        ["jq", "-c", "-f", str(jq_file)],
        input=json.dumps(payload),
        env=build_tool_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if res.returncode != 0:
        raise AssertionError(f"jq failed on {payload}: {res.stderr.strip()}")
    return json.loads(res.stdout)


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
    """Write human-readable evidence markdown in work/R07-T053/report.md."""
    lines = [
        "# R07-T053 Evidence Report (`protein-translation`)",
        "",
        "## Summary",
        "",
        f"- Exercise: `{report['exercise']}`",
        f"- Executed Bats cases (original reference): **{report['executed_cases']}**",
        f"- Mutant description: `{MUTANT_FROM}` -> `{MUTANT_TO}`",
        f"- Minimal rejecting test: `{REJECTING_CASE}` (`{REJECTING_UUID}`)",
        f"- Mutant validator exit code: `{report['mutant']['validator_returncode']}` (non-zero as expected)",
        f"- Learner stub unsolved in working tree: `{report['learner_stub_unsolved']}`",
        f"- Working tree hashes unchanged before/after: `{report['working_tree_unchanged']}`",
        "",
        "## Original vs. Mutant Comparison",
        "",
        "| Case | Input | Expected | Original | Mutant |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in report["comparisons"]:
        lines.append(
            f"| `{item['description']}` | `{json.dumps(item['input'])}` "
            f"| `{json.dumps(item['expected'])}` | `{json.dumps(item['original'])}` "
            f"| `{json.dumps(item['mutant'])}` |"
        )
    lines.extend(["", "## Tool Versions", ""])
    for tool, version in report["tool_versions"].items():
        lines.append(f"- `{tool}`: `{version}`")
    lines.extend(
        [
            "",
            "## Original Validator Output",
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

    expected_names = parse_bats_test_names(EXERCISE_DIR / test_rel)
    for required in ANCHOR_CASES + (REJECTING_CASE,):
        if required not in expected_names:
            raise AssertionError(f"Required case missing from {test_rel}: {required}")

    before_hashes = hash_tracked_files(file_map)
    guards = run_tap_guard_self_checks()

    # 1. Validate original reference in an isolated temporary copy.
    with tempfile.TemporaryDirectory(prefix="r07-t053-orig-") as tmp:
        tmp_repo = Path(tmp)
        tmp_ex = tmp_repo / EXERCISE_REL
        shutil.copytree(EXERCISE_DIR, tmp_ex)
        tmp_val = tmp_repo / "bin/validate_one_exercise"
        tmp_val.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "bin/validate_one_exercise", tmp_val)
        shutil.copy2(tmp_ex / example_rel, tmp_ex / solution_rel)

        val_proc = run(["bin/validate_one_exercise", str(EXERCISE_REL)], cwd=tmp_repo)
        if val_proc.returncode != 0:
            raise AssertionError(
                f"Original reference failed ({val_proc.returncode}):\n{val_proc.stdout}"
            )
        executed_count = parse_tap_output(val_proc.stdout, expected_names)

    # 2. Validate deliberate mutant in a separate temporary copy and verify rejection.
    with tempfile.TemporaryDirectory(prefix="r07-t053-mut-") as tmp:
        tmp_repo = Path(tmp)
        tmp_ex = tmp_repo / EXERCISE_REL
        shutil.copytree(EXERCISE_DIR, tmp_ex)
        tmp_val = tmp_repo / "bin/validate_one_exercise"
        tmp_val.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "bin/validate_one_exercise", tmp_val)

        orig_src = (tmp_ex / example_rel).read_text(encoding="utf-8")
        if MUTANT_FROM not in orig_src:
            raise AssertionError(f"Mutation target not found in {example_rel}")
        mut_src = orig_src.replace(MUTANT_FROM, MUTANT_TO, 1)
        (tmp_ex / example_rel).write_text(mut_src, encoding="utf-8")
        shutil.copy2(tmp_ex / example_rel, tmp_ex / solution_rel)

        mut_proc = run(["bin/validate_one_exercise", str(EXERCISE_REL)], cwd=tmp_repo)
        if mut_proc.returncode == 0:
            raise AssertionError("Mutant unexpectedly passed bin/validate_one_exercise")
        if f"not ok " not in mut_proc.stdout or REJECTING_CASE not in mut_proc.stdout:
            raise AssertionError(
                f"Mutant did not fail expected rejecting case {REJECTING_CASE}:\n{mut_proc.stdout}"
            )

        # Direct jq comparisons on anchor cases + minimal rejecting case
        probe_cases = [
            ("Empty RNA sequence results in no proteins", {"strand": ""}, []),
            ("Methionine RNA sequence", {"strand": "AUG"}, ["Methionine"]),
            ("Phenylalanine RNA sequence 1", {"strand": "UUU"}, ["Phenylalanine"]),
            (REJECTING_CASE, {"strand": "UAGUGG"}, []),
        ]
        comparisons = []
        for desc, payload, expected in probe_cases:
            orig_out = run_jq_case(EXERCISE_DIR / example_rel, payload)
            mut_out = run_jq_case(tmp_ex / example_rel, payload)
            if orig_out != expected:
                raise AssertionError(f"Original mismatch for {desc}: {orig_out} != {expected}")
            if desc in ANCHOR_CASES and mut_out != expected:
                raise AssertionError(f"Mutant unexpectedly failed anchor {desc}: {mut_out}")
            if desc == REJECTING_CASE and mut_out == expected:
                raise AssertionError(f"Mutant was not rejected on {desc}: {mut_out}")
            comparisons.append(
                {
                    "description": desc,
                    "input": payload,
                    "expected": expected,
                    "original": orig_out,
                    "mutant": mut_out,
                }
            )

    after_hashes = hash_tracked_files(file_map)
    if before_hashes != after_hashes:
        raise AssertionError("Working-tree exercise files changed during check")
    if STUB_MARKER not in (EXERCISE_DIR / solution_rel).read_text(encoding="utf-8"):
        raise AssertionError("Learner stub was modified")

    versions = collect_tool_versions()
    report = {
        "task": "R07-T053",
        "exercise": SLUG,
        "resolved_config_paths": file_map,
        "anchor_cases": list(ANCHOR_CASES),
        "rejecting_case": {"description": REJECTING_CASE, "uuid": REJECTING_UUID},
        "executed_cases": executed_count,
        "learner_stub_unsolved": True,
        "working_tree_unchanged": before_hashes == after_hashes,
        "guards": guards,
        "validation": {
            "command": "bin/validate_one_exercise exercises/practice/protein-translation",
            "returncode": val_proc.returncode,
            "stdout": val_proc.stdout,
        },
        "mutant": {
            "change": f"{MUTANT_FROM} -> {MUTANT_TO}",
            "validator_returncode": mut_proc.returncode,
            "stdout": mut_proc.stdout,
        },
        "comparisons": comparisons,
        "tool_versions": versions,
        "sha256_before": before_hashes,
        "sha256_after": after_hashes,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    write_report(report)
    print(
        f"{SLUG}: {executed_count} Bats cases passed against reference; "
        f"mutant rejected by '{REJECTING_CASE}'"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, FileNotFoundError, RuntimeError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
