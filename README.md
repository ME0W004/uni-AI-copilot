# University Knowledge Assistant (`university-rag`)

**An evidence-grounded, Persian-first Retrieval-Augmented Generation (RAG) system for university regulations, academic calendars, administrative procedures, and institutional notices.**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-Async%20REST%20%2B%20SSE-009688?logo=fastapi&logoColor=white)](src/university_rag/main.py)
[![React 19](https://img.shields.io/badge/Frontend-React%2019%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black)](frontend/package.json)
[![Qdrant](https://img.shields.io/badge/Vector%20Store-Qdrant-DC244C)](src/university_rag/storage/qdrant.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](pyproject.toml)

---

## Overview

**University Knowledge Assistant** (`university-rag`) is a production-oriented, Clean Architecture RAG application built for **Azarbaijan Shahid Madani University** (`azaruniv.ac.ir`). It answers student and faculty questions in **Persian (Farsi)**—including mixed Persian/English academic terms and dates—strictly grounded in SHA-256-verified public institutional documents.

Rather than relying on unverified LLM memory or fragile demo stubs, every response passes through a 5-stage orchestration pipeline with pre-computed hybrid retrieval, cross-encoder reranking, a pre-LLM abstention gate, resilient multi-model LLM routing, and strict server-side citation verification before any answer is streamed to the user.

---

## Application & End-to-End Test Showcase

All screenshots below were captured from a live local deployment (`uvicorn` + React 19 UI + `2,467`-chunk BM25/Qdrant index) and verified against real runtime test scenarios:

<p align="center">
  <img src="docs/assets/screenshots/02-grounded-answer.png" alt="Live grounded Persian RAG answer with clickable inline citations" width="840" />
  <br />
  <sub><strong>Live Grounded RAG Answer (Desktop · Light Mode)</strong> — End-to-end hybrid retrieval, cross-encoder reranking, and OpenRouter generation producing a <code>پاسخ مستند</code> response with clickable inline <code>[۱]</code>/<code>[۲]</code> citation chips, user feedback controls, and collapsible source cards.</sub>
</p>

<table>
  <tr>
    <td width="50%" valign="top">
      <p align="center"><strong>1. Welcome & Prompt Discovery (Light Mode)</strong></p>
      <img src="docs/assets/screenshots/01-landing-light.png" alt="RTL landing screen in Light Mode" width="100%" />
      <p>Clean Persian RTL landing view (<code>1440×900</code>) with conversation sidebar, curated institutional prompt cards, category filter pills, and PII/policy privacy notice.</p>
    </td>
    <td width="50%" valign="top">
      <p align="center"><strong>2. Verbatim Source Inspection Drawer</strong></p>
      <img src="docs/assets/screenshots/03-citation-drawer.png" alt="Citation drawer with verbatim university excerpt" width="100%" />
      <p>Clicking any inline chip or source card opens <code>جزئیات منبع</code> with page metadata, trust badge (<code>متن بازبینی‌شده</code>), exact quoted excerpt, and original university URL.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p align="center"><strong>3. Searchable University Sources Catalog</strong></p>
      <img src="docs/assets/screenshots/04-document-library.png" alt="43-document searchable university library modal" width="100%" />
      <p>Interactive <code>فهرست منابع دانشگاه (۴۳ سند)</code> modal supporting live Persian keyword/ID search, category filtering across all 8 domains, format/chunk badges, and source links.</p>
    </td>
    <td width="50%" valign="top">
      <p align="center"><strong>4. Dark Mode & Pre-LLM Abstention Test</strong></p>
      <img src="docs/assets/screenshots/05-dark-mode-abstention.png" alt="Dark mode out-of-scope abstention test" width="100%" />
      <p>Dark theme demonstrating real out-of-scope rejection: querying an unindexed policy (auto-purchase loans) triggers immediate pre-LLM abstention (<code>شواهد کافی یافت نشد</code>) with zero hallucinations.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p align="center"><strong>5. Graceful LLM Fallback Test</strong></p>
      <img src="docs/assets/screenshots/06-degraded-fallback.png" alt="Degraded evidence-only fallback when upstream LLM is rate-limited" width="100%" />
      <p>When upstream free-tier LLMs return 429/timeout after exhausting the fallback chain, the orchestrator degrades cleanly to <code>شواهد بازیابی‌شده</code> with the top 5 ranked institutional passages.</p>
    </td>
    <td width="50%" valign="top">
      <p align="center"><strong>6. Responsive Mobile RTL Layout (390×844)</strong></p>
      <p align="center">
        <img src="docs/assets/screenshots/07-mobile-view.png" alt="Responsive 390x844 mobile RTL interface" width="210" />
      </p>
      <p>Mobile-first RTL layout with collapsible navigation drawer, horizontally scrollable category chips, stacked prompt cards, and non-clipping touch composer controls.</p>
    </td>
  </tr>
</table>

---

## Key Engineering Features

- **5-Stage Async RAG Orchestrator** (`src/university_rag/orchestrator/`):
  1. **Query Normalization & Multi-Turn Rewrite**: Preserves Persian ZWNJ (half-spaces), standardizes Arabic/Persian character variants, unifies Persian/Arabic/ASCII digits for search, and rewrites follow-up questions using recent conversation turns.
  2. **Pre-Filtered Hybrid Retrieval**: Combines a startup-loaded inverted **BM25** index with persistent on-disk **Qdrant** dense cosine search (`minishlab/potion-multilingual-128M`) using weighted Reciprocal Rank Fusion (`lexical_weight=1.35`, `dense_weight=0.75`), applying metadata/category filters prior to ranking.
  3. **Cross-Encoder Reranking & Abstention Gate**: Scores top candidates with **`BAAI/bge-reranker-v2-m3-int8`** (sigmoid-calibrated to `[0, 1]`). Out-of-scope queries falling below `MIN_RELEVANCE_SCORE` trigger immediate abstention (`insufficient_evidence`) without wasting LLM quota.
  4. **Resilient OpenRouter Fallback Chain**: Routes across a configurable ordered list of `:free` models (`LLM_MODELS`), automatically failing over on HTTP `429`/`503`/timeouts/malformed JSON while enforcing a zero-cost `LLM_MAX_PRICE=0.0` guardrail (removable via `.env` when upgrading to a paid API tier). When all upstream LLMs are unavailable, the API degrades gracefully to `degraded_evidence_only` with verified passages instead of failing opaquely.
  5. **Server-Owned Citation Verification**: Rejects fabricated citation IDs, malformed schemas, and prompt-injection attempts before emitting SSE tokens; every `[1]`, `[2]` reference maps deterministically to corpus-owned metadata, page numbers, section headings, and source URLs.
- **Persian-First Ingestion & Quality Gating** (`src/university_rag/ingestion/`, `src/university_rag/indexing/`):
  - Processes PDF (`PyMuPDF` + cached local `Tesseract` `fas+eng` OCR), DOCX (`python-docx`), and HTML (`BeautifulSoup4`) sources while preserving manually verified transcriptions (`DOC-EDU-001`, `DOC-EDU-004`).
  - Uses structure-aware Persian chunking (`section_heading` tracking for `فصل`/`بخش`/`ماده`/`تبصره`/`بند`, ~800-char target, 150-char overlap, exact character offsets) and per-page quality scoring that quarantines blank or unreadable pages individually.
  - Exposes transparent `quality_tier` badges (`verified`, `native`, `ocr_auto`).
- **Clean Production React 19 UI** (`frontend/`):
  - Persian RTL interface with SSE streaming (`POST /api/v1/query/stream`) and abort/stop control, clickable inline `[1]`/`[2]` citation chips, slide-over `CitationDrawer`, searchable **University Sources** library modal (`GET /api/v1/documents`), category filter strip, `localStorage` session persistence, dark/light theme, and response feedback (`POST /api/v1/feedback`).
- **Single-Container Deployment Ready**:
  - Multi-stage `Dockerfile`, `docker-compose.yml`, and `liara.json` configured for persistent storage under `/app/data` (Qdrant on-disk, pre-built BM25, SQLite WAL, and cached ONNX models).

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Presentation Layer (React 19 + TypeScript + Vite + Tailwind RTL)"]
        UI["Chat Interface + SSE Streaming + Category Filter"]
        DocsUI["Document Library Modal"]
        CiteUI["Citation Drawer + Feedback"]
        LocalHist[("Browser localStorage\n(Conversation History)")]
    end

    subgraph API["API Layer (FastAPI + Rate Limiter + CORS + Lifespan)"]
        QRoute["POST /api/v1/query\nPOST /api/v1/query/stream (SSE)"]
        DRoute["GET /api/v1/documents"]
        FRoute["POST /api/v1/feedback"]
        HRoute["GET /health & GET /ready"]
    end

    subgraph Orchestrator["Application Core (RAGOrchestrator)"]
        QP["1. Query Processor\n(Persian Norm + Multi-Turn Rewrite)"]
        HR["2. Weighted Hybrid Retriever\n(Pre-filtered BM25 + Qdrant RRF)"]
        RR["3. Cross-Encoder Reranker\n(bge-reranker-v2-m3-int8 + Abstention Gate)"]
        LR["4. Resilient LLM Router\n(OpenRouter Fallback Chain + Max-Price Guard)"]
        CV["5. Citation Verifier\n(Server-Owned IDs + Graceful Degradation)"]
    end

    subgraph Storage["Persistent Storage (DATA_STORAGE_DIR /app/data)"]
        Qdrant[("Qdrant On-Disk\n(Vectors + Payload Filters)")]
        BM25Store[("Inverted BM25 Index\n(Loaded Once at Startup)")]
        SQLite[("SQLite WAL\n(Documents, Telemetry, Feedback)")]
    end

    subgraph Offline["Offline / CLI Pipeline"]
        Ingest["Ingestion + SHA-256 OCR Cache\n(43 Public Docs: PDF/DOCX/HTML)"]
        Chunker["Structure-Aware Persian Chunker\n(Section Headings + 150-char Overlap)"]
        Indexer["CorpusIndexer\n(scripts/build_index.py)"]
    end

    UI <--> LocalHist
    UI -->|JSON / SSE| QRoute
    DocsUI --> DRoute
    CiteUI --> FRoute
    QRoute --> Orchestrator
    QP --> HR --> RR --> LR --> CV
    HR --> Qdrant
    HR --> BM25Store
    DRoute --> SQLite
    FRoute --> SQLite
    CV --> SQLite
    Ingest --> Chunker --> Indexer
    Indexer --> Qdrant
    Indexer --> BM25Store
    Indexer --> SQLite
```

---

## Corpus & Benchmark Results

### Indexed Knowledge Base (`scripts/build_index.py --ocr`)
All 43 public source files in `knowledge_base/manifests/source_manifest.json` pass cryptographic SHA-256 verification (`scripts/audit_dataset.py`). After per-page quality gating:
- **Documents Indexed**: `41 / 43` readable public documents (`DOC-UNI-002` and `DOC-FORM-005` are quarantined due to low readable text) across 8 institutional categories (`university`, `education`, `regulations`, `student_affairs`, `research`, `faculties`, `forms`, `announcements`).
- **Pages & Chunks**: `726` readable pages indexed (`31` blank/low-text pages quarantined individually) producing **`2,467` structured chunks** stored in BM25, Qdrant, and SQLite.

### Retrieval & Abstention Evaluation (`docs/evaluation/production-eval-v2.md`)
Evaluated on the 50-question Persian benchmark (`37` answerable + `13` out-of-scope) in `knowledge_base/manifests/evaluation_benchmark_v1.json` (`k=20`, sigmoid-calibrated reranker):

| Retrieval Mode | MRR@10 | Hit@3 | Hit@5 | Hit@10 | OOS Rejected (`0.15` gate) |
|---|---:|---:|---:|---:|---:|
| `bm25` (structured chunks) | `0.7719` | `0.8649` | `0.9730` | `1.0000` | — |
| `bm25_rerank` (`bge-reranker-v2-m3-int8`) | **`0.8613`** | **`0.9730`** | **`1.0000`** | **`1.0000`** | **100% (`13/13`)** |
| `hybrid_no_rerank` (`potion-128M` + RRF) | `0.7156` | `0.8919` | `0.9459` | `0.9730` | — |
| `hybrid_rerank` (`potion-128M` + `bge-reranker-v2-m3-int8`) | **`0.8440`** | **`0.9459`** | **`0.9730`** | **`1.0000`** | **100% (`13/13`)** |

After CPU latency profiling and live query verification (`RETRIEVAL_CANDIDATE_K=10`, weighted RRF `1.35/0.75`), the operational abstention threshold is calibrated to `MIN_RELEVANCE_SCORE=0.08`.

> **Evaluation Scope Note**: Retrieval metrics, pre-LLM out-of-scope rejection, and live end-to-end API/SSE smoke checks (including live OpenRouter generation via `particle-ai/particle-1:free`) are verified. Large-scale independent human/LLM faithfulness scoring across all 41 documents remains an ongoing evaluation milestone.

---

## Technology Stack

| Subsystem | Technology / Model | Role |
|---|---|---|
| **Backend Framework** | Python 3.12+ (tested on 3.13), FastAPI, Uvicorn | Async REST API, SSE streaming, lifespan resource management |
| **Validation & Config** | Pydantic v2, `pydantic-settings` | Strict domain contracts & typed environment configuration |
| **Vector Database** | Qdrant (`qdrant-client`) | On-disk persistent vector search (or remote `QDRANT_URL`) with pre-filtering |
| **Lexical Search** | Custom Pre-computed Inverted BM25 | Sub-2ms exact keyword, circular, and date matching |
| **Embeddings** | FastEmbed ONNX (`minishlab/potion-multilingual-128M`, 256-dim) | CPU-friendly multilingual embeddings (plus optional OpenAI-compatible API adapter) |
| **Cross-Encoder Reranker** | FastEmbed ONNX (`BAAI/bge-reranker-v2-m3-int8`) | Multilingual reranking & sigmoid-calibrated abstention gating |
| **Relational Storage** | SQLite (WAL mode) | Document catalog, anonymized query telemetry, and user feedback |
| **LLM Routing** | `httpx.AsyncClient` + OpenRouter / OpenAI-compatible / Gemini | Multi-model fallback chain, query rewriting, price guardrails |
| **Document Parsing & OCR** | PyMuPDF (`fitz`), Tesseract (`fas+eng`), `python-docx`, `BeautifulSoup4` | Multi-format extraction with SHA-256 cached OCR |
| **Frontend** | React 19, TypeScript 5.7, Vite 6, Tailwind CSS 3.4, Lucide | Responsive Persian RTL chat SPA |
| **Quality & Packaging** | `uv`, Ruff, Mypy (strict), Pytest, Docker, GitHub Actions | Deterministic builds, strict static analysis, CI/CD |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Lightweight container/load-balancer liveness probe |
| `GET` | `/ready` | Readiness probe verifying SQLite, pre-built BM25 chunk count, Qdrant, Reranker, and LLM state |
| `POST` | `/api/v1/query` | Synchronous 5-stage RAG query (`query`, `history`, `category_filter`, `top_k`, `mode`) |
| `POST` | `/api/v1/query/stream` | Server-Sent Events stream emitting `stage`, `citations`, `delta`, and `done` events |
| `GET` | `/api/v1/documents` | Filterable catalog of indexed documents and per-category counts |
| `POST` | `/api/v1/feedback` | Stores `helpful` / `not_helpful` feedback tied to `request_id` |

Legacy presentation routes (`/demo`, `/api/v1/demo/*`) are disabled by default (`ENABLE_DEMO_ROUTES=false`).

---

## Quickstart (Local Development & Presentation)

### Prerequisites
- **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/)
- **Node.js 20+** (for building the React frontend)
- An OpenRouter API key (or compatible endpoint key) configured in `.env`

### Setup & Launch

```powershell
# 1. Clone and install backend & frontend dependencies
git clone https://github.com/ME0W004/uni-AI-copilot.git
cd uni-AI-copilot
uv sync
npm --prefix frontend ci
npm --prefix frontend run build

# 2. Configure environment variables
Copy-Item .env.example .env
# Edit .env and set LLM_API_KEY=<your-openrouter-key>

# 3. Verify raw SHA-256 dataset integrity & build persistent indexes
uv run python scripts/audit_dataset.py
uv run python scripts/build_index.py --ocr

# 4. Start the local production server (opens http://127.0.0.1:8000)
uv run python scripts/start_local.py
```

### Adding New Public Documents

Register and incrementally re-index any new PDF, DOCX, or HTML circular via CLI:

```powershell
uv run python scripts/ingest_document.py `
  --file "path/to/new_regulation.pdf" `
  --document-id "DOC-EDU-006" `
  --source-id "SRC-EDU-006" `
  --title "Official Document Title in Persian" `
  --category "education" `
  --source-url "https://amozeshi.azaruniv.ac.ir/..." `
  --ocr
```

---

## Deployment (Docker & Liara PaaS)

The repository includes a multi-stage [Dockerfile](Dockerfile), [docker-compose.yml](docker-compose.yml), [liara.json](liara.json), and [`.env.production.example`](.env.production.example):

- **Single-Container Persistent Disk**: Runtime indexes (`index/`, `qdrant/`, `app.db`, `models/`) live under `DATA_STORAGE_DIR` (mounted to `/app/data` on Liara via `liara.json`).
- **Low-RAM Profile**: Set `RETRIEVAL_MODE=hybrid` on 2GB+ RAM instances, or `RETRIEVAL_MODE=bm25` with `RERANKING_ENABLED=true` on constrained 1GB plans (which achieved `Hit@5 = 1.0000` and `MRR@10 = 0.8613` on the retrieval benchmark).
- **Upgrading to Paid LLM Models**: Clear `LLM_MAX_PRICE` in `.env` / environment variables and update `LLM_MODELS`—zero code changes required.

For the full Persian deployment runbook (including uploading pre-built indexes to a Liara disk), see [docs/development/deployment-liara-fa.md](docs/development/deployment-liara-fa.md).

---

## Verification & Quality Gates

All code changes are validated against strict formatting, linting, static typing, unit/integration suites, and frontend checks:

```powershell
# Backend quality & test suite (116 tests)
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests scripts
uv run pytest -v

# Knowledge base integrity audit
uv run python scripts/audit_dataset.py

# Retrieval benchmark evaluation
uv run python scripts/evaluate_e2e.py --retrieval-only

# Frontend tests & production build (5 tests)
npm --prefix frontend test
npm --prefix frontend run build
```

---

## Repository Layout

```text
uni-AI-copilot/
├── .github/workflows/ci.yml        # Backend (Python 3.12/3.13) & Frontend CI gates
├── docs/
│   ├── architecture/               # System architecture, ADRs (0001–0006), security model
│   ├── assets/screenshots/         # Application UI & behavioral test screenshots
│   ├── contracts/                  # JSON Schemas, citation & query API contracts
│   ├── development/                # Roadmap, Liara deployment guide, session handoffs
│   └── evaluation/                 # Evaluation plans & benchmark reports (v1, v2)
├── frontend/                       # React 19 + TypeScript + Vite + Tailwind RTL SPA
├── knowledge_base/
│   ├── manifests/                  # Source manifests, transcriptions, benchmark datasets
│   ├── raw/                        # Acquired raw institutional files (git-ignored)
│   └── curated/                    # Normalized DocumentRecords & chunks (git-ignored)
├── scripts/                        # CLI tools: build_index, ingest_document, evaluate_e2e, start_local
├── src/university_rag/
│   ├── api/                        # FastAPI routers (/query, /query/stream, /documents, /feedback, /ready)
│   ├── core/                       # Typed pydantic-settings & logging
│   ├── domain/                     # Pure Pydantic domain schemas
│   ├── evaluation/                 # Retrieval & calibration evaluation runner
│   ├── generation/                 # Citation contract, OpenRouter fallback router, Gemini adapter
│   ├── indexing/                   # Unified CorpusIndexer (BM25 + Qdrant + SQLite)
│   ├── ingestion/                  # Extraction, OCR caching, Persian normalization, structured chunker
│   ├── orchestrator/               # 5-stage RAGOrchestrator & runtime lifecycle factory
│   ├── retrieval/                  # Inverted BM25, FastEmbedder, CrossEncoderReranker, HybridRetriever
│   └── storage/                    # PersistentQdrantStore & SQLite AppRepository (WAL)
├── tests/                          # Unit and integration test suite
├── Dockerfile                      # Multi-stage Node 22 + Python 3.12-slim production image
├── docker-compose.yml              # Local/VPS Docker orchestration (+ optional external Qdrant profile)
└── liara.json                      # Liara Docker platform & persistent disk configuration
```

---

## Key Documentation

- [ADR 0006: Production RAG Orchestration & Liara Deployment](docs/architecture/adr/0006-production-rag-orchestration.md)
- [Production Retrieval & Calibration Evaluation (v2)](docs/evaluation/production-eval-v2.md)
- [Local & Liara Deployment Runbook (FA)](docs/development/deployment-liara-fa.md)
- [Query API Contract](docs/contracts/query-api.md) & [Citation Contract](docs/contracts/citation-contract.md)
- [Agent Continuity & Session Handoff](docs/development/agent-handoff.md)

---

## License

This project is licensed under the MIT License (see [pyproject.toml](pyproject.toml)).
