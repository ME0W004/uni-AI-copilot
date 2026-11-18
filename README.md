# University Knowledge Assistant (`university-rag`)
### سامانه دستیار هوشمند دانش و آیین‌نامه‌های دانشگاهی

> Current status (2026-11-15): backend foundation and an explicitly labelled demo are operational. Five educational source versions were approved by the user. Local extraction/OCR is under quality review; no real RAG engine, benchmark scores or pilot readiness are certified. Architecture and capability descriptions below include planned work. Follow tasks/plan.md and tasks/todo.md for execution status.

---

## 1. Project Purpose & Scope

The **University Knowledge Assistant** is an institutional AI assistant designed to provide accurate, evidence-grounded answers to natural-language questions regarding university policies, academic bylaws, curriculum guidelines, administrative forms, and announcements.

### Key Capabilities & Architectural Pillars
- **Primary Language Focus**: Persian (Farsi) with full support for bilingual English/Persian academic terminology and course codes.
- **Strict Evidence Grounding**: Every answer is strictly synthesized from retrieved institutional documents with zero speculative assertions.
- **Traceable Citations**: Every claim provides exact source pointers (Document ID, official title, page number, section heading, and exact supporting excerpt).
- **Graceful Abstention**: When information is absent or ambiguous, the system explicitly declares that documents are not available rather than hallucinating.
- **Provider-Agnostic Clean Architecture**: Modular Monolith design completely decoupled from specific LLMs or vector database engines.

---

## 2. Technology Stack & Key Decisions

| Subsystem | Tool / Technology | Architectural Rationale |
|---|---|---|
| **Platform & Runtime** | Python 3.12+ (Tested on 3.13) | Modern async runtime with strict typing syntax (PEP 695) |
| **Web Framework** | FastAPI + Uvicorn | High-performance asynchronous REST API with native OpenAPI/Swagger |
| **Validation & Config** | Pydantic v2 & `pydantic-settings` | High-speed validation (Rust core) with typed environment management |
| **Package Management** | `uv` (Astral) | Deterministic cross-platform lockfiles via `uv.lock` with sub-second resolution |
| **Vector Database** | Qdrant | Vector DB with high-performance payload filtering (by category, date, and access level) |
| **Lexical Search** | BM25 / SQLite FTS5 | Exact keyword, circular number, and course code matching |
| **Reranking** | Cross-Encoder (e.g., BGE-Reranker-v2-m3) | Deep semantic scoring of top candidate passages |
| **Document Processing** | PyMuPDF (`fitz`) + `python-docx` | Robust extraction for RTL Persian PDFs, Word documents, and tables |
| **Persian Normalization** | Hazm / Parsivar / Custom Rules | ZWNJ (نیم‌فاصله) preservation, Arabic-Persian character standardization |
| **Code Quality & CI** | Ruff, Mypy (strict), Pytest | Enforced static typing, sub-second linting, and automated testing |

---

## 3. Architecture & Subsystems

The system adheres to **Clean Architecture** principles structured as a **Modular Monolith**:

```mermaid
flowchart TB
    subgraph Presentation["Presentation & Delivery"]
        Client["Student / Faculty / University Portal"]
        API["FastAPI REST Layer\n(src/university_rag/api/)"]
    end

    subgraph Core["Application Core"]
        Orchestrator["RAG Query Pipeline Orchestrator"]
        Config["Typed Settings & Logger\n(src/university_rag/core/)"]
    end

    subgraph Domain["Domain Contracts (Clean Core)"]
        Schemas["Pydantic Schemas\n(SourceRecord, DocumentRecord, Citation)"]
        Interfaces["Decoupled Interfaces:\nIVectorStore, ILexicalStore, ILLMProvider"]
    end

    subgraph Subsystems["RAG Processing Subsystems"]
        Ingestion["Ingestion & Normalizer\n(src/university_rag/ingestion/)"]
        Indexing["Vector & BM25 Indexer\n(src/university_rag/indexing/)"]
        Retrieval["Hybrid Retrieval & Reranker\n(src/university_rag/retrieval/)"]
        Generation["Evidence Assembler & Citation Verifier\n(src/university_rag/generation/)"]
    end

    subgraph Storage["Infrastructure & External Engines"]
        Qdrant[("Qdrant Vector DB")]
        LexicalStore[("BM25 / FTS Index")]
        RelationalDB[("SQLite / PostgreSQL")]
        LLMs["LLM Inference Providers\n(Gemini / Ollama / OpenAI)"]
        RawDocs[("Raw Storage\n(knowledge_base/raw/)")]
    end

    Client -->|HTTP POST /api/v1/query| API
    API --> Orchestrator
    Orchestrator --> Config
    Orchestrator --> Schemas
    Orchestrator --> Retrieval
    Orchestrator --> Generation
    Ingestion --> RawDocs
    Ingestion --> Indexing
    Indexing --> Qdrant
    Indexing --> LexicalStore
    Retrieval --> Qdrant
    Retrieval --> LexicalStore
    Generation --> LLMs
```

For complete technical specifications, see:
- 📄 **[Technical Architecture Proposal (FA)](docs/architecture/system-architecture-proposal.md)**
- 📄 [System Architecture Overview (EN)](docs/architecture/overview.md)
- 📄 [Component Architecture & Responsibilities](docs/architecture/components.md)
- 📄 [Data Flow & Lifecycle](docs/architecture/data-flow.md)
- 📄 [Technology Decisions & Rationale](docs/architecture/technology-decisions.md)
- 📄 [Security & Access Control Model](docs/architecture/security-model.md)
- 📄 [ADR 0001: Modular Monolith](docs/architecture/adr/0001-modular-monolith.md)

---

## 4. Current Milestone Status

- [x] **Milestone A — Engineering Foundation & Quality Harness**:
  - FastAPI operational with typed settings and `/health` route.
  - Strict Pydantic domain models (`SourceRecord`, `DocumentRecord`, `Citation`, `HealthResponse`).
  - Strict CI/CD quality gate with Ruff, strict Mypy, and Pytest.
- [x] **Milestone B — Institutional Source Acquisition & Research**:
  - Target institution: **Azarbaijan Shahid Madani University** (`azaruniv.ac.ir`).
  - **43 physical institutional source documents** acquired across all 8 taxonomy categories.
  - **100% cryptographic SHA-256 integrity verification** via `scripts/audit_dataset.py`.
  - Canonical manifest `knowledge_base/manifests/source_manifest.json` conforming to `source-record.schema.json`.
  - Anomaly report `knowledge_base/manifests/missing_sources_report.md` tracking login-protected portals.
- [x] **Comprehensive Architecture Specification & Proposal**:
  - Complete proposal documented in `docs/architecture/system-architecture-proposal.md`.
- [ ] **Milestone C (Next)** — Document Normalization, Ingestion Pipeline & Curated Catalog.
- [ ] **Milestone D** — Chunking Strategy, Embedding Generation & Indexing (Qdrant + BM25).
- [ ] **Milestone E** — Hybrid Retrieval, Reranking & Grounded Answer Generation.
- [ ] **Milestone F** — RAG Benchmark Evaluation & Quality Assurance.

---

## 5. Quickstart & Installation

### Prerequisites
- **Python 3.12+** (tested on Python 3.13)
- **uv** package manager (`pip install uv` or official standalone binary)
- **Git**

### Installation

```powershell
# 1. Clone repository
git clone https://github.com/ME0W004/uni-AI-copilot.git
cd uni-AI-copilot

# 2. Synchronize virtual environment with lockfile
uv sync

# 3. Create local configuration file
Copy-Item .env.example .env

# 4. Verify system environment
uv run python scripts/doctor.py
```

---

## 6. Development & Verification Commands

All quality gates and tests are executed through `uv run`:

```powershell
# 1. Run automated test suite (14 tests)
uv run pytest -v

# 2. Check code formatting
uv run ruff format --check .

# 3. Run linter
uv run ruff check .

# 4. Static type checking (strict mode across all source files)
uv run mypy src tests scripts

# 5. Audit knowledge base and cryptographic SHA-256 digests
uv run python scripts/audit_dataset.py

# 6. Run full verification gate in one command
uv run ruff format --check . ; uv run ruff check . ; uv run mypy src tests scripts ; uv run pytest
```

---

## 7. Running the API Server

```powershell
uv run uvicorn university_rag.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive API documentation:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **Health Check**: `http://localhost:8000/health`

---

## 8. Repository Layout

```text
uni-AI-copilot/
├── .agents/                        # Agent contracts, skills, and scoped rules
│   ├── rules/                      # Architecture, security, and coding standards
│   └── skills/                     # Specialized workflow skills
├── docs/                           # Living technical documentation
│   ├── architecture/               # System architecture and proposals
│   ├── contracts/                  # JSON Schemas and citation specifications
│   ├── development/                # Roadmap, testing strategy, and handoffs
│   ├── evaluation/                 # RAG benchmark plans and metrics
│   └── research/                   # Taxonomy and acquisition protocols
├── knowledge_base/                 # Institutional knowledge repository
│   ├── manifests/                  # Canonical manifests, catalogs, and audit reports
│   └── raw/                        # Quarantined raw source files (git-ignored)
├── scripts/                        # Automation, acquisition, and audit tooling
├── src/university_rag/             # Core application code (Clean Architecture)
│   ├── api/                        # REST controllers and routes
│   ├── core/                       # Settings, logging, and configuration
│   ├── domain/                     # Canonical domain schemas and contracts
│   ├── ingestion/                  # Text extraction and Persian normalizer
│   ├── indexing/                   # Semantic chunking and vector indexer
│   ├── retrieval/                  # Hybrid retrieval and reranking
│   ├── generation/                 # Prompt assembler and citation verifier
│   └── storage/                    # Database and repository adapters
└── tests/                          # Unit and integration test suite
```

---

## 9. License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
