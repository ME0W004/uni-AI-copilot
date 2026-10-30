# University Knowledge Assistant (`university-rag`)

> Production-oriented Retrieval-Augmented Generation (RAG) system for university institutional knowledge, regulations, educational procedures, and student services.

---

## 1. Project Purpose

The **University Knowledge Assistant** is an institutional AI assistant designed to provide accurate, evidence-grounded answers to natural-language questions regarding university policies, curriculum guidelines, administrative forms, and announcements.

### Key Capabilities & Requirements
- **Primary Language**: Persian (Farsi) with support for bilingual / English technical terminology.
- **Strict Evidence Grounding**: Every answer must be traceable to underlying institutional sources via verified citations.
- **Extensible Architecture**: Clean Architecture modular monolith preventing premature vendor lock-in.

---

## 2. Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| **Language** | Python 3.12+ (Tested on 3.13) | Modern asynchronous runtime with strict type hinting |
| **Framework** | FastAPI | High performance async REST framework with native OpenAPI |
| **Data Validation** | Pydantic v2 | High speed schema validation and parsing |
| **Settings** | pydantic-settings | Strictly typed configuration loaded from environment |
| **Package Manager** | uv | Ultra-fast, reliable Python packaging and virtual environments |
| **Code Quality** | Ruff | Lightning-fast linting and code formatting |
| **Type Checking** | mypy | Static type safety and strict null-safety checking |
| **Testing** | pytest & pytest-asyncio | Standardized automated test framework |
| **HTTP Client** | httpx | Modern async HTTP client for integration testing |
| **Future Vector DB** | Qdrant (Planned) | High-performance vector database with payload filtering |
| **Future Embeddings/LLM**| Provider-decoupled | Pluggable interface supporting Gemini, OpenAI, or local models |

---

## 3. Architecture Summary

The project is structured as a **Modular Monolith** adhering to Clean Architecture principles:

```text
university-rag/
├── src/university_rag/
│   ├── main.py          # FastAPI application factory and lifespan hooks
│   ├── api/             # REST controllers, routes, and schemas
│   ├── core/            # Configuration (pydantic-settings) & logging
│   ├── domain/          # Core domain models, metadata contracts, citations
│   ├── ingestion/       # Document extraction & normalization (Planned M-D)
│   ├── indexing/        # Vector & lexical indexing pipelines (Planned M-E)
│   ├── retrieval/       # Hybrid search & reranking interfaces (Planned M-E)
│   ├── generation/      # Evidence context assembler & prompt builder (Planned M-E)
│   ├── storage/         # Storage repository adapters (Planned M-D/E)
│   └── evaluation/      # RAG evaluation metrics & benchmarks (Planned M-F)
```

For detailed architectural diagrams and data flows, see:
- [Architecture Overview](docs/architecture/overview.md)
- [Component Breakdown](docs/architecture/components.md)
- [Data Flow & Acquisition](docs/architecture/data-flow.md)
- [Technology Decisions](docs/architecture/technology-decisions.md)
- [Security Model](docs/architecture/security-model.md)
- [ADR 0001: Modular Monolith](docs/architecture/adr/0001-modular-monolith.md)

---

## 4. Current Implementation Status (Phase 01)

- [x] **Repository Engineering Baseline**: Git repository initialized with strict `.gitignore` and `.python-version`.
- [x] **Packaging & Tooling**: Configured `pyproject.toml` with `uv`, `ruff`, `mypy`, and `pytest`.
- [x] **FastAPI Foundation**: Operational application factory, CORS middleware, and structured logging.
- [x] **Health Check Endpoint**: Verified `GET /health` responding with system status and timestamp without requiring AI credentials.
- [x] **Typed Settings**: Comprehensive configuration model loading `.env` with fallback defaults.
- [x] **Metadata Contracts**: JSON Schemas and Pydantic models for `SourceRecord`, `DocumentRecord`, and `Citation`.
- [x] **Agent System**: Root `AGENTS.md`, modular `.agents/rules/`, and `.agents/skills/`.
- [x] **Diagnostics & CI**: `scripts/doctor.py` environment validator and `.github/workflows/ci.yml`.

> [!IMPORTANT]
> **Scope Boundaries for Phase 01**:
> In accordance with project boundaries, no university web scraping, document chunking, embedding generation, vector databases, or chatbot logic have been implemented during this setup phase. Real university document collection begins in **Milestone B**.

---

## 5. Prerequisites

- **Python**: Version 3.12 or higher (Python 3.13 recommended)
- **uv**: Fast Python package installer (`pip install uv` or official standalone installer)
- **Git**: Installed and available in PATH

---

## 6. Installation & Setup

### Clone and Environment Setup (PowerShell / Windows)

```powershell
# 1. Clone repository (or navigate to workspace)
cd d:\uni-AI-copilot

# 2. Synchronize dependencies and create virtual environment using uv
uv sync

# 3. Create local configuration file from template
Copy-Item .env.example .env

# 4. Verify system dependencies and environment
uv run python scripts/doctor.py
```

### Linux / macOS Alternative

```bash
uv sync
cp .env.example .env
uv run python scripts/doctor.py
```

---

## 7. Running the Application

Start the local development server:

```powershell
uv run uvicorn university_rag.main:app --host 0.0.0.0 --port 8000 --reload
```

Test the health check endpoint:

```powershell
# Using PowerShell
Invoke-RestMethod -Uri http://localhost:8000/health

# Using curl
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "app_name": "University Knowledge Assistant",
  "version": "0.1.0",
  "environment": "development",
  "timestamp": "2026-10-30T09:00:00Z"
}
```

Interactive API documentation is accessible at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## 8. Code Quality & Testing Commands

All quality tools are executed via `uv run` to ensure isolation:

```powershell
# Run automated test suite
uv run pytest -v

# Run code formatting check
uv run ruff format --check .

# Run code linter
uv run ruff check .

# Run static type checker
uv run mypy src tests scripts

# Run full quality gate (format, lint, type check, tests)
uv run ruff format --check . ; uv run ruff check . ; uv run mypy src tests scripts ; uv run pytest
```

---

## 9. Documentation Map

| Area | Document Path | Description |
|---|---|---|
| **Architecture** | [docs/architecture/](docs/architecture/) | High-level system overview, component models, and ADRs |
| **Contracts** | [docs/contracts/](docs/contracts/) | JSON schemas for SourceRecord and DocumentRecord, citation rules |
| **Research** | [docs/research/](docs/research/) | University taxonomy, acquisition methodology, missing info protocol |
| **Development** | [docs/development/](docs/development/) | Roadmap, setup guide, testing strategy, agent handoff notes |
| **Evaluation** | [docs/evaluation/](docs/evaluation/) | Evaluation criteria, RAG Triad, Persian QA evaluation plan |
| **Agent Protocols**| [AGENTS.md](AGENTS.md) | Authoritative operating manual for AI coding assistants |

---

## 10. Next Milestone

- **Milestone B — Agent-Assisted Source Research**:
  Once the university target website URL is designated, the agent will execute the research workflow defined in `.agents/skills/source-research/SKILL.md` to catalog public documentation, build initial `SourceRecord` manifests, and flag missing sources for human curation.
