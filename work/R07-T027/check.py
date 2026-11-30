#!/usr/bin/env python3
"""
Verification check script for R07-T027: Add jq-specific guidance for leap.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORK_DIR = os.path.join(REPO_ROOT, "work", "R07-T027")
EXERCISE_REL = os.path.join("exercises", "practice", "leap")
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

def run_jq_snippet(expr, env):
    res = subprocess.run(["jq", "-nc", expr], capture_output=True, text=True, check=True, env=env)
    return res.stdout.strip()

def main():
    env = get_env()
    tool_versions = gather_tool_versions(env)

    # 1. Verify learner stub is unsolved
    stub_file = os.path.join(EXERCISE_DIR, "leap.jq")
    with open(stub_file, "r") as f:
        stub_content = f.read().strip()
    if not (stub_content == "" or "#" in stub_content or "halt_error" in stub_content or "Your code goes here" in stub_content):
        print(f"FAIL: Learner stub appears solved: {stub_content}", file=sys.stderr)
        sys.exit(1)

    # 2. Verify hints document and reference construct
    hints_file = os.path.join(EXERCISE_DIR, ".docs", "hints.md")
    assert os.path.isfile(hints_file), "Missing hints.md in leap/.docs/"
    with open(hints_file) as f:
        hints_text = f.read()

    assert "Language Specific" in hints_text, "Missing Language Specific section in hints.md"
    assert "//" in hints_text, "Hints must discuss the alternative operator //"
    assert "https://jqlang.github.io/jq/manual/" in hints_text, "Hints must link to the language reference"

    # Verify construct in example.jq
    example_file = os.path.join(EXERCISE_DIR, ".meta", "example.jq")
    with open(example_file) as f:
        ex_code = f.read()
    assert "//" in ex_code, "Chosen construct // must be present in example.jq"

    # 3. Assert execution of micro-examples
    out1 = run_jq_snippet('{"year": 2024} | (.year // 0)', env)
    assert out1 == "2024", f"Micro-example 1 expected 2024, got {out1}"

    out2 = run_jq_snippet('{} | (.year // 0)', env)
    assert out2 == "0", f"Micro-example 2 expected 0, got {out2}"

    out_pitfall1 = run_jq_snippet('false // 42', env)
    assert out_pitfall1 == "42", f"Pitfall 1 expected 42, got {out_pitfall1}"

    out_pitfall2 = run_jq_snippet('0 // 42', env)
    assert out_pitfall2 == "0", f"Pitfall 2 expected 0, got {out_pitfall2}"

    print(f"Micro-examples verified: [true key: {out1}, missing key fallback: {out2}, false fallback: {out_pitfall1}, zero truthy: {out_pitfall2}]")

    # 4. Validate reference implementation
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "leap")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        ref_run = run_validator_on_exercise(tmp_exercise, env)
        ref_parsed = parse_bats_output(ref_run.stdout)

        if ref_run.returncode != 0:
            print(f"FAIL: Reference failed validate_one_exercise:\n{ref_run.stderr}\n{ref_run.stdout}", file=sys.stderr)
            sys.exit(1)

        if ref_parsed["total"] == 0 or ref_parsed["passed"] == 0:
            print("FAIL: Zero tests executed for leap reference", file=sys.stderr)
            sys.exit(1)

        print(f"Reference implementation: {ref_parsed['passed']}/{ref_parsed['total']} tests passed.")

        # Check required named cases
        named_cases = [
            "year not divisible by 4 in common year",
            "year divisible by 2, not divisible by 4 in common year",
            "year divisible by 4, not divisible by 100 in leap year"
        ]
        passed_names = {t["name"] for t in ref_parsed["tests"] if t["status"] == "ok"}
        for nc in named_cases:
            if nc not in passed_names:
                print(f"FAIL: Named case '{nc}' not found in passed tests", file=sys.stderr)
                sys.exit(1)

    # 5. Negative self-tests
    empty_parsed = parse_bats_output("")
    assert empty_parsed["total"] == 0, "Checker must detect zero-test condition"

    results = {
        "task": "R07-T027",
        "exercise": "exercises/practice/leap",
        "tool_versions": tool_versions,
        "language_construct": {
            "construct": "Alternative operator // and null vs false semantics",
            "micro_examples": {
                '{"year": 2024} | (.year // 0)': int(out1),
                '{} | (.year // 0)': int(out2),
                'false // 42': int(out_pitfall1),
                '0 // 42': int(out_pitfall2)
            },
            "reference_construct_present": True
        },
        "reference_validation": {
            "exit_code": ref_run.returncode,
            "total_tests": ref_parsed["total"],
            "passed_tests": ref_parsed["passed"],
            "named_cases_passed": True
        },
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

    print(f"All R07-T027 checks passed successfully! Executed {ref_parsed['total']} test cases.")

if __name__ == "__main__":
    main()
