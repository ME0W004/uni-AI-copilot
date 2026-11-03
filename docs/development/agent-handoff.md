# Agent Continuity & Session Handoff

> **Living Documentation**: This document must be updated by coding agents at the conclusion of each substantive engineering task. It serves as the primary continuity state for future sessions when chat context is fresh or lost.

---

## 1. Project State Summary

- **Active Phase**: Phase 01 — Engineering Foundation & Agent Configuration
- **Milestone Status**:
  - Milestone A (Engineering Foundation) — **Complete**
  - Milestone B (Knowledge Source Research & Acquisition) — **Complete**
- **Repository Branch**: `main` (Git initialized locally)
- **Primary Language Focus**: Persian (Farsi) institutional RAG system
- **Target University**: دانشگاه شهید مدنی آذربایجان (Azarbaijan Shahid Madani University) — `https://www.azaruniv.ac.ir/`
- **Target Application**: University Knowledge Assistant (`university-rag`)

---

## 2. Implemented Components & Verified Capabilities

1. **Repository & Packaging Baseline**:
   - `pyproject.toml` and `uv.lock` configured for Python 3.12+ (tested on Python 3.13.3).
   - Clean Architecture directory structure (`api/`, `core/`, `domain/`, `ingestion/`, `indexing/`, `retrieval/`, `generation/`, `storage/`, `evaluation/`).
   - `.gitignore` safeguarding secrets, runtime artifacts, and raw uncommitted document binaries while tracking structured manifests and catalogs.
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

4. **Milestone B Research & Acquisition Assets**:
   - **Canonical Manifest**: `knowledge_base/manifests/source_manifest.json` containing 43 verified institutional `SourceRecord`s.
   - **Raw Physical Documents**: 43 distinct source files in `knowledge_base/raw/` across all 8 taxonomy categories (`university`, `education`, `regulations`, `student_affairs`, `research`, `faculties`, `forms`, `announcements`), with extracted `.md` text mirrors for HTML pages.
   - **Cryptographic Digest Verification**: 100% of on-disk assets match their recorded SHA-256 digests.
   - **Research Catalogs**: Independent Markdown catalogs under `knowledge_base/manifests/catalogs/` for each category.
   - **Gap & Anomaly Analysis**: `knowledge_base/manifests/missing_sources_report.json` and human action checklist `missing_sources_report.md` tracking 7 identified institutional anomalies (portal login requirements, inaccessible servers, unhosted charts).
   - **Persistence State**: `knowledge_base/manifests/research_progress.json` and chronological journal `knowledge_base/manifests/research_journal.md`.
   - **Quality Audit & Knowledge Inventory**: `knowledge_base/manifests/dataset_quality_report.md` and `knowledge_base/manifests/knowledge_inventory.md`.
   - **Automation & Audit Scripts**:
     - `scripts/acquire_sources.py`: Polite batch fetcher with SHA-256 calculation and schema validation.
     - `scripts/generate_reports.py`: Generator for catalogs, inventory, and gap reports.
     - `scripts/audit_dataset.py`: Cryptographic hash, physical existence, and schema validator.

5. **System Architecture Specification & Proposal**:
   - Comprehensive technical proposal in `docs/architecture/system-architecture-proposal.md`.
   - Detailed tool selection and evaluation for Qdrant, BM25, Cross-Encoder rerankers, Gemini / local LLMs, and Persian text processors.
   - Complete 9-stage end-to-end query lifecycle with Mermaid sequence and component architecture diagrams.
   - Explicit domain considerations: Persian ZWNJ, prompt injection defenses, access-level filtering, and RAG evaluation benchmarks.

---

## 3. Verified Commands & Evidence

The following commands have been verified and succeed with exit code 0:
```powershell
# 1. Environment diagnostic
uv run python scripts/doctor.py

# 2. Automated test suite (14 passed)
uv run pytest -v

# 3. Linter (Ruff)
uv run ruff check .

# 4. Formatter check (Ruff)
uv run ruff format --check .

# 5. Static type checking (Mypy strict mode across 19 source files)
uv run mypy src tests scripts

# 6. Physical dataset audit & cryptographic integrity check
uv run python scripts/audit_dataset.py
```

---

## 4. Active Constraints & Boundaries

- **NO Speculative or Fabricated Policies**: All 43 acquired documents originate directly from authoritative university servers (`*.azaruniv.ac.ir`).
- **Untrusted Content Isolation**: All downloaded PDFs, Word files, and HTML snapshots are quarantined in `knowledge_base/raw/` and treated as untrusted data.
- **Respect for Access Controls**: Password-protected portals (such as the Sama student portal and dormitory allocation systems) were not bypassed; they are cataloged as `LOGIN_REQUIRED` for human intervention.
- **NO Premature Downstream Implementation**: Chunking, vector embeddings, vector databases, and LLM chatbot pipelines were strictly excluded from this milestone.

---

## 5. Next Development Task: Milestone C (Normalization & Ingestion Preparation)

The repository is now fully prepared for Milestone C:
1. Review `knowledge_base/manifests/missing_sources_report.md` and acquire requested priority materials (Sama user guide, detailed curriculum charts, dorm housing charter).
2. Develop clean, deterministic text extraction and normalization pipelines for raw PDFs, DOCX, and HTML snapshots.
3. Construct validated `DocumentRecord` instances adhering to `docs/contracts/document-record.schema.json`.
4. Implement Persian text sanitization (ZWNJ preservation, character normalization) without altering semantic content.
5. Populate `knowledge_base/curated/` and generate `knowledge_base/manifests/document_manifest.json`.
