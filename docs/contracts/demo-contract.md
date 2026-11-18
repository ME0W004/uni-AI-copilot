# Demo query contract — 2026-11-15

POST /api/v1/demo/query remains a demonstration endpoint.
response_mode is prepared_demo (exact sample lookup) or metadata_search.
confidence is nullable and is null until there is a calibrated estimate.
Citation confidence and page fields are null for prepared catalog reference cards.
Metadata matches never populate citations and do not certify the absence of a university policy.
pipeline_trace contains only steps executed and measured in this request.
Stats return null for unmeasured hallucination and runtime SHA verification percentages.

This corrects previously misleading demo behavior. Frontend clients must accept null
confidence and display HTTP, timeout, network and malformed-payload failures as errors.
There is no automatic offline-answer fallback. The real /api/v1/query route is not yet
implemented; it must be separate and gated on extraction and retrieval quality.

Extraction artifacts preserve raw source SHA-256, page number, original extracted text,
normalized search text, stable chunk ID and original-page character offsets.
OCR retains native extraction separately and records its method. OCR text is not verified
evidence until visual review. Raw source files are never rewritten.


## Reviewed calendar evidence
CalendarTranscription is a separately validated source-bound artifact, with JSON Schema in
calendar-transcription.schema.json. Its date strings are literal printed values, not computed dates.
Calendar chunks carry extraction_method=manual_transcription and bbox (PDF points).
Their original_text and offsets refer to the flattened reviewed page text. They are not byte
offsets into the PDF or raw OCR. raw_pages retains the native/OCR page data separately.
Chunk IDs include source hash, physical location and transcribed value so a corrected cell
changes its ID. A raw source hash or canonical metadata mismatch prevents application.
The explicit --reviewed-calendar switch applies corrections; ordinary extraction remains available.
transcription_reviewed certifies this transcription step, not full-corpus readiness or LLM quality.

Manual page corrections are applied with --reviewed-clearance only after document ID, source hash, page number and public source URL are validated. raw_pages retains original extraction; corrected chunks identify their manual method and content-dependent ID. The resulting status remains manual_correction_pending_quality_review. Other reviewed page drafts are not yet applied.
