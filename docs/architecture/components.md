# Component Architecture & Subsystems

This document specifies the modular subsystems of the **University Knowledge Assistant**, their functional boundaries, inter-module dependencies, and implementation status across development phases.

---

## 1. Subsystems Overview & Status Matrix

| Subsystem | Directory | Implementation Status | Phase / Milestone | Core Responsibility |
|---|---|---|---|---|
| **API Layer** | `src/university_rag/api/` | **Implemented (Baseline)** | Phase 01 | REST controllers, HTTP validation, OpenAPI docs, `/health` endpoint. |
| **Core & Settings** | `src/university_rag/core/` | **Implemented** | Phase 01 | Pydantic Settings, typed configuration, logging infrastructure. |
| **Domain Models** | `src/university_rag/domain/` | **Implemented** | Phase 01 | Canonical schemas (`SourceRecord`, `DocumentRecord`, `Citation`, `HealthResponse`). |
| **Metadata Storage** | `src/university_rag/storage/` | **Planned** | Milestone D / E | Relational persistence for manifests, document catalogs, and access audits. |
| **Document Ingestion**| `src/university_rag/ingestion/` | **Planned** | Milestone D | Extraction of raw text/tables from PDF, DOCX, and HTML without altering source files. |
| **Normalization** | `src/university_rag/ingestion/` | **Planned** | Milestone D | Persian character cleaning (ZWNJ, Kaf/Yeh normalization), structural sectioning. |
| **Indexing** | `src/university_rag/indexing/` | **Planned** | Milestone E | Semantic chunking, vector embedding generation, and BM25 inverted index creation. |
| **Retrieval** | `src/university_rag/retrieval/` | **Planned** | Milestone E | Hybrid search (dense vector + sparse lexical BM25) with payload filtering. |
| **Reranking** | `src/university_rag/retrieval/` | **Planned** | Milestone E | Cross-encoder contextual reranker scoring top-$K$ candidate passages. |
| **Answer Generation** | `src/university_rag/generation/` | **Planned** | Milestone E | Evidence context assembly, prompt template grounding, LLM client orchestration. |
| **Citation Verification**| `src/university_rag/generation/` | **Planned** | Milestone E | Verifies that generated citations match retrieved chunk spans and document IDs. |
| **Evaluation** | `src/university_rag/evaluation/` | **Planned** | Milestone F | Automated metrics computation (faithfulness, recall, hit-rate, abstention). |

---

## 2. Detailed Component Responsibilities

### 2.1. API Layer (`api/`) — *Implemented*
- **Role**: Entry point for external HTTP clients, frontend portals, and health checkers.
- **Boundaries**: Operates strictly as a transport adapter. Converts incoming HTTP payloads into validated domain models and converts domain responses into JSON responses.
- **Current Endpoints**:
  - `GET /health`: Returns operational readiness, environment, and version without requiring external credentials.
  - `GET /api/v1/health`: Versioned health route.
- **Future Endpoints**:
  - `POST /api/v1/query`: RAG query endpoint accepting user queries and returning grounded responses with citations.
  - `GET /api/v1/documents`: Browse available institutional knowledge categories and document records.

### 2.2. Core & Configuration (`core/`) — *Implemented*
- **Role**: Infrastructure foundation for the entire application.
- **Boundaries**: Houses `Settings` powered by `pydantic-settings`, reading environment variables safely from `.env`. Configures centralized Python logging.
- **Guarantees**: App starts cleanly even when external LLM or vector DB credentials are empty.

### 2.3. Domain Contracts (`domain/`) — *Implemented*
- **Role**: Pure business entities and system contracts.
- **Boundaries**: Zero external framework dependencies (pure Pydantic). Defines:
  - `SourceRecord`: Manifest record for raw documents downloaded from the university.
  - `DocumentRecord`: Normalized document with sections and character counts.
  - `Citation`: Precise evidence span with document ID, title, URL, page, and excerpt.
  - `HealthResponse`: System operational payload.

### 2.4. Ingestion & Normalization (`ingestion/`) — *Planned (Milestone D)*
- **Role**: Extract text from multi-format files and normalize Persian typography.
- **Extraction Adapters**: PyMuPDF (`fitz`) for PDF text/tables; `python-docx` for Word documents; `trafilatura` or `BeautifulSoup` for HTML pages.
- **Persian Normalization**: Standardize Arabic vs Persian characters (ي -> ی, ك -> ک), preserve Half-Spaces (Zero-Width Non-Joiner - ZWNJ), strip decorative diacritics, and clean whitespace.

### 2.5. Indexing Subsystem (`indexing/`) — *Planned (Milestone E)*
- **Role**: Transform normalized documents into searchable indexes.
- **Chunking Strategy**: Semantic hierarchy-aware chunking respecting sections and paragraphs rather than arbitrary character splits.
- **Dual Indexing**:
  1. Dense embeddings stored in Qdrant with rich payload metadata (category, access_level, effective_date).
  2. Sparse lexical index (BM25 or Tantivy/SQLite FTS5) for exact keyword and term matching.

### 2.6. Retrieval & Reranking (`retrieval/`) — *Planned (Milestone E)*
- **Role**: Identify the most relevant passages for a student inquiry.
- **Hybrid Fusion**: Reciprocal Rank Fusion (RRF) combining vector similarity scores and lexical BM25 scores.
- **Metadata Filtering**: Filter out superseded documents or restricted content based on query context.
- **Reranker**: Optional cross-encoder scoring top-20 retrieved passages down to the top-5 high-relevance chunks.

### 2.7. Generation & Citation Verification (`generation/`) — *Planned (Milestone E)*
- **Role**: Formulate grounded Persian answers and verify citations.
- **Context Assembly**: Format evidence chunks with explicit identifier tags (`[DOC-001, Page 3]`).
- **Prompt Isolation**: Frame retrieved text inside explicit data boundaries to mitigate prompt injection.
- **Citation Verifier**: Post-generation heuristic parser ensuring every cited excerpt actually exists in the retrieved context.

### 2.8. Storage Adapters (`storage/`) — *Planned (Milestone D/E)*
- **Role**: Encapsulate persistence operations behind abstract interfaces.
- **Relational**: SQLite for development; PostgreSQL for production.
- **Vector**: Qdrant vector database client with collection lifecycle management.

### 2.9. Evaluation Subsystem (`evaluation/`) — *Planned (Milestone F)*
- **Role**: Automated benchmarking and quality assurance.
- **Metrics**: Faithfulness score, context relevance, recall@K, citation precision, and abstention rate.
