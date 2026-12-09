# Agent Continuity & Session Handoff

## OpenRouter Fallback Hardening, Mobile UI Fix & README Showcase — 2026-12-09

- **Phase**: Production Delivery (`main` branch, continuing after `c762dbf` / ADR 0006).
- **Completed Tasks**:
  - **OpenRouter Free Fallback Hardening**: Updated `DEFAULT_OPENROUTER_FREE_MODELS` in `src/university_rag/core/config.py` (replaced retired `baidu/ernie-5.5-flash-preview:free` with `openrouter/free`), updated `Settings.llm_model_list` to preserve `:free` fallback models even when `.env` defines only `LLM_MODEL` with an empty `LLM_MODELS`, updated `.env.example`, `.env.production.example`, and `docs/development/deployment-liara-fa.md` to match, enabled immediate fallback advancement on `"Provider connection failure"` in `src/university_rag/generation/openrouter.py`, and added regression coverage in `tests/unit/test_config.py` (`test_openrouter_fallback_chain_preserved_when_only_llm_model_set`).
  - **Mobile RTL Composer Fix**: Shortened the textarea placeholder in `frontend/src/components/InputBar.tsx` and added `@media (max-width: 767px)` `.composer textarea` sizing in `frontend/src/index.css` so placeholder text renders cleanly on one line at `390x844` without overlapping `.composer-bottom`.
  - **README Visual Showcase**: Added 7 live browser-verified screenshots under `docs/assets/screenshots/` (`01-landing-light.png`, `02-grounded-answer.png`, `03-citation-drawer.png`, `04-document-library.png`, `05-dark-mode-abstention.png`, `06-degraded-fallback.png`, `07-mobile-view.png`) and embedded the `Application & End-to-End Test Showcase` section into `README.md`.
- **Verification**:
  - `uv run ruff format --check .` → `149 files already formatted`
  - `uv run ruff check .` → `All checks passed!`
  - `uv run mypy src tests scripts` → `Success: no issues found in 85 source files`
  - `uv run pytest -q` → `116 passed in 12.41s`
  - `npm --prefix frontend test` → `5 passed, 0 failed`
  - `npm --prefix frontend run build` → `tsc -b && vite build` succeeded (`dist/index.html`, `dist/assets/index-W6PD4Bvd.css`, `dist/assets/index-DGiPcKQ8.js`)
  - `README.md` local image/link check → `Verified README refs: 24 Missing: []`
  - Live browser visual verification across `1440x900` (Light/Dark, live grounded query + citations + citation drawer + 43-doc modal + out-of-scope abstention + upstream degraded fallback) and `390x844` mobile RTL view passed.
- **Active Constraints & Next Steps**:
  - Live `uvicorn` + Liara cloud deployment (`liara deploy`) remains a human operational step requiring target OpenRouter/Liara account credentials. `.env` remains git-ignored.

## Production RAG Orchestration, Persistent Indexes & Liara Readiness — 2026-12-06

- **Phase**: Production Delivery (ADR 0006, approved 2026-12-06 on `codex/product-foundation` following checkpoint commit `8fcc25c`).
- **Architecture & Backend Implemented**:
  - Upgraded `src/university_rag/ingestion/pipeline.py` with Persian/digit normalization (`normalize_digits_ascii`), per-page quality scoring (`page_quality_score`), SHA-256 OCR disk caching (`extract_source_cached`), and structure-aware chunking (`chunk_page_structured` tracking `section_heading`, ~800-char target / 150-char overlap, `quality_tier`).
  - Added persistent storage layers: `src/university_rag/storage/sqlite.py` (`AppRepository` WAL mode for `documents`, anonymized `query_logs`, `feedback`), `src/university_rag/storage/qdrant.py` (`PersistentQdrantStore`), and `src/university_rag/indexing/builder.py` (`CorpusIndexer`) + CLI scripts `scripts/build_index.py` and `scripts/ingest_document.py`.
  - Upgraded retrieval & reranking: pre-computed JSON-persisted inverted BM25 (`src/university_rag/retrieval/lexical.py`), pluggable `FastEmbedder` / `OpenAICompatibleEmbedder` (`embeddings.py`), sigmoid-calibrated `CrossEncoderReranker` (`BAAI/bge-reranker-v2-m3-int8` in `reranker.py`), and weighted `ProductionRetriever` (`hybrid.py`, `lexical_weight=1.35`, `dense_weight=0.75`, `RETRIEVAL_CANDIDATE_K=10`).
  - Implemented `RAGOrchestrator` (`src/university_rag/orchestrator/service.py` & `factory.py`) and `ResilientOpenRouterProvider` (`src/university_rag/generation/openrouter.py`) with configurable `:free` fallback chain (`LLM_MODELS`), `LLM_MAX_PRICE=0.0` guardrail, multi-turn `rewrite_query`, pre-LLM `MIN_RELEVANCE_SCORE=0.08` abstention gate, graceful `degraded_evidence_only` fallback, SSE streaming (`/api/v1/query/stream`), IP sliding-window rate limiter (`api/middleware.py`), `GET /ready`, `GET /api/v1/documents`, and `POST /api/v1/feedback`. Legacy `/demo` routes disabled by default (`ENABLE_DEMO_ROUTES=false`).
- **Frontend Implemented**:
  - Redesigned React 19 UI (`frontend/src/`) exiting demo mode: default grounded generation, SSE live streaming with Abort/Stop, `localStorage` session persistence, multi-turn history, horizontal category filter strip, clickable `[1]`/`[2]` inline citations, feedback buttons, `DocumentLibraryModal`, and `quality_tier` / `section_heading` inspection in `CitationDrawer`.
- **Corpus Indexing & Retrieval Benchmark Verified**:
  - `uv run python scripts/audit_dataset.py`: 43/43 public raw files intact, valid SHA-256, zero duplicates, schema-valid.
  - `uv run python scripts/build_index.py --ocr`: indexed 41/43 documents (`DOC-UNI-002` and `DOC-FORM-005` had 0 readable pages), 726 pages indexed, 31 blank/low-text pages quarantined, 2,467 structured chunks in BM25 + Qdrant (`minishlab/potion-multilingual-128M`) + SQLite.
  - `uv run python scripts/evaluate_e2e.py --retrieval-only` (50-question v1 benchmark, `k=20`, recorded in `knowledge_base/manifests/production_eval_v2.json` & `docs/evaluation/production-eval-v2.md`):
    - `bm25`: `MRR@10 = 0.7719`, `Hit@5 = 0.9730`
    - `bm25_rerank`: `MRR@10 = 0.8613`, `Hit@5 = 1.0000` (`threshold=0.15`: 97.3% answerable retained, 100% 13/13 OOS rejected)
    - `hybrid_rerank`: `MRR@10 = 0.8440`, `Hit@5 = 0.9730` (`threshold=0.15`: 97.3% answerable retained, 100% 13/13 OOS rejected)
  - Calibrated `RETRIEVAL_CANDIDATE_K=10` and `MIN_RELEVANCE_SCORE=0.08` after CPU latency profiling and live calendar phrasing checks.
- **Deployment Packaging Added**:
  - `Dockerfile` (multi-stage Node 22 + Python 3.12-slim + `uv`), `.dockerignore`, `docker-compose.yml`, `liara.json` (`/app/data` persistent disk), `.env.production.example`, `scripts/start_local.py`, `.github/workflows/ci.yml` (backend + frontend jobs), and `docs/development/deployment-liara-fa.md`. Note: Docker CLI is not installed on this Windows host, so container build remains unexecuted locally.
- **Verification**:
  - `uv run ruff format --check .`, `uv run ruff check .`, `uv run mypy src tests scripts`, `uv run pytest -q` (115 passed), `npm --prefix frontend test` (5 passed), `npm --prefix frontend run build` (succeeded).
  - Live local `uvicorn` smoke test on port `8012` against the full 2,467-chunk index passed: `/ready` (200), `/`, `/favicon.ico`, `/health` (200), `/demo` (404), `/api/v1/documents` (43 docs, 8 categories), `POST /api/v1/query` (`evidence_only`, `insufficient_evidence` on OOS query, and live `answered` via `particle-ai/particle-1:free` with 2 citations), `POST /api/v1/query/stream` (SSE verified), and `POST /api/v1/feedback` (201).

## Repository and roadmap review — 2026-12-01

- Product Foundation, staged local release. Reviewed the current working tree on `codex/product-foundation` at `abe8ed5`. The tree already included 27 modified tracked files and 13 untracked files. The findings describe this checkout. The reviewed raw and curated data files are excluded from Git.
- `uv run ruff format --check .` checked 127 files, `uv run ruff check .` passed, `uv run mypy src tests scripts` checked 66 source files, `uv run pytest -q` passed all 107 tests, and `uv run python scripts/doctor.py` passed on Python 3.13.3. `uv run python scripts/audit_dataset.py` verified 43 physical files, their hashes, schema conformance and zero duplicate hashes. `git diff --check` passed with LF/CRLF warnings.
- `npm --prefix frontend test` passed all four tests and `npm --prefix frontend run build` compiled TypeScript and built Vite assets. This review did not repeat the prior manual browser sessions.
- Recomputed the version-one benchmark without overwriting reports via `uv run python -`, using `load_corpus`, `validate_benchmark`, `LexicalIndex` and `evaluate`. The corpus has 746 passages across five provisional educational documents and five extraction-reviewed HTML notices. Development Hit@5 is 26/30 and MRR@10 is .7734. The previously examined held-out split has Hit@5 of 7/7 and MRR@10 of .7143. Twelve of 13 out-of-scope questions returned some lexical evidence. These metrics measure retrieval only. The older in-memory hybrid comparison on 739 passages remains historical evidence.
- Local query, citations and the opt-in OpenRouter adapter are implemented. This review made no external generation calls, browsed no university sites and ingested no documents. Historical live smoke was mixed across repeated requests. The extraction quality of four quarantined student PDFs, five provisional educational documents, source currency and five high-severity source gaps remain open. The archived knowledge-data restore was partial in scope and predates final PDF OCR preparation.
- Next: reconcile stale roadmap/checklist entries with the implementation, complete PDF and evidence review, freeze a fresh independent 50-question set, measure answer quality and abstention against acceptance thresholds, and verify usability and reproducible local pilot delivery. Independent evaluation and pilot acceptance remain open.

## Technical report refresh — 2026-11-18

- Product Foundation: updated the Persian HTML stakeholder report for free-form consented generation, four prepared examples, redesigned UI, 10-document provisional/reviewed corpus, student PDF quarantine and the latest non-independent retrieval regression. Preserved university CMS integration options and questions. Embedded four Mermaid-rendered SVG diagrams and their source for offline use.
- Verification: `uv run pytest -q` 107 passed; `uv run ruff check .`, `uv run ruff format --check .` (127 files), `uv run mypy src tests scripts` (66 files) and `uv run python scripts/doctor.py` exited 0. HTML check found 15 sections, four diagrams and no missing local links. Chromium headless screenshots of the report and a diagram were visually inspected. GPU overlay warning did not prevent screenshot rendering.
- Constraints and next steps: independent evaluation, PDF review, production security and university integration details remain open; continue `tasks/plan.md`. No university browsing, deployment or content ingestion was performed.


## Chat UI redesign — 2026-11-18

- Phase: Product Foundation; staged local pilot and independent evaluation remain
  pending. User requested the UI/UX plan implemented. Redesigned the Persian chat
  landing, responsive sidebar, composer, result states and source inspection.
  Prepared examples are labelled, source cards retain numbered citations, and
  experimental external generation remains opt-in with explicit disclosure.
- Browser checks against local Vite and the existing local API: desktop landing,
  prepared clearance result and citation dialog; Escape returned focus to the
  source card. At 375×812: landing, no-evidence search, sidebar Escape and focus
  return, consent panel and dark mode. A clipped consent panel was fixed and
  rechecked. These are manual checks, not a complete accessibility audit.
- Verification: `npm test` (frontend): 4 passed; `npm run build`: passed;
  `uv run ruff format --check .`: 126 files unchanged; `uv run ruff check .`:
  passed; `uv run mypy src tests scripts`: 66 files passed; `uv run pytest -v`:
  107 passed; `uv run python scripts/doctor.py`: passed; `git diff --check`:
  passed with line-ending warnings. Existing uncommitted work was preserved.
- Next: conduct the real-user sessions in
  `docs/development/ui-usability-review-fa.md`, complete screen-reader and
  broader viewport testing, and continue source review and independent RAG
  evaluation. No university website browsing or new document ingestion was done.

## Prepared suggestion answers — 2026-11-18

- User explicitly requested ready-made suggestion answers with a short presentation
  pause. Four visible exact-match suggestions now set prepared_example=true, including
  when manually typed. Backend returns prepared_example status, corpus-owned citations,
  no confidence, after a 0.9s pause. No LLM or fabricated pipeline telemetry is involved.
- Prepared calendar dates and clearance procedure checked against current excerpts;
  chunk IDs resolved against hash-verified corpus at request time. Missing evidence
  fails closed. Other questions and provider error behavior unchanged.
- Regression suite initially 1 failed/12 passed; full final tests 107 passed.
  uv run ruff check . initially found long strings, fixed; final passed.
  uv run ruff format --check .: 126 files; uv run mypy src tests scripts: 66 files passed;
  uv run python scripts/doctor.py passed; npm test 3 passed; npm run build passed.
- Restarted own previous uvicorn process only; current localhost:8000 PID 18944.
  Real HTTP prepared calendar smoke: 200 prepared_example, 2 citations, 2.64s total
  including client/setup and presentation pause. No browser interaction asserted.
- Existing PDF QA and independent evaluation work remains outstanding.


## Local server and live model smoke — 2026-11-18

- User requested next development step and a running local app; current key now works.
- Added query-only Persian function-word removal to reduce irrelevant matches; retained
  negations/conditions and original source text. Regression test first failed (1 failed,
  3 passed), then four lexical tests passed. No new source quality approval in this slice.
- Development regression: MRR .7483 -> .7734; Hit@5 .9333 -> .8667. Both now meet
  existing development thresholds, with an explicit recall-at-five tradeoff. Former
  held-out set has already been observed and is not independent: MRR .7143, Hit@5 1.0.
  Full details: retrieval_query_normalization.json. No pilot or generation quality pass.
- uv run ruff format --check .: 125 files; uv run ruff check .: passed;
  uv run mypy src tests scripts: 65 source files passed; uv run pytest -q: 105 passed;
  uv run python scripts/doctor.py: passed. npm test: 3 passed; npm run build: passed.
  git diff --check passed with line-ending warnings; scoped code/test diff reviewed.
- Initial real TestClient free-form clearance request: HTTP 200 answered, two citations.
  Actual running HTTP server smoke: /health and /chat HTTP 200; language-course fee
  question HTTP 200 answered with exact notice amount and citation; unrelated bitcoin
  question HTTP 200 insufficient_evidence with no retrieval match. Clearance repeat
  returned insufficient_evidence despite earlier success; model behavior inconsistent.
  Public questions and excerpts only, existing zero-price cap retained, no key printed.
  Results stored in ignored local_storage/live-query-smoke.json.
- Server left running at http://127.0.0.1:8000/chat, process 5932. stdout/stderr in
  local_storage/local-server.*.log. Started hidden via .venv Python uvicorn, localhost only.
  Codex preview opening returned queued; HTTP smoke is verified, visual browser QA is not.
- Remaining: visual PDF QA/corrections, independent semantic answer evaluation and
  browser verification. Source corpus remains 10 documents/746 passages; four newly
  OCRed PDFs remain quarantined. No complete operational acceptance claimed.


## Local data continuation; live model deferred — 2026-11-18

- User requested continuing local work and handling the API key before final model tests.
  No model request, key access or external call was made in this continuation.
- Student preparation now supports --ocr with pinned fas/eng weights verified before
  use; native extraction retained in native_text and chunk OCR methods preserved.
  Four PDFs processed: REG-001 41 pages/85 chunks, REG-002 3/24, REG-003 12/26,
  SA-001 80/455. All four remain quarantined, not semantically quality-approved.
- Full extracted text of five short HTML notices was inspected for dates, numbers,
  qualifications and attachment limits. student_extraction_acceptance.json admits
  their exact source/artifact hashes; no independent currency certification. Query
  corpus now 10 documents/746 chunks. HTML citations and generation evidence use null
  physical page. Source content approval and extraction acceptance checked separately.
- TDD: OCR weight tests first failed import, then 2 passed; student corpus tests first
  2 failed, then passed. Final uv run pytest -q: 103 passed; uv run ruff check . passed;
  uv run ruff format --check .: 125 files; uv run mypy src tests scripts: 65 source files;
  uv run python scripts/doctor.py passed; npm test: 3 passed; npm run build passed.
  uv run python scripts/prepare_student_sources.py --ocr completed; Tesseract emitted
  small-image recognition warnings; output not accepted as reviewed PDF text.
- Regression benchmark saved as retrieval_student_regression.json without overwriting
  prior baseline: development Hit@5 .9333, MRR .7483; held-out Hit@5 .8571, MRR .7381.
  Development MRR below .75; do not claim retrieval gate passed or independent test.
- Knowledge snapshot: local_storage/backups/knowledge-2026-11-18.zip; restored 108
  files into disposable local temp directory, hashes verified and 746 corpus passages
  loaded. Snapshot overlaps preparation and precedes final OCR completion; accepted
  query artifacts restored successfully, not a full machine/deployment restore.
  No .env or API key included. Verification metadata in local_storage/backups.
- git diff --check passed with existing LF/CRLF warnings. No commit or pilot claim.
- Next: PDF visual QA and corrections, ranking regression, independent evaluation,
  browser QA, fresh post-OCR backup and final model tests after user's key setup.


## Free-form local release implementation — 2026-11-18

- Phase: Product Foundation; local operational release is in progress, not certified.
- Removed four-question restriction; API requires external_processing_consent=true
  before generating. React opt-in discloses question/excerpt transfer to OpenRouter
  and upstream provider. No-match generation abstains without a model call. Strengthened
  model instructions on relevance, ambiguity, conflicting evidence, dates and qualifiers.
- User explicitly approved nine versions in student_release_review.json after reviewing
  student-source-review.md. Local prepare_student_sources.py extracted all nine into
  separate review-only artifacts: four PDFs quarantined (41/3/12/80 pages), five HTML
  notices pending extraction review. No new sources admitted to production query corpus.
- Five educational sources remain provisionally accepted; no final OCR or semantic
  quality claim. No live university browsing, new provider or paid request.
- Tests before implementation: focused generation suite 3 failed, 8 passed. Final:
  uv run pytest -q: 99 passed; uv run ruff check .: passed; uv run ruff format --check .:
  123 files formatted; uv run mypy src tests scripts: 63 source files passed.
  uv run python scripts/doctor.py: passed. npm test: 3 passed; npm run build: passed.
  uv run python scripts/audit_dataset.py: all 43 physical files/hashes/schemas passed.
  uv run python scripts/prepare_student_sources.py: completed nine preparation reports.
  git diff --check: passed with LF/CRLF warnings; scoped implementation diff reviewed.
- Live free-form smoke on public clearance and out-of-domain questions both returned
  HTTP 503 model_auth; upstream HTTP 403. Diagnostic key and models endpoints also
  returned HTTP 403 (JSON). Cause not established; do not assume invalid key or claim
  live generation is working. No secrets printed. Automated provider tests use mocks.
- Next: investigate upstream 403; finish extraction QA/corrections, review student
  sources before admission; independent benchmark and citation semantic review;
  browser QA and restore/pilot gates. No browser verification or pilot acceptance yet.


## Live free-model selection — 2026-11-18

- Product Foundation, experimental four-question generation gate retained. Selected
  `particle-ai/particle-1:free` in provider allowlist, example and local ignored .env;
  key preserved. Requests retain zero prompt/completion/request price caps.
- Live catalog listed model at zero prompt/completion pricing with JSON support.
  Eight concurrent candidate calls encountered connection failures; sequential
  retries: Gemma 26B HTTP 429, Liquid finished length, ERNIE disconnected, Particle
  returned validated structured output. A basic ERNIE request also returned HTTP 200.
- Particle via API with temporary runtime selection answered clearance and two
  calendar demo questions with citations; after configuration, clearance via actual
  unmodified API returned HTTP 200 answered with three citations. These few samples
  do not establish semantic correctness, availability, benchmark or pilot readiness.
  Public fixed questions and public passages were sent externally; no paid fallback.
- Verification: `uv run pytest -q` 97 passed; `uv run ruff check .`,
  `uv run ruff format --check .` (121 files), `uv run mypy src tests scripts`
  (62 files), `uv run python scripts/doctor.py`, and `git diff --check` exited 0;
  latter reported existing line-ending warnings. No commit.
- Next: independently review cited claims and dates, assess provider privacy and
  reliability, run independent benchmark and review provisional OCR before pilot.


## Free-model live selection — 2026-11-16

- User asked to find and test a working free model. Live OpenRouter catalog was
  checked for zero prompt/completion price and JSON support; request max prices
  for prompt, completion and request remained zero. `inclusionai/ling-3.2-flash:free`
  returned HTTP 200 but finish_reason length. `baidu/ernie-5.5-flash-preview:free`
  returned HTTP 200 and valid grounded Persian output for the public clearance
  question. Updated FREE_MODEL, .env.example and ignored local .env (key preserved).
- Live route `/api/v1/query`, four fixed public questions: clearance answered with
  three claims supported by the cited excerpts; two calendar questions returned
  `insufficient_evidence` despite retrieved relevant excerpts; fourth returned 503.
  Diagnostic retry showed upstream HTTP 200, finish_reason length. An experiment
  with reasoning.enabled=false returned HTTP 400 for all three calendar questions;
  this option was not added. No overall accuracy or pilot readiness can be claimed.
- Tests after change: `uv run ruff format --check .` 121 files, `uv run ruff check .`,
  `uv run mypy src tests scripts` 62 files, `uv run pytest -q` 97 passed,
  `uv run python scripts/doctor.py`, `git diff --check` all exited 0; diff check
  showed line ending warnings. Live calls sent fixed non-personal public questions and
  public excerpts to OpenRouter and its provider, with no paid fallback.
- Next: investigate calendar disambiguation and output limits; evaluate a fresh,
  independent benchmark; verify model availability and provider privacy policy.
  Existing four-question limitation remains in effect.

## Live OpenRouter check — 2026-11-16

- User supplied key locally; no secret was printed or copied into source control.
  GET OpenRouter `/api/v1/key`: HTTP 200; key recognized, free-tier true. Public
  models listing HTTP 200: selected `google/gemma-4-31b-it:free` present with
  zero input/output prices and JSON mode.
- Live application path `POST /api/v1/query` using fixed public clearance question
  and public evidence returned HTTP 503 `model_quota`; upstream OpenRouter 429.
  A diagnostic retry of the same model confirmed `upstream_provider_shared_pool`,
  with no Retry-After header. A separate direct diagnostic with free Gemma 26B and
  the same zero-price cap returned the same upstream 429. A free Nemotron diagnostic
  ended with HTTP client `ReadError`. No model produced an answer; no groundedness,
  citation quality, or end-to-end successful generation is claimed.
- These live requests sent only the approved fixed public question and public source
  excerpts. No paid fallback used and zero-price provider limits applied. Selected
  model and existing configuration unchanged. User should retry once capacity returns;
  consider a separately evaluated free alternative if outage persists.

## Free OpenRouter configuration — 2026-11-16

- User chose OpenRouter and asked for an `.env` where only the API key must be
  supplied. Local ignored `.env`: `LLM_PROVIDER=openrouter`, `LLM_ENABLED=true`,
  `LLM_MODEL=google/gemma-4-31b-it:free`, empty `LLM_API_KEY`. The former Gemini
  value was cleared. Do not print secrets or commit `.env`.
- Read-only public models API returned HTTP 200, listed this model and zero prompt
  and completion prices. It supports JSON mode but not strict schema; the app checks
  structure and citation IDs locally. Request limits max prompt, completion and
  request price to zero and only permits the exact approved free model. No paid or
  alternate model fallback is configured. Provider choice/pricing may change.
- Four fixed non-personal public questions only; retrieved public excerpts will be
  sent to OpenRouter and its upstream provider. Collection policies may vary. Live
  authentication, generation, output quality and provider availability not tested.
  A blank key produces `model_config`, verified in the browser; test server stopped.
- Tests first failed due to missing adapter. Final verification: `uv run pytest -q`
  97 passed; `uv run mypy src tests scripts` 62 source files; `uv run ruff check .`,
  `uv run ruff format --check .` 121 files; `uv run python scripts/doctor.py`,
  frontend `npm run build`, `npm test` 3 passed. Simulated OpenRouter end-to-end,
  rejection of non-free routes, quota, timeout and fabricated citations verified.
- ADR 0005 and query contract document design and limitations. Next: user replaces
  `LLM_API_KEY` locally, then run a live request only with the fixed public questions
  and assess output and actual free-model availability; no personal content.

## Experimental model connection — 2026-11-16

- Product Foundation: configured key was tested against Gemini model listing only,
  without document transmission or generation. Response HTTP 401 UNAUTHENTICATED,
  reason ACCESS_TOKEN_TYPE_UNSUPPORTED. The key was previously extracted from an
  image and may contain OCR errors; no conclusion about account tier can be drawn.
  Key is in ignored .env; it appeared in chat and should be rotated.
- `/api/v1/query` now supports opt-in `mode=generate` for four fixed non-personal
  public demo questions only. Public approved corpus is integrity-checked, and
  citations are resolved from server-owned passage identities. Statuses and provider
  errors fail closed; frontend displays model, authentication, quota and timeout
  failures. Free-form questions continue to use local evidence-only search.
- `LLM_ENABLED` and `LLM_FREE_TIER_VERIFIED` default false. The second is a manual
  operator assertion, not a spending cap or automatic verification. Never enable or
  run paid generation unless the user's no-paid-usage constraint is demonstrably met.
  Live generation was not attempted; model output groundedness is unmeasured.
- Integration tests use real retrieval plus mocked Gemini HTTP transport, including
  unknown citation and 429 paths. Verification: `uv run ruff format --check .`
  (118 files), `uv run ruff check .`, `uv run mypy src tests scripts` (60 files),
  `uv run pytest -q` (85 passed), `uv run python scripts/doctor.py`, `git diff --check`,
  frontend `npm run build` and `npm test` (3 passed) exited 0. Diff check had line
  ending warnings. Browser confirmed disabled-mode message, then test server stopped.
- Next: obtain a valid credential via local secure replacement, establish actual
  free-tier eligibility and usage restrictions, then run live end-to-end test on a
  fixed public question. Evaluate claim support and citation accuracy independently;
  the current allowlist is a demonstration constraint, not general-purpose QA.

## Evidence demo stabilization — 2026-11-16

- Product Foundation: `/chat` remains provisional BM25 evidence search; no answer
  generation, live Gemini, calibrated confidence, or active hybrid search is claimed.
- Launcher now checks built frontend and the integrity-validated nonempty corpus,
  sets the repository working directory, and opens the browser only after its server
  starts. Frontend labels no longer call retrieved pieces verified sources; citation
  details display ID, page, and available version. Removed simulated typing for this
  route and fixed active-session selection when deleting an active conversation.
- Rewrote `docs/presentation/stakeholder-demo-guide.md` with real capabilities,
  launch steps, evidence and no-match scenarios, and provisional-data limits.
- Verification: `uv run ruff format --check .` (117 files), `uv run ruff check .`,
  `uv run mypy src tests scripts` (59 files), `uv run pytest -q` (78 passed),
  `uv run python scripts/doctor.py`, frontend `npm test` (2 passed) and
  `npm run build` all exited 0. Focused launcher tests: 3 passed.
- HTTP smoke with localhost uvicorn on port 18765: `/chat` 200, evidence search
  200 with 3 citations, no-match search 200 with no citations. Browser UI confirmed
  the search, citation drawer with page/ID, and no-match explanation. The test server
  was stopped afterward. Browser observed `/favicon.ico` 404; no favicon is shipped.
- Remaining: verify Gemini key and free tier before live generation, enforce privacy
  boundaries, evaluate answer quality independently and review provisional OCR.

## Grounded generation preparation — 2026-11-16

- Product Foundation: BM25 evidence-only endpoint remains the operational route.
  Hybrid development Hit@5 was 25/30 and MRR@10 .6022, below the roadmap gate;
  user previously selected BM25 for the presentation. Source quality is provisional.
- Added a standalone Gemini adapter, provider protocol and validation of structured
  claims against server-supplied passage identities. Unknown IDs, missing evidence,
  extra model-supplied fields, malformed output, incomplete generation, HTTP failures
  and timeouts are rejected. Evidence identity is not semantic claim support and
  prompt-injection resistance is not guaranteed. See ADR 0004.
- Adapter is not called by the API or UI. No document/question was sent externally
  in this work; all provider tests use HTTP mocks. Free-tier billing is unverified.
  Last model-list test returned HTML HTTP 403, not a verified Gemini authentication
  response. A key was transcribed from an image and may contain OCR errors; it is
  ignored in .env and was exposed in chat. Recommend rotation, never print or commit it.
- Tests first failed at collection for each new module before implementation.
  Final checks: `uv run ruff format --check .` (115 files), `uv run ruff check .`,
  `uv run mypy src tests scripts` (57 files), `uv run pytest -q` (75 passed),
  `uv run python scripts/doctor.py`, and `git diff --check`: exit 0. Diff check
  showed pre-existing line-ending warnings. Browser was not tested in this slice.
- Next: enforce an effective non-personal-input boundary and public source gate,
  verify free-tier status and actual provider access, integrate route and UI with
  truthful errors, measure answer faithfulness/citation accuracy and abstention,
  independently validate benchmark and provisional OCR, then backup/restore and pilot.
  The prepared adapter alone does not satisfy stages 4 or 5 or authorize a live call.

## Real evidence route — 2026-11-15

- User approved BM25-first implementation and provided a Gemini credential. It was
  saved in ignored .env as LLM_API_KEY; do not print it or commit it.
- User identified service as Google AI Studio. Read-only Gemini model-list endpoint
  returned HTTP 401; no generation, billing check or document transmission occurred.
  Free-tier status remains unverified. Gemini integration is NOT implemented.
- Added POST /api/v1/query: integrity-checked BM25 source chunks with page, source,
  version, chunk ID and provisional status; no answer is synthesized. Insufficient
  lexical overlap means no_evidence, not proof no document exists.
- React now calls real query route; errors remain visible. Browser verification was
  unavailable because local browser use is disabled in Work settings.
- Local HTTP smoke returned 200 evidence_only for a clearance query. Frontend build
  passed; npm test 2 passed. uv run pytest -q: 59 passed; ruff format --check, ruff
  check, mypy (53 files), doctor and git diff --check all exited 0.
- Next: implement and test Gemini provider with schema, source validation and privacy
  safeguards; verify a valid free-tier credential without paid usage; browser test,
  evaluation and presentation guide. Current route is evidence-only, not a finished RAG.
- User shared credential in chat: recommend revoke/rotate it and place replacement
  directly in local .env rather than repeating it in chat.

## Local hybrid retrieval comparison — 2026-11-15

- Implemented local FastEmbed multilingual MiniLM ONNX embeddings (384 dimensions),
  embedded in-memory Qdrant cosine retrieval and equal-weight RRF (k=60, 20 per
  source). Both retrieval paths filter category and version prior to ranking.
- Provider and ranking protocols decouple model and Qdrant adapter. Index lifetime
  is ephemeral; production persistence is not implemented. No university data or
  questions were transmitted; only public model weights were fetched and cached.
- scripts/search_hybrid.py smoke test returned a traceable provisional result.
  scripts/compare_retrieval.py ran on 739 passages and all 50 benchmark questions.
  Model snapshot, file hashes, package versions and benchmark/artifact hashes are
  recorded in knowledge_base/manifests/hybrid_comparison_v1.json.
- Development BM25 Hit@5 29/30, MRR@10 .7539; hybrid Hit@5 25/30, MRR@10 .6022.
  Held-out BM25 7/7, .75; hybrid 4/7, .3452. Tiny provisional data and incomplete
  evidence labels limit conclusions. Each method returned results for all 13 negative
  queries; that is not an abstention evaluation.
- BM25 remains default; current hybrid fails 85% development Hit@5 target.
  Model truncates to 128 tokens; OCR quality, chunk sizing and ranking warrant analysis.
  Model cache snapshot is recorded but automatic downloads are not yet version-pinned;
  in-memory mode is not production persistence.
- Validation: uv run ruff format --check . (106 formatted), uv run ruff check .,
  uv run mypy src tests scripts (50 files), uv run pytest -q (57 passed), uv run
  python scripts/doctor.py, uv run python scripts/audit_dataset.py, git diff --check:
  exit 0. First negative tests failed before implementation; final tests passed.
  uv run python scripts/compare_retrieval.py and search_hybrid.py: exit 0.
- ADR: docs/architecture/adr/0003-local-hybrid-retrieval.md. Report:
  docs/evaluation/hybrid-comparison-v1.md. Existing uncommitted work preserved.
- Next: improve candidate retrieval and text segmentation on development split, then
  evaluate once on a fresh independently validated holdout; implement Gemini/real API
  only after explicitly preserving evidence and failure semantics.

## Provisional retrieval evaluation — 2026-11-15

- Created 50 questions: 20 factual, 17 procedural, 13 out-of-scope; split 40/10.
  All 37 answerable questions link to existing chunk IDs, source hashes, page numbers,
  extraction methods and exact extracted excerpts. These are provisional, not
  independently reviewed ground truth; some source text is corrupted or unreviewed.
- Evaluator uses the same verified corpus and BM25 code as the local search CLI,
  verifies evidence against loaded artifact metadata and rejects drift.
- Development, 30 answerable: Hit@3 25/30, Hit@5 29/30, Hit@10 29/30,
  MRR@10 0.7539. Ten of ten out-of-scope questions returned search results.
- Held-out, 7 answerable: Hit@3 6/7, Hit@5 and @10 7/7, MRR@10 0.75.
  Three of three out-of-scope questions returned search results. Held-out set is tiny,
  from the same authors and corpus; these results do not establish product accuracy.
  Result presence is not abstention behavior.
- Human-readable questions: docs/evaluation/benchmark-v1-questions.md.
  Report: docs/evaluation/retrieval-baseline-v1.md. Full benchmark and scorecard:
  knowledge_base/manifests/evaluation_benchmark_v1.json and retrieval_evaluation_v1.json.
- uv run python scripts/evaluate_retrieval.py: exit 0; 739 chunks. Tests for metrics
  first failed at collection before implementation, then passed. Full verification:
  uv run ruff format --check . (98 formatted), uv run ruff check ., uv run mypy src
  tests scripts (44 files), uv run pytest -q (52 passed), uv run python scripts/doctor.py,
  uv run python scripts/audit_dataset.py (43 matching hashes), git diff --check: exit 0.
- Next: independent evidence verification and broader benchmark; implement hybrid
  retrieval and evaluate versus this frozen baseline; avoid treating lexical scores as
  confidence or a relevant-looking result as evidence of answerability.

## Provisional corpus and lexical baseline — 2026-11-15

- User explicitly deferred document review and provisionally accepted all five educational
  versions to proceed with engine development. This is not a content-quality certification.
  See knowledge_base/manifests/education_provisional_acceptance.json.
- Added a local BM25 baseline with Persian normalization and category filtering in
  src/university_rag/retrieval/lexical.py. scripts/search_provisional.py validates source,
  approval, artifact hashes and chunk offsets before searching; output clearly reports
  provisional_unverified. No external calls or generated policy answers are made.
- Fixed platform newline conversion causing artifact digests to differ from written bytes.
  The first local search correctly rejected the inconsistent hashes. Artifacts were then
  rebuilt using exact UTF-8 bytes, and the same search succeeded with source/page references.
- Verification: uv run pytest -q: 51 passed; uv run ruff check . and uv run mypy
  src tests scripts: exit 0; search_provisional.py for a local clearance query: exit 0.
- IMPORTANT: no benchmark, hybrid retrieval, Gemini generation or real API has been
  implemented or proven. OCR and metadata remain provisional, including quarantined
  pages now included under explicit user instruction. Do not claim product readiness.
- Next: finish the independent benchmark and hybrid retrieval, then secure Gemini
  integration, real query API, UI, and pilot checks; do not require repeated document
  approval. A free-tier account/key will eventually be required for live testing.

## Continued page review — 2026-11-15

- User confirmed the review and explicitly directed the agent to proceed without repeated confirmations.
- Added source-hash/page-checked manual correction support and --reviewed-clearance.
  Raw pages remain separately preserved; the clearance artifact remains
  manual_correction_pending_quality_review and is not approved for retrieval.
- Created visual transcription drafts for DOC-EDU-003 page 1 and DOC-EDU-002 page 2
  under knowledge_base/manifests. The latter contains an explicitly labelled description
  of an embedded figure, not a verbatim quote. Both need independent verification before use.
- Visually inspected DOC-EDU-002 page 3 and flagged numeric/payment details for correction.
  Most pages still need review and no full-corpus quality gate has passed.
- uv run pytest tests/unit/test_page_correction.py -q: initially failed at collection
  before implementation; final 4 passed. Full uv run pytest -q: 48 passed.
- uv run ruff format --check ., uv run ruff check ., uv run mypy src tests scripts
  (37 files), uv run python scripts/doctor.py, git diff --check and uv run python
  scripts/prepare_education.py --ocr --reviewed-calendar --reviewed-clearance: exit 0.
- Next: correct and verify page 3 including numbers, verify the two draft pages,
  continue all remaining document pages, then complete benchmark and retrieval stages.

## Review and correction slice — 2026-11-15

- Visually transcribed DOC-EDU-004 page 1 against the local PDF render, including
  the printed date in source order. Stored the source-bound correction separately at
  knowledge_base/manifests/clearance_page1_transcription.json; status remains
  transcribed_pending_independent_check and it has not been applied to the index.
- Visually inspected DOC-EDU-002 page 2: includes registration dates and an embedded
  menu image; flagged correction_required for precise transcription.
- Verification: uv run ruff format --check ., uv run ruff check ., uv run mypy src tests scripts, uv run pytest -q (44 passed), uv run python scripts/doctor.py and git diff --check all exited 0.
- DOC-EDU-003 page 1 remains correction_required. All other unreviewed pages remain
  unreviewed. Continue page-by-page, correcting each before moving on; do not
  represent these two observations as completion of the four-document review.

## Page comparison work — 2026-11-15

- Added scripts/export_page_review.py. It verifies public approval, root containment and
  SHA-256 before rendering 80 approved-source pages alongside raw extracted text at
  local_storage/page-review/index.html; rendering does not approve pages.
- Visually compared DOC-EDU-003 page 1 and DOC-EDU-004 page 1. Both need correction:
  headings/lines and characters are displaced or split, and the clearance date appears
  in reversed component order in extraction. The original master's source mentions
  both non-present registration and physical document submission; preserve the source
  wording and do not resolve the apparent ambiguity by invention.
- Updated only these two page statuses to correction_required. Remaining pages are not
  asserted reviewed. No curated document was approved for indexing.
- Verification: uv run ruff format --check ., uv run ruff check ., uv run mypy src tests scripts, uv run pytest -q (44 passed), uv run python scripts/doctor.py and git diff --check all exited 0; export_page_review.py completed for 80 pages.
- Next: manually correct these pages against their images and review the other 78 pages;
  then validate all five documents before evaluation and retrieval.

## Page review inventory — 2026-11-15

- Added knowledge_base/manifests/education_page_review.json for the four remaining
  documents, binding each review to source SHA-256, origin URL and retrieval time.
- The seven previously visually inspected DOC-EDU-005 pages are classified as
  decorative (4, 10), section titles (23, 45), blank (54, 55), and back cover (56).
  The titles must be preserved in corrected extraction.
- All other pages remain explicitly unreviewed. The inventory is not an extraction
  correction and no document has been released to retrieval.
- Verification: uv run ruff format --check ., uv run ruff check ., uv run mypy src tests scripts, uv run pytest -q (44 passed), uv run python scripts/doctor.py and git diff --check all exited 0 in this session.
- Next: validate remaining pages, preserve sections/tables and apply source-bound
  page corrections with tests; only then construct the benchmark and retrieval.

## Calendar transcription slice — 2026-11-15 (latest)

- User confirmed only the PDF exists and requested transcription plus visual comparison.
- Transcribed all 55 table rows (383 dated cells) and the final footnote from all three
  pages of DOC-EDU-001. Canonical source metadata and raw SHA-256 remain bound to
  the correction. No institutional source was downloaded or changed.
- Date/day/event association is explicit per cell; month/week labels and inline month
  transitions retained. Calendar anomalies are not silently repaired (page 2 contains
  the Revolution holiday text at both 11/21 and 11/22).
- Added strict transcription schema, geometry/weekday/grid validation, source drift
  rejection and 384 physically located, deterministic correction chunks.
- --reviewed-calendar applies the reviewed correction while retaining raw_pages
  and raw_issues. Calendar artifact status is transcription_reviewed. This is NOT
  full-corpus quality approval; other four documents remain pending/quarantined.
- Human-readable table: docs/research/academic-calendar-transcription.md.
  Source-bound data: knowledge_base/manifests/calendar_transcription.json.
  Local adjacent source-row images: local_storage/calendar-review/index.html
  (regenerate with scripts/export_calendar_review.py; artifacts are ignored by Git).
- Verification this slice:
  - uv run pytest tests/unit/test_calendar_transcription.py -q initially failed at
    collection before implementation; final 7 focused tests passed.
  - uv run ruff format --check .: exit 0, 86 files already formatted.
  - uv run ruff check .: exit 0.
  - uv run mypy src tests scripts: exit 0, 34 files.
  - uv run pytest -v: exit 0, 44 passed.
  - uv run python scripts/doctor.py: exit 0.
  - uv run python scripts/audit_dataset.py: exit 0, 43 intact distinct raw files.
  - uv run python scripts/export_calendar_review.py: exit 0, 55 source-row images,
    Markdown and JSON Schema exported; source crops inspected against transcription.
  - uv run python scripts/prepare_education.py --ocr --reviewed-calendar: exit 0;
    calendar 384 chunks, no remaining extraction issues on corrected pages.
  - Repeat command comparison: exit 0, report/artifact hashes unchanged;
    original OCR retained and current transcript digest verified.
  - git diff --check: exit 0.
- No model API calls, paid usage, new service or frontend behavior changes in this slice.
- Next required work: finish full extraction QA for enrollment/clearance/ethics,
  including documented decorative/blank page dispositions; then the 50-question
  evidence benchmark, retrieval, generation and pilot gates. Those are not complete.
- Earlier status entries below are historical when they conflict with this section.

## Current verified execution — 2026-11-15

- Branch: codex/product-foundation. Pre-existing uncommitted work was preserved; no commit or push was made.
- Phase: Product Foundation, stage 0 implemented; stage 1 content approval recorded; stage 2 extraction quality gate not passed.
- User explicitly approved all five DOC-EDU-001..005 manifest versions and chose to retain all five while fixing OCR. This does not waive extraction quality.
- Demo: exact prepared examples and metadata search labelled; no fabricated confidence, SHA verification, hallucination metric or pipeline steps. Catalog cards do not claim page evidence.
- Frontend: automatic offline-answer fallback removed; HTTP/network/malformed responses become visible errors. Browser checks verified prepared scenario, catalog filter and visible React failure after stopping the local server. No claim of full accessibility or console audit.
- Extraction: approved-hash/public-access checks, path containment, PDF/DOCX/HTML adapters, original and normalized text, located deterministic chunks, corrupt/low-text/encoding screening. Snapshot bytes are parsed after hash verification.
- Local fas/eng OCR downloaded from pinned Tesseract revision with provenance. Calendar OCR has date/column errors; ethics decorative pages produce junk OCR. Both remain quarantined. Other three need complete extraction review.
- Canonical current artifacts: tasks/plan.md, tasks/todo.md, education_release_review.json, education_extraction_report.json and docs/development/extraction-quality-review.md.
- Real query endpoint, Gemini generation, hybrid retrieval, 50-question benchmark, pilot and deployment are NOT implemented or certified.
- No live Gemini call, paid consumption, university browsing or portal login occurred. No secrets were read or printed.
- Next: resolve calendar transcription and document page dispositions, complete extraction QA, produce DocumentRecord and benchmark, then retrieval. Do not silently mark current extraction accepted.

### Commands and verified outcomes
- uv run pytest tests/unit/test_demo_transparency.py -q: initially 4 failed, then 4 passed after the correction.
- .venv/Scripts/python.exe -m pytest tests/unit/test_ingestion.py -q: initially missing-module failure before implementation.
- uv run pytest tests/unit/test_ingestion.py -q: 6 passed.
- uv run ruff format --check .: exit 0, 82 files formatted.
- uv run ruff check .: exit 0, all checks passed.
- uv run mypy src tests scripts: exit 0, 31 source files.
- uv run pytest -v: exit 0, 37 passed.
- uv run python scripts/doctor.py: exit 0.
- uv run python scripts/audit_dataset.py: exit 0; all 43 raw files, hashes and schemas valid, zero duplicate hashes.
- npm run build (frontend): exit 0, Vite production build succeeded.
- npm test (frontend): exit 0, 2 tests passed for failed HTTP/network and malformed successful response.
- uv run python scripts/download_ocr_models.py: first raw host connection failed; final pinned official GitHub API download succeeded, exit 0.
- uv run python scripts/prepare_education.py --ocr: exit 0 for execution; output has quarantined/pending review statuses, NOT a quality pass.
- Repeat extraction comparison: exit 0, unchanged report and artifact hashes on second execution.
- git diff --check: exit 0. Untracked additions were inspected separately; ignored raw/model files are local prerequisites.

## Historical snapshot (not current acceptance evidence)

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
   - Root redirect from `/` to `/demo` for immediate presentation usability.

3. **Domain Contracts & Schemas**:
   - Pydantic models in `src/university_rag/domain/schemas.py`: `HealthResponse`, `SourceRecord`, `DocumentRecord`, `Citation`, `AccessLevel`, `AcquisitionStatus`, `PipelineStepTrace`, `QueryRequest`, `QueryResponse`.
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

5. **Stakeholder Interactive Demonstration Package**:
   - **Executive Persian Web Dashboard (`/demo`)**: Responsive RTL single-page web application featuring live query execution, expandable citation cards, visual RAG pipeline telemetry, knowledge base explorer (filtering 43 sources), and clean architecture comparison matrix.
   - **Deterministic Demonstration Engine (`src/university_rag/demo/engine.py`)**:
     - Persian text normalizer standardizing Arabic characters, ZWNJ (`\u200c`), and whitespace.
     - 6 pre-verified golden scenarios covering academic calendar, disciplinary bylaws, special cases commission, graduate talent admission, PhD language exam, and strict zero-hallucination graceful abstention.
     - Dynamic hybrid search across all 43 university documents with latency traces.
   - **REST API Routes (`src/university_rag/api/v1/demo.py`)**: Endpoints for `/demo`, `/api/v1/demo/scenarios`, `/api/v1/demo/stats`, `/api/v1/demo/documents`, and `/api/v1/demo/query`.
   - **Automated Launcher (`scripts/run_demo.py`)**: One-command execution verifying prerequisites, starting Uvicorn, and automatically opening the default browser.
   - **Executive Presentation Guide**: Detailed 10-minute presentation guide, objection handling, and pre-flight checklist documented in `docs/presentation/stakeholder-demo-guide.md`.

6. **System Architecture Specification & Proposal**:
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

# 2. Automated test suite (26 passed across unit & integration suites)
uv run pytest -v

# 3. Linter (Ruff)
uv run ruff check .

# 4. Formatter check (Ruff)
uv run ruff format --check .

# 5. Static type checking (Mypy strict mode across 26 source files)
uv run mypy src tests scripts

# 6. Physical dataset audit & cryptographic integrity check
uv run python scripts/audit_dataset.py

# 7. Stakeholder demonstration launcher
uv run python scripts/run_demo.py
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
## Persian technical presentation report — 2026-11-18

- Product Foundation: created `docs/presentation/technical-report-fa.html`, a standalone RTL stakeholder report covering the current implementation, architecture, data and query flow, evaluation limitations, deployment, and university CMS integration options and questions. Existing changes were preserved; no university website access or deployment occurred.
- Verification: `uv run ruff format --check .` (121 files), `uv run ruff check .`, `uv run mypy src tests scripts` (62 files), `uv run pytest -q` (97 passed), and `uv run python scripts/doctor.py` all exited 0. A BeautifulSoup check found 15 report sections and no broken local or fragment links. `git diff --check` exited 0 with existing line-ending warnings.
- Constraints: source quality review, independent evaluation, production security, university CMS details and pilot approval remain open. Next: obtain university integration answers and continue staged development per `tasks/plan.md`.
