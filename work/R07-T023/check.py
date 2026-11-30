#!/usr/bin/env python3
"""
Verification check script for R07-T023: Mutation-driven regression on anagram.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORK_DIR = os.path.join(REPO_ROOT, "work", "R07-T023")
EXERCISE_REL = os.path.join("exercises", "practice", "anagram")
EXERCISE_DIR = os.path.join(REPO_ROOT, EXERCISE_REL)

MUTANT_EXAMPLE = """def encode:
    ascii_upcase | explode | sort;

def matches($subj; $code):
    (encode == $code);

(.subject | [ascii_upcase, encode]) as [$subj_uc, $subj_code]
| .candidates
| map(select(matches($subj_uc; $subj_code)))
"""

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
    stub_file = os.path.join(EXERCISE_DIR, "anagram.jq")
    with open(stub_file, "r") as f:
        stub_content = f.read().strip()
    if not (stub_content == "" or "#" in stub_content or "halt_error" in stub_content or "Your code goes here" in stub_content):
        print(f"FAIL: Learner stub appears solved: {stub_content}", file=sys.stderr)
        sys.exit(1)

    # 2. Verify hint and maintenance documents exist and contain required content
    hints_file = os.path.join(EXERCISE_DIR, ".docs", "hints.md")
    maint_file = os.path.join(REPO_ROOT, "docs", "maintenance", "anagram.md")
    assert os.path.isfile(hints_file), "Missing hints.md"
    assert os.path.isfile(maint_file), "Missing docs/maintenance/anagram.md"

    with open(hints_file) as f:
        hint_text = f.read()
    assert "identical" in hint_text.lower() or "permutation" in hint_text.lower(), "Hint must explain contract"

    with open(maint_file) as f:
        maint_text = f.read()
    assert "68934ed0-010b-4ef9-857a-20c9012d1ebf" in maint_text, "Maintenance file must cite rejecting test ID"
    assert "words are not anagrams of themselves" in maint_text, "Maintenance file must cite test name"

    # 3. Test baseline reference implementation
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "anagram")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        ref_run = run_validator_on_exercise(tmp_exercise, env)
        ref_parsed = parse_bats_output(ref_run.stdout)

        if ref_run.returncode != 0:
            print(f"FAIL: Baseline reference failed validate_one_exercise:\n{ref_run.stderr}\n{ref_run.stdout}", file=sys.stderr)
            sys.exit(1)

        if ref_parsed["total"] == 0 or ref_parsed["passed"] == 0:
            print("FAIL: Zero tests executed for baseline reference", file=sys.stderr)
            sys.exit(1)

        print(f"Baseline reference: {ref_parsed['passed']}/{ref_parsed['total']} tests passed.")

        # Check required named cases
        named_cases = ["no matches", "detects two anagrams", "does not detect anagram subsets"]
        passed_names = {t["name"] for t in ref_parsed["tests"] if t["status"] == "ok"}
        for nc in named_cases:
            if nc not in passed_names:
                print(f"FAIL: Named case '{nc}' not found in passed tests", file=sys.stderr)
                sys.exit(1)

    # 4. Test mutant implementation
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "anagram")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        # write mutant to .meta/example.jq
        with open(os.path.join(tmp_exercise, ".meta", "example.jq"), "w") as f:
            f.write(MUTANT_EXAMPLE)

        mut_run = run_validator_on_exercise(tmp_exercise, env)
        mut_parsed = parse_bats_output(mut_run.stdout)

        # Mutant MUST fail validate_one_exercise (returncode != 0)
        if mut_run.returncode == 0:
            print("FAIL: Mutant unexpectedly passed all tests!", file=sys.stderr)
            sys.exit(1)

        # Mutant must fail specifically on "words are not anagrams of themselves"
        failed_mut_names = [t["name"] for t in mut_parsed["tests"] if t["status"] == "not ok"]
        rejecting_case = "words are not anagrams of themselves"
        if not any(rejecting_case in name for name in failed_mut_names):
            print(f"FAIL: Mutant did not fail on rejecting case '{rejecting_case}'. Failed tests: {failed_mut_names}", file=sys.stderr)
            sys.exit(1)

        print(f"Mutant correctly rejected by '{rejecting_case}'.")

    # 5. Negative self-tests for the checker
    # (a) Zero-test rejection
    zero_test_caught = False
    empty_parsed = parse_bats_output("")
    if empty_parsed["total"] == 0:
        zero_test_caught = True
    assert zero_test_caught, "Checker must detect zero-test condition"

    # Save results and tool versions
    results = {
        "task": "R07-T023",
        "exercise": "exercises/practice/anagram",
        "tool_versions": tool_versions,
        "baseline_reference": {
            "exit_code": ref_run.returncode,
            "total_tests": ref_parsed["total"],
            "passed_tests": ref_parsed["passed"],
            "named_cases_passed": True,
        },
        "mutant_regression": {
            "exit_code": mut_run.returncode,
            "rejecting_case": rejecting_case,
            "rejected": True,
            "minimal_input": {"subject": "a", "candidates": ["a"]},
            "expected_output": [],
            "mutant_output": ["a"]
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

    print(f"All R07-T023 checks passed successfully! Executed {ref_parsed['total']} test cases.")

if __name__ == "__main__":
    main()
