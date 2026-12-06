# Product execution checklist
- [x] Create codex/product-foundation branch preserving existing changes.
- [x] Add regression tests exposing fake demo telemetry and metrics.
- [x] Label prepared scenarios and metadata search; remove fabricated telemetry.
- [x] Stop automatic offline answer fallback and surface HTTP/network errors.
- [x] Replace misleading presentation dashboard with honest catalog/example view.
- [x] Stage 0 build and browser checks completed; final combined quality checks recorded in handoff.
- [x] Prepare source review and gap dispositions.
- [x] User approved all five selected source versions.
- [x] Resolve calendar via visually checked, source-bound full grid transcription.
- [ ] Detailed document review deferred by user; provisional approval recorded for all five.
- [x] Build and run a provisional 50-question benchmark (20% held out).
- [ ] Independently review benchmark evidence and complete final quality evaluation.
- [x] Implement local PDF/DOCX/HTML extraction, normalization and located chunks.
- [x] Run opt-in local Persian/English OCR with pinned weights and provenance.
- [x] Preserve original OCR alongside corrected calendar cells and physical locations.
- [ ] Verify complete five-document extraction before indexing.
- [x] Implement and smoke-test provisional local BM25 baseline.
- [x] Implement local embeddings, in-memory Qdrant and RRF comparison.
- [ ] Improve hybrid retrieval: initial Hit@5 25/30 is below 85% gate; BM25 remains default.
- [ ] Gemini structured generation and independent citation validation.
- [ ] Real query API, React integration and failure handling.
- [ ] Held-out quality gates, restore verification and limited pilot.

## Operational local release — 2026-11-18
- [x] Remove four-question generation restriction with explicit external-processing consent.
- [x] Test free-form API, missing consent and no-evidence behavior; update React consent UI.
- [x] Record user approval of nine hash-bound student source versions.
- [x] Extract nine local sources into separate review-only artifacts.
- [ ] Correct and independently review five educational documents and new student sources.
- [ ] Admit only quality-reviewed student sources into query corpus (not yet indexed).
- [ ] Resolve current OpenRouter HTTP 403 affecting both catalog and key routes.
- [ ] Independent 50-question evaluation, browser QA and backup/restore; pilot gates not passed.

## Local continuation with model tests deferred — 2026-11-18
- [x] Add opt-in student OCR using hash-verified local fas/eng weights.
- [x] Run OCR for approved student PDFs; preserve native text and OCR method provenance.
- [x] Review and admit five short HTML notices with source/artifact-bound acceptance.
- [x] Support null page numbers for HTML citations in generation evidence.
- [x] Snapshot knowledge data and restore to a temporary directory: 108 files verified,
      746 passages loaded. Snapshot taken during preparation, before final OCR completion.
- [x] Run prior 50-question benchmark against expanded corpus as regression only.
- [ ] Review/correct four student PDFs (590 prepared chunks remain quarantined).
- [ ] Resolve ranking regression: development MRR .7483 below .75 gate.
- [ ] Independent semantic evaluation and browser QA; model live test deferred by user.

## Retrieval and running local demo — 2026-11-18
- [x] Query-only function-word filtering: development MRR .7734 / Hit@5 .8667;
      lower Hit@5 than previous baseline recorded, not an independent evaluation.
- [x] Live key/model smoke succeeds; repeat clearance answer inconsistent.
- [x] Run localhost server and verify health, chat and live generation routes.
- [ ] Independent quality evaluation, PDF review and visual browser QA remain.
