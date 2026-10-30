# Contributing to University Knowledge Assistant

Thank you for your interest in contributing to the **University Knowledge Assistant** project.
This repository serves as the engineering foundation for an institutional RAG system.

---

## 1. Code of Conduct & Scope Boundaries

We maintain strict quality, security, and architectural standards:
- **Phase Discipline**: Only work on tasks defined within the active development milestone (see [Roadmap](docs/development/roadmap.md)). Do not implement premature speculative functionality.
- **Data Integrity**: Never commit fabricated, synthetic, or mock university documents to the knowledge base.
- **Security First**: Never commit real credentials, access tokens, API keys, or private institutional data.

---

## 2. Development Setup

We use Python 3.12+ (tested on Python 3.13) and `uv` for dependency management.

```powershell
# Clone and enter workspace
git clone <repo-url>
cd university-rag

# Install dependencies and sync virtual environment
uv sync

# Configure environment variables
Copy-Item .env.example .env

# Run diagnostic script
uv run python scripts/doctor.py
```

---

## 3. Engineering Protocols

### Branching and Commits
- Branch naming convention: `feat/<name>`, `fix/<name>`, `docs/<name>`, `refactor/<name>`.
- Write clear, imperative commit messages explaining *why* a change was made.
- Keep commits atomic and self-contained.

### Architecture Guidelines
- Follow Clean Architecture: domain models remain independent of framework code.
- Depend on interfaces, not concrete third-party LLM or vector DB providers.
- When making substantial architectural decisions, submit an Architecture Decision Record (ADR) under `docs/architecture/adr/`.

---

## 4. Verification & Quality Gates

Before submitting a Pull Request, all automated quality gates must pass:

```powershell
# 1. Format verification
uv run ruff format --check .

# 2. Linting
uv run ruff check .

# 3. Static type analysis
uv run mypy src tests scripts

# 4. Automated test suite
uv run pytest -v
```

---

## 5. Continuous Integration (CI)

Every commit and pull request triggers our automated CI pipeline (`.github/workflows/ci.yml`), verifying:
- Code formatting via Ruff
- Linting checks via Ruff
- Strict type conformance via mypy
- Complete test suite execution across supported environments
