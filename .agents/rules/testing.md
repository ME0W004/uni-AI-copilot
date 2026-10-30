---
description: Enforce meaningful automated testing, isolated test environments, deterministic fixtures, and test verification before completion.
trigger: glob
globs:
  - "tests/**"
  - "**/test_*.py"
---

# Testing Standards & Verification Rules

## 1. Test Isolation & Determinism
- Tests must be completely deterministic and runnable in any environment without external network calls.
- Never make real HTTP calls to external LLM providers, vector databases, or university websites during test runs.
- Use mocks, in-memory fixtures, or fake response handlers for external integrations.

## 2. Test Pyramid & Scope
- **Unit Tests (`tests/unit/`)**: Test pure functions, schema validations, configuration parsing, chunking logic, and prompt assembly. Fast and zero I/O.
- **Integration Tests (`tests/integration/`)**: Test FastAPI endpoint routes via `httpx.AsyncClient` using FastAPI `TestClient`, checking HTTP status codes, headers, and response schemas.
- **Fixtures (`tests/fixtures/`)**: Store test payloads with clear fictional labels (e.g., `sample_source_record.json`). Never store real proprietary documents in test fixtures.

## 3. Evidence Before Assertions
- When completing a task or asserting that code works, you must execute `uv run pytest` and confirm the exit code is 0.
- Never state "tests are passing" or "verified" without presenting actual command output.
- If a test fails, analyze the failure stack trace systematically and fix the root cause before proceeding.
