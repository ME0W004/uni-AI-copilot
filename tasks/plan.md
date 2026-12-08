# Product foundation plan
Approved by user on 2026-11-15.

## Defaults
Public educational documents only; OpenRouter explicitly free model only; no paid API calls,
university browsing, portal access, SSO, private records or public deployment.
The user will review and approve the selected documents. Being the reviewer
does not itself approve any document. Raw hashes do not prove currency.

## Ordered stages
0. Correct demo claims, telemetry, API error handling and presentation; build and browser verification.
1. Review educational source candidates and gaps; explicit content approval and a 50-question benchmark
   with exact evidence and a held-out 20% split.
2. Extract PDF/DOCX/HTML, preserve originals, normalize Persian, produce located chunks and quarantine failures.
3. Establish BM25 baseline, then embeddings + Qdrant + RRF, filters before retrieval.
   Gates: development Hit Rate@5 >= .85 and MRR >= .75; reranking disabled by default.
4. Separate real /api/v1/query from demo. Validated OpenRouter JSON, server-owned citations,
   abstention, ambiguity/conflicts, timeout/quota handling, React evidence display.
5. Held-out evaluation and pilot: groundedness >= .90, citation precision >= .95,
   no fabricated citations on benchmark, human review, backup restore test and reproducible deployment.

## Execution policy
Preserve pre-existing uncommitted work. Each slice: failing regression where applicable,
minimal change, focused verification, full quality checks, diff review and handoff.
Do not claim downstream gates passed without evidence.
No real generation before source approval and verified free-only routing configuration.
Never use prepared answers to hide API errors.

## Updated local operational delivery — approved 2026-11-18
Free-form Persian QA on approved public student documents, local execution and
zero-price external model routing. User explicitly approved the nine versions in
student_release_review.json; extraction approval remains separate. No live university
browsing. Five educational documents remain provisional; nine new sources are
review-only. Implement in order: document correction and located evidence; free-form
consented generation and visible abstention; incremental quality-gated source admission;
independent 50-question evaluation with groundedness >= .90 and citation precision
>= .95 and no fabricated references; browser QA, restore and local pilot. Keep BM25
until another retrieval method wins independently. Service failures must remain visible.

## Production delivery & Liara deployment — approved 2026-12-06
Transition from local demo to production-ready RAG application (ADR 0006):
- Ingest and index all 43 already-acquired public documents in `source_manifest.json`
  with OCR caching, per-page quality gating, structure-aware Persian chunking, and
  transparent `quality_tier` (`verified`, `native`, `ocr_auto`). No live site scraping.
- Startup-loaded persistent storage: Qdrant on-disk, pre-built BM25 inverted index, and
  SQLite (WAL) for document catalog, anonymized telemetry, and user feedback.
- `RAGOrchestrator` with multi-turn query rewriting, Hybrid Retrieval + Cross-Encoder
  Reranker (`BAAI/bge-reranker-v2-m3-int8`) with `MIN_RELEVANCE_SCORE` abstention gate,
  resilient OpenRouter multi-model fallback chain (`LLM_MODELS` + `LLM_MAX_PRICE`),
  graceful evidence degradation, SSE streaming, and IP rate limiting.
- Clean production React UI (no demo labels or `prepared_example`), plus Docker & Liara
  packaging with persistent `/app/data` volume and end-to-end benchmark calibration.
