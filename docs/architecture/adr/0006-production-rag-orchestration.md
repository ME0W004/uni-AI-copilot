# ADR 0006 — Production RAG Orchestration, Persistent Storage, and Liara Deployment

Status: accepted, 2026-12-06.

## Context

Earlier development established a strict domain contract, SHA-256 provenance verification,
lexical BM25 retrieval, and an experimental OpenRouter demo limited to 10 documents and a
single hard-coded `:free` model. That foundation intentionally relied on per-request corpus
loading (`load_corpus` + BM25 re-tokenization per request), an uncoupled in-memory Qdrant
prototype, and demo-oriented UI controls (`prepared_example`, hidden consent toggle,
`time.sleep(0.9)`).

To graduate the application into a real, deployable public assistant for Azarbaijan Shahid
Madani University — running first on a local presentation server and then on a small Liara
Docker deployment — the system requires:
1. Automated indexing of all 43 already-acquired public documents (without live web scraping).
2. Startup-loaded persistent storage compatible with single-container persistent disks.
3. Stronger Persian retrieval with cross-encoder reranking and calibrated abstention.
4. Resilient OpenRouter multi-model fallback with configurable price guardrails.
5. Clean separation between product behavior and legacy demo routes.

## Decisions

1. **Unified Ingestion & Per-Page Quality Gating (All 43 Public Docs)**
   - Process all 43 SHA-256-verified public documents in `knowledge_base/manifests/source_manifest.json`
     offline via `CorpusIndexer` (`scripts/build_index.py`), with incremental document addition via
     `scripts/ingest_document.py`.
   - Preserve verified manual transcriptions (`DOC-EDU-001`, `DOC-EDU-004`) as `verified`,
     native PDF/DOCX/HTML text as `native`, and cached local Tesseract (`fas+eng`) output as
     `ocr_auto`.
   - Score quality per page rather than discarding whole documents; genuinely blank or garbled
     pages are quarantined individually and excluded from retrieval.
   - Use structure-aware Persian chunking (~800 chars, ~150-char overlap, active
     `section_heading` tracking) while keeping exact `original_text` character offsets.

2. **Startup-Loaded Persistent Storage (Local + Liara Single-Container)**
   - Persist vector embeddings in **Qdrant on-disk** (`DATA_STORAGE_DIR/qdrant`, or external
     `QDRANT_URL` when scaled), pre-computed inverted **BM25** indexes
     (`DATA_STORAGE_DIR/index/`), and document catalogs, anonymized query telemetry, and user
     feedback in **SQLite (WAL mode)** (`DATA_STORAGE_DIR/app.db`).
   - Load indexes once during FastAPI `lifespan` startup; zero raw-disk re-parsing per query.

3. **Hybrid Retrieval + Cross-Encoder Reranking**
   - Combine pre-filtered BM25 and dense Qdrant retrieval via weighted RRF, configurable between
     `hybrid` and `bm25` via `RETRIEVAL_MODE` to accommodate tight container memory budgets.
   - Rerank top candidates using `BAAI/bge-reranker-v2-m3-int8` (sigmoid-calibrated `[0, 1]`)
     when `RERANKING_ENABLED=true`, and enforce `MIN_RELEVANCE_SCORE` as a pre-LLM abstention
     gate for out-of-scope queries.

4. **Resilient OpenRouter Multi-Model Fallback & Orchestrator**
   - Encapsulate the 5-stage pipeline (query rewrite, hybrid retrieval, reranking/abstention,
     grounded LLM generation, server-owned citation verification) inside `RAGOrchestrator`.
   - Replace the single hard-coded `FREE_MODEL` with configurable `LLM_MODELS` fallback routing
     over `LLM_BASE_URL` and an explicit `LLM_MAX_PRICE` guardrail (`0.0` for free-tier safety,
     `None` when migrating to paid API access).
   - Provide SSE streaming (`POST /api/v1/query/stream`) after server-side citation verification,
     graceful degradation (`degraded_evidence_only`) when all upstream LLM models fail, and
     IP-based rate limiting.

5. **Demo Removal & Clean Production UI**
   - Remove `prepared_example` and artificial delays from `POST /api/v1/query`.
   - Gate legacy `/demo` and `/api/v1/demo/*` routes behind `ENABLE_DEMO_ROUTES=false`.
   - Serve the redesigned React 19 SPA with default grounded generation, multi-turn history in
     `localStorage`, category filters, document library inspection, clickable inline citations,
     and feedback submission.

## Consequences

- `POST /api/v1/query` defaults to `mode="generate"` and accepts conversation `history`.
- Deployment requires building the persistent index (`scripts/build_index.py`) into the
  mounted `DATA_STORAGE_DIR` (e.g., `/app/data` on Liara) and setting `LLM_API_KEY` and
  `LLM_MODELS` in the runtime environment.
- No live university scraping, authentication, or private/restricted data ingestion is added in
  this release; `access_level == "public"` remains strictly enforced.
