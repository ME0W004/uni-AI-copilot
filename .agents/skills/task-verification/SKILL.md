---
name: task-verification
description: >-
  Defines the final verification workflow for coding tasks: automated test execution, static analysis,
  type checking, environment diagnostics, diff reviews, and evidence-based reporting. Use before completing
  any implementation task or submitting changes.
---

# Task Verification & Evidence Protocol

This skill enforces strict evidence-based verification before declaring any engineering task complete.

## 1. Principles of Evidence-Based Verification
- **Never Assume**: Never assume a change works because "it should".
- **Zero Mock Pass Claims**: Never state that a check passed unless the command was run in the current session and produced an exit code of 0.
- **Failures Must Block Completion**: Any failed test, lint error, or type discrepancy blocks task completion until resolved.

## 2. Verification Protocol Sequence

Execute the following commands sequentially and record outputs:

### Step 1: Code Formatting Verification
```powershell
uv run ruff format --check .
```
- If formatting issues exist, inspect affected lines and run `uv run ruff format .` followed by re-verification.

### Step 2: Code Linting
```powershell
uv run ruff check .
```
- Resolve all lint errors. Do not insert broad suppression comments (`# noqa`) without explicit technical justification.

### Step 3: Static Type Analysis
```powershell
uv run mypy src tests scripts
```
- Ensure zero errors under strict mode. Validate that all function signatures and return types are annotated.

### Step 4: Automated Test Execution
```powershell
uv run pytest -v
```
- Confirm that all unit and integration tests pass cleanly. Inspect test execution times and warning logs.

### Step 5: Environment & Doctor Diagnostic
```powershell
uv run python scripts/doctor.py
```
- Ensure the runtime environment, dependencies, and project structure are valid.

### Step 6: Git Working Tree & Diff Review
```powershell
git status
git diff
```
- Verify that only intended files are modified or added. Ensure no cache files, temporary test artifacts, or credentials are untracked.

## 3. Reporting the Verification
Provide a structured summary in the response:
- Exact commands executed.
- Exit codes and summary of stdout.
- Confirmation that no regressions were detected.
