# Technology Decisions & Rationale

This document records the technology baseline for the **University Knowledge Assistant**, detailing the architectural rationale, evaluated alternatives, and deliberate trade-offs.

---

## 1. Core Platform & Runtime

### Python 3.12+ (Tested on Python 3.13)
- **Decision**: Adopt modern Python 3.12+ as the core language.
- **Rationale**: Python remains the premier ecosystem for AI, RAG pipelines, text processing, and vector search. Modern versions (3.12/3.13) provide significant performance gains, superior async runtime handling, and enhanced typing syntax (PEP 695).
- **Alternatives Considered**: Go or Rust (high concurrency but poor native Persian NLP/RAG ecosystem); Node.js/TypeScript (viable for web services but weaker document processing tooling).
- **Trade-off**: Requires strict static analysis (`mypy`) and linting (`ruff`) to maintain code discipline in a dynamically typed language.

### FastAPI
- **Decision**: Use FastAPI for backend REST services.
- **Rationale**: Native async support, seamless integration with Pydantic v2, automatic OpenAPI/Swagger generation, and excellent developer productivity.
- **Alternatives Considered**: Django/DRF (heavyweight ORM unnecessary for current phase); Flask (lacks native async and automatic schema validation).
- **Trade-off**: Relies on third-party libraries for complex background task queues if future demands exceed async lifespans.

### Pydantic v2 & pydantic-settings
- **Decision**: Standardize on Pydantic v2 for data parsing and `pydantic-settings` for typed configuration.
- **Rationale**: Pydantic Core (written in Rust) offers 5–10x faster validation than v1. `pydantic-settings` provides clean environment variable loading with type safety and default fallbacks.
- **Alternatives Considered**: `dataclasses` with manual validation (tedious and error-prone); `marshmallow` (slower, older API).

### uv Package Manager
- **Decision**: Use Astral's `uv` for dependency management and virtual environments.
- **Rationale**: 10–100x faster package resolution and installation compared to standard `pip` or `poetry`. Deterministic cross-platform lockfiles via `uv.lock`.
- **Alternatives Considered**: Poetry (slower resolution); Conda (heavyweight and unnecessary for standard Python wheels).

---

## 2. Code Quality & Testing Suite

### Ruff & Mypy
- **Decision**: Combine Ruff for formatting/linting and Mypy for static type checking.
- **Rationale**: Ruff replaces Flake8, Black, and isort with sub-second execution speeds. Mypy in strict mode catches null-pointer dereferences, invalid argument types, and typing regressions early.
- **Trade-off**: Strict mypy requires deliberate typing discipline on third-party library boundaries.

### Pytest & Pytest-Asyncio
- **Decision**: Use Pytest with async fixtures.
- **Rationale**: Mature test discovery, expressive assertions, and seamless async endpoint testing using `httpx.AsyncClient`.

---

## 3. Storage & Retrieval Technologies (Planned Evaluation)

### Local Dev: SQLite → Production: PostgreSQL
- **Decision**: Start with SQLite for local development; design repository interfaces to transition to PostgreSQL in production.
- **Rationale**: SQLite requires zero external server setup, making development effortless on fresh machines. PostgreSQL offers robust ACID transactions, connection pooling, and enterprise backup capabilities for production deployments.

### Vector Store: Qdrant
- **Decision**: Target Qdrant as the primary vector database candidate.
- **Rationale**: Open-source, written in Rust, excellent payload filtering capabilities (vital for filtering university categories, effective dates, and permissions), and provides both self-hosted Docker and managed options.
- **Alternatives Considered**: Milvus (resource-heavy for initial deployment); pgvector (viable alternative within PostgreSQL, to be benchmarked in Milestone E); Chroma (good for prototyping, less suited for large-scale institutional filtering).
- **Trade-off**: Kept behind an abstract vector store interface (`storage/`) so that switching to pgvector requires zero changes to core retrieval logic.

### Hybrid Retrieval (Dense Vector + Sparse BM25)
- **Decision**: Implement hybrid retrieval fusing dense semantic vectors with sparse lexical BM25 search.
- **Rationale**: Pure semantic vector search frequently fails on exact institutional keywords (e.g. course code "CE101", specific circular numbers, Persian acronyms). Hybrid retrieval guarantees exact keyword matches while preserving semantic flexibility.
- **Alternatives Considered**: Dense-only search (high false negative rate on specific rule codes); Sparse-only search (fails on semantic paraphrasing and natural questions).

---

## 4. Document Processing & Ingestion

### PyMuPDF (`fitz`) and python-docx
- **Decision**: Target PyMuPDF for PDF extraction and `python-docx` for Word files in Milestone D.
- **Rationale**: PyMuPDF is one of the fastest, most reliable C-based PDF extraction libraries, handling complex Persian Right-to-Left (RTL) text streams and table layouts better than pypdf.
- **Trade-off**: Requires dedicated text normalization post-extraction to handle Persian character encoding quirks.

---

## 5. RAG Orchestration Framework Decision

### Custom Modular Orchestration vs Heavy Frameworks (LlamaIndex / LangChain)
- **Decision**: Use lightweight, explicit domain services with pluggable interfaces; evaluate LlamaIndex specifically for document chunking algorithms in Milestone D.
- **Rationale**: Monolithic frameworks (LangChain, heavy LlamaIndex abstractions) often introduce excessive indirection, leaky abstractions, and frequent breaking changes. Writing explicit Clean Architecture domain services keeps our core pipeline transparent, debuggable, and testable.
- **Evaluation Commitment**: LlamaIndex's specialized parsers and node parsers will be evaluated in Milestone D/E strictly as utility components, not as a proprietary runtime lock-in.

---

## 6. Model & Provider Independence

### LLM and Embedding Interfaces
- **Decision**: All model interactions must pass through abstract base classes (`LLMProviderInterface`, `EmbeddingProviderInterface`).
- **Rationale**: The system must be capable of running with Google Gemini, OpenAI, Anthropic, or fully local on-premise models (via Ollama or vLLM) to meet university data sovereignty regulations.
- **Trade-off**: Cannot use provider-specific proprietary prompting hacks; prompts must remain clean and portable.
