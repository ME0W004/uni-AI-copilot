---
description: Enforce Python style, type hints, Pydantic validation at boundaries, meaningful naming, explicit error handling, and maintainable async code.
trigger: glob
globs:
  - "**/*.py"
---

# Python Engineering Standards

## 1. Type Hints and Strict Typing
- All function and method signatures must include explicit parameter type annotations and return types.
- Disallow dynamic `Any` unless interfacing with arbitrary third-party payloads; narrow types via Pydantic or TypedDict wherever feasible.
- Code must pass `mypy --strict` with zero warnings or errors.

## 2. Pydantic Validation at System Boundaries
- Use Pydantic v2 models for all external input validation, HTTP request/response payloads, configuration settings, and manifest serialization.
- Configure `ConfigDict(extra="forbid")` on domain contracts to reject malformed or unexpected attributes.
- Use `pydantic-settings` with typed environment variables and fallback defaults.

## 3. Explicit Error Handling
- Never use bare `except:` or catch generic `Exception` without re-raising or logging with context.
- Raise specific domain exceptions that map to standardized HTTP error responses at the API boundary.
- Avoid returning `None` to indicate operational failure; use explicit result types or raise designated domain errors.

## 4. Asynchronous Code Best Practices
- Use `async`/`await` consistently across I/O-bound operations (FastAPI endpoints, HTTP calls via `httpx.AsyncClient`, database sessions).
- Never invoke blocking synchronous calls (e.g. `time.sleep`, standard `requests`, heavy synchronous file I/O) inside async paths. Use `anyio.to_thread.run_sync` if synchronous execution is unavoidable.

## 5. Naming Conventions & Code Formatting
- Strictly adhere to PEP 8: `snake_case` for functions/variables, `PascalCase` for classes/models, `UPPER_SNAKE_CASE` for constants.
- Enforce formatting and linting rules strictly via Ruff (`ruff check` and `ruff format`).
- Maximum line length is 100 characters.
