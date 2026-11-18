# ADR 0002 — Approved educational extraction

Status: accepted for local development, 2026-11-15.

Context: The user authorized moving beyond Phase 01 and approved DOC-EDU-001 through
DOC-EDU-005 on their exact manifest hashes. Source approval does not certify extraction.

Decision: retain the modular monolith. Use PyMuPDF 1.x, python-docx and BeautifulSoup
as local parsing adapters; domain chunk locations retain raw page offsets and original
text alongside normalization. No institutional fetching. Local OCR is opt-in and was explicitly requested by the user. Hash drift and paths outside
raw storage are rejected. Failed or questionable extraction is quarantined. Artifacts
are deterministic and local; they do not become an answer index automatically.

Alternatives: whole-document prompting loses traceability; silently accepting broken
extraction violates the evidence contract. OCR output always requires verification and is never auto-published.

Consequences: downstream retrieval is gated on extraction review. PDF tables and RTL
reading order require visual validation, even when basic text screening passes.
PyMuPDF's AGPL/commercial license must be reconciled with distribution terms before
shipping a deployment artifact; the existing MIT label does not license dependencies.

References: https://pymupdf.readthedocs.io/en/latest/recipes-text.html ;
https://python-docx.readthedocs.io/en/latest/user/quickstart.html ;
https://www.crummy.com/software/BeautifulSoup/bs4/doc/

OCR uses pinned Tesseract fas/eng weights with source URLs, retrieval timestamps and SHA-256 in ocr_model_manifest.json. Failed full-page calendar OCR demonstrates why text length alone cannot certify extraction.


Calendar correction amendment (2026-11-15): after the user confirmed only the PDF was
available, the assistant visually transcribed all three calendar grids and the final caveat.
Keep this correction separate from native/OCR pages and bind it to canonical source metadata
and SHA-256. It is opt-in during preparation, retains approximate physical cell boxes,
and preserves source inconsistencies instead of guessing repairs. This introduces no new
external service or storage engine. Other documents remain behind their existing review gate.
