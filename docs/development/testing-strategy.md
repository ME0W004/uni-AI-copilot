# Automated Testing Strategy

This document defines the testing methodology, suite structure, fixture conventions, and quality gates for the **University Knowledge Assistant**.

---

## 1. Testing Philosophy

- **Zero Network Reliance**: Automated tests must be 100% deterministic and execute cleanly in an isolated offline environment without reaching out to university servers, vector DBs, or LLM providers.
- **Fast Feedback Loop**: Unit tests should execute within seconds to encourage continuous test-driven iteration.
- **No Fabricated Real Data**: Test fixtures must use clearly labeled synthetic/fictional data (e.g. `DOC-FIXTURE-001`). Never populate test suites with real university student or policy data.

---

## 2. Test Suite Architecture

```text
tests/
├── conftest.py             # Global pytest fixtures (TestClient, Settings overrides)
├── fixtures/               # Sample contract payloads (SourceRecord, DocumentRecord JSON)
│   ├── sample_source_record.json
│   └── sample_document_record.json
├── unit/                   # Fast, isolated tests of domain logic & validation
│   ├── test_config.py      # Pydantic Settings parsing & overrides
│   └── test_schemas.py     # Schema validation, Enums, hash patterns
└── integration/            # HTTP endpoint tests with FastAPI TestClient
    └── test_health.py      # Health check status, JSON structure, lifespan
```

---

## 3. Test Types & Scope

### 3.1. Unit Tests (`tests/unit/`)
- Verify Pydantic domain models reject malformed inputs (invalid SHA-256 strings, missing required fields, illegal access levels).
- Verify configuration defaults and `.env` parsing behavior.
- In Milestone D/E: Verify Persian character normalizer, ZWNJ preservation, and chunking boundaries.

### 3.2. Integration Tests (`tests/integration/`)
- Use `fastapi.testclient.TestClient` and `httpx.AsyncClient`.
- Verify HTTP routes return appropriate HTTP status codes, response headers, and validated response models.
- Ensure `GET /health` functions correctly without external infrastructure.

### 3.3. Contract & Schema Tests
- Verify that sample fixtures in `tests/fixtures/` strictly conform to the JSON Schemas in `docs/contracts/` using `jsonschema.validate`.

---

## 4. Test Execution Commands

```powershell
# Run the complete test suite
uv run pytest -v

# Run only unit tests
uv run pytest tests/unit/

# Run only integration tests
uv run pytest tests/integration/

# Run with test coverage report
uv run pytest --cov=src/university_rag tests/
```

---

## 5. Quality Gate Criteria
A pull request or milestone task is only considered complete when:
1. 100% of automated tests pass without errors.
2. Zero deprecation warnings are introduced.
3. Code passes `ruff check` and `ruff format --check`.
4. Code passes `mypy --strict`.
