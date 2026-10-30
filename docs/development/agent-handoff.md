# Agent Continuity & Session Handoff

> **Living Documentation**: This document must be updated by coding agents at the conclusion of each substantive engineering task. It serves as the primary continuity state for future sessions when chat context is fresh or lost.

---

## 1. Project State Summary

- **Active Phase**: Phase 01 — Engineering Foundation & Agent Configuration
- **Milestone Status**: Milestone A (Engineering Foundation) — **Complete**
- **Repository Branch**: `main` (Git initialized locally)
- **Primary Language Focus**: Persian (Farsi) institutional RAG system
- **Target Application**: University Knowledge Assistant (`university-rag`)

---

## 2. Implemented Components & Verified Capabilities

1. **Repository & Packaging Baseline**:
   - `pyproject.toml` and `uv.lock` configured for Python 3.12+ (tested on Python 3.13.3).
   - Clean Architecture directory structure (`api/`, `core/`, `domain/`, `ingestion/`, `indexing/`, `retrieval/`, `generation/`, `storage/`, `evaluation/`).
   - `.gitignore` safeguarding secrets, runtime artifacts, and unapproved raw data.
   - Diagnostic tool `scripts/doctor.py` verifying toolchains and virtual environment.

2. **Core Foundation & API**:
   - `pydantic-settings` configuration in `src/university_rag/core/config.py` loading `.env` with fallback defaults.
   - Structured logging in `src/university_rag/core/logging.py`.
   - FastAPI application factory in `src/university_rag/main.py`.
   - Operational `GET /health` endpoint returning `HealthResponse` without external AI credentials.

3. **Domain Contracts & Schemas**:
   - Pydantic models in `src/university_rag/domain/schemas.py`: `HealthResponse`, `SourceRecord`, `DocumentRecord`, `Citation`, `AccessLevel`, `AcquisitionStatus`.
   - Machine-readable JSON Schemas:
     - `docs/contracts/source-record.schema.json`
     - `docs/contracts/document-record.schema.json`
   - Detailed specification in `docs/contracts/citation-contract.md`.

4. **Agent Governance & Custom Skills**:
   - Root contract `AGENTS.md`.
   - Scoped rules in `.agents/rules/`: `architecture.md`, `python-standards.md`, `security.md`, `data-provenance.md`, `testing.md`.
   - Custom skills in `.agents/skills/`:
     - `source-research/SKILL.md`
     - `dataset-audit/SKILL.md`
     - `rag-evaluation/SKILL.md`
     - `architecture-review/SKILL.md`
     - `task-verification/SKILL.md`

5. **Upstream Skills Assessment**:
   - **skill-creator**: Apache 2.0 license, but engineered specifically for Anthropic Claude CLI (`claude -p`) and subagent tools; not natively applicable to Antigravity without translation.
   - **pdf**: Governed by Anthropic proprietary commercial license strictly forbidding extraction, duplication, or redistribution outside Anthropic services; cannot legally or safely be copied into third-party workspaces.
   - Native Antigravity project skills have been created to cleanly fulfill all workflow requirements.

6. **Automated Testing & CI**:
   - Complete unit and integration test suite in `tests/`.
   - GitHub Actions workflow `.github/workflows/ci.yml`.

---

## 3. Verified Commands & Evidence

The following commands have been verified and succeed with exit code 0:
```powershell
# 1. Environment diagnostic
uv run python scripts/doctor.py

# 2. Automated test suite
uv run pytest -v

# 3. Linter
uv run ruff check .

# 4. Formatter check
uv run ruff format --check .

# 5. Static type checking
uv run mypy src tests scripts
```

---

## 4. Active Constraints & Boundaries

- **NO Live Web Scraping in Phase 01**: Web research on university pages is strictly deferred to Milestone B.
- **NO Fabricated Institutional Policies**: Knowledge base directories remain clean (`.gitkeep` only). Test fixtures use clearly labeled synthetic samples.
- **NO Vendor Lock-in**: All future LLM and vector database integrations must use abstract domain interfaces.

---

## 5. Next Development Task: Milestone B

When the user provides the target university website URL:
1. Review `.agents/skills/source-research/SKILL.md`.
2. Inspect `robots.txt` and domain boundaries.
3. Conduct section-by-section exploration following `docs/research/university-taxonomy.md`.
4. Store original files in `knowledge_base/raw/<category>/`.
5. Populate `knowledge_base/manifests/source_manifest.json` with verified SHA-256 digests.
6. Record missing or protected assets in `knowledge_base/manifests/missing_sources_report.json`.
