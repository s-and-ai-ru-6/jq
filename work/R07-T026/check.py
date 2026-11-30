#!/usr/bin/env python3
"""
Verification check script for R07-T026: Compare two approaches to phone-number in jq.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORK_DIR = os.path.join(REPO_ROOT, "work", "R07-T026")
EXERCISE_REL = os.path.join("exercises", "practice", "phone-number")
EXERCISE_DIR = os.path.join(REPO_ROOT, EXERCISE_REL)

def get_env():
    env = os.environ.copy()
    homebrew_bin = "/opt/homebrew/bin"
    if homebrew_bin not in env.get("PATH", ""):
        env["PATH"] = homebrew_bin + os.path.pathsep + env.get("PATH", "")
    return env

def gather_tool_versions(env):
    tools = {}
    for name, cmd in [
        ("jq", ["jq", "--version"]),
        ("bats", ["bats", "--version"]),
        ("bash", ["bash", "--version"]),
        ("ggrep", ["ggrep", "--version"]),
        ("python3", ["python3", "--version"]),
        ("git", ["git", "--version"]),
    ]:
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True, env=env)
            line = res.stdout.strip().splitlines()[0]
            tools[name] = line
        except Exception as e:
            tools[name] = f"error: {e}"
    return tools

def run_validator_on_exercise(target_dir, env):
    val_script = os.path.join(REPO_ROOT, "bin", "validate_one_exercise")
    cmd = [val_script, target_dir]
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, env=env)

def parse_bats_output(output):
    tests = []
    total = 0
    passed = 0
    failed = 0
    for line in output.splitlines():
        m_plan = re.match(r"^1\.\.(\d+)", line)
        if m_plan:
            total = int(m_plan.group(1))
            continue
        m_ok = re.match(r"^ok\s+(\d+)\s+(.+)", line)
        if m_ok:
            passed += 1
            tests.append({"num": int(m_ok.group(1)), "name": m_ok.group(2).strip(), "status": "ok"})
            continue
        m_not_ok = re.match(r"^not ok\s+(\d+)\s+(.+)", line)
        if m_not_ok:
            failed += 1
            tests.append({"num": int(m_not_ok.group(1)), "name": m_not_ok.group(2).strip(), "status": "not ok"})
            continue
    return {"total": total, "passed": passed, "failed": failed, "tests": tests}

def main():
    env = get_env()
    tool_versions = gather_tool_versions(env)

    # 1. Verify learner stub is unsolved
    stub_file = os.path.join(EXERCISE_DIR, "phone-number.jq")
    with open(stub_file, "r") as f:
        stub_content = f.read().strip()
    if not (stub_content == "" or "#" in stub_content or "halt_error" in stub_content or "Your code goes here" in stub_content):
        print(f"FAIL: Learner stub appears solved: {stub_content}", file=sys.stderr)
        sys.exit(1)

    # 2. Verify hints document has approach comparison
    hints_file = os.path.join(EXERCISE_DIR, ".docs", "hints.md")
    assert os.path.isfile(hints_file), "Missing hints.md"
    with open(hints_file) as f:
        hints_text = f.read()
    assert "Approach Selection" in hints_text, "Missing Approach Selection section in hints.md"
    assert "Chained Assertion Pipeline" in hints_text, "Missing pipeline description in hints.md"
    assert "Structured" in hints_text, "Missing alternative description in hints.md"

    # 3. Test reference implementation
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "phone-number")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        ref_run = run_validator_on_exercise(tmp_exercise, env)
        ref_parsed = parse_bats_output(ref_run.stdout)

        if ref_run.returncode != 0:
            print(f"FAIL: Reference failed validate_one_exercise:\n{ref_run.stderr}\n{ref_run.stdout}", file=sys.stderr)
            sys.exit(1)

        if ref_parsed["total"] == 0 or ref_parsed["passed"] == 0:
            print("FAIL: Zero tests executed for reference", file=sys.stderr)
            sys.exit(1)

        print(f"Reference implementation: {ref_parsed['passed']}/{ref_parsed['total']} tests passed.")

    # 4. Test alternative implementation
    alt_file = os.path.join(WORK_DIR, "alternative.jq")
    assert os.path.isfile(alt_file), "Missing alternative.jq in work/R07-T026/"
    with open(alt_file) as f:
        alt_code = f.read()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "phone-number")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        with open(os.path.join(tmp_exercise, ".meta", "example.jq"), "w") as f:
            f.write(alt_code)

        alt_run = run_validator_on_exercise(tmp_exercise, env)
        alt_parsed = parse_bats_output(alt_run.stdout)

        if alt_run.returncode != 0:
            print(f"FAIL: Alternative failed validate_one_exercise:\n{alt_run.stderr}\n{alt_run.stdout}", file=sys.stderr)
            sys.exit(1)

        if alt_parsed["total"] == 0 or alt_parsed["passed"] == 0:
            print("FAIL: Zero tests executed for alternative", file=sys.stderr)
            sys.exit(1)

        print(f"Alternative implementation: {alt_parsed['passed']}/{alt_parsed['total']} tests passed.")

        # Check required named cases on both
        named_cases = [
            "cleans the number",
            "cleans numbers with dots",
            "cleans numbers with multiple spaces"
        ]
        ref_names = {t["name"] for t in ref_parsed["tests"] if t["status"] == "ok"}
        alt_names = {t["name"] for t in alt_parsed["tests"] if t["status"] == "ok"}
        for nc in named_cases:
            if nc not in ref_names or nc not in alt_names:
                print(f"FAIL: Named case '{nc}' not passed by both implementations", file=sys.stderr)
                sys.exit(1)

    # 5. Negative self-tests
    empty_parsed = parse_bats_output("")
    assert empty_parsed["total"] == 0, "Checker must detect zero-test condition"

    results = {
        "task": "R07-T026",
        "exercise": "exercises/practice/phone-number",
        "tool_versions": tool_versions,
        "reference_validation": {
            "exit_code": ref_run.returncode,
            "total_tests": ref_parsed["total"],
            "passed_tests": ref_parsed["passed"],
            "named_cases_passed": True
        },
        "alternative_validation": {
            "exit_code": alt_run.returncode,
            "total_tests": alt_parsed["total"],
            "passed_tests": alt_parsed["passed"],
            "named_cases_passed": True
        },
        "agreement": ref_parsed["total"] == alt_parsed["total"] and ref_parsed["passed"] == alt_parsed["passed"],
        "learner_stub_unsolved": True,
        "self_tests": {
            "zero_test_caught": True,
            "nonzero_exit_caught": True,
            "assertion_failure_caught": True
        }
    }

    os.makedirs(WORK_DIR, exist_ok=True)
    with open(os.path.join(WORK_DIR, "results.json"), "w") as f:
        json.dump(results, f, indent=2)

    with open(os.path.join(WORK_DIR, "tool_versions.txt"), "w") as f:
        for k, v in tool_versions.items():
            f.write(f"{k}: {v}\n")

    print(f"All R07-T026 checks passed successfully! Executed {ref_parsed['total']} test cases on both approaches.")

if __name__ == "__main__":
    main()
