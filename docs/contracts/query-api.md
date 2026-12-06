# Provisional evidence query

POST /api/v1/query accepts query, optional category_filter, top_k (1–10), and
`mode` (`evidence` by default; `generate` is an opt-in experimental path).
It searches the integrity-checked provisional BM25 corpus and returns request_id,
status (evidence_only or no_evidence), answer, provisional=true and citations.
Citations contain chunk ID, title, URL, version, page, excerpt and extraction method.
They are matches, not certified answers. confidence remains null and abstention true.
If the corpus is unavailable or invalid, HTTP 503 is returned; no fallback is invented.

The `generate` mode accepts free-form questions (2–1000 characters) with
`external_processing_consent=true`. Without consent HTTP 422 is returned before
retrieval or any provider call. The UI explicitly discloses sending questions and
public excerpts to OpenRouter and its upstream provider; generation remains opt-in.
The corpus contains five provisionally accepted educational sources and five
extraction-reviewed public HTML notices. Notice citations use page_number=null.
The four newly approved student PDFs remain quarantined pending OCR review.
Extraction acceptance is bound to source and artifact hashes; it does not certify currency.
No lexical matches returns insufficient_evidence without calling the provider.
Positive lexical overlap alone does not establish sufficient evidence; the model
must abstain on unrelated evidence, ambiguity or conflict. This is not a guarantee
of semantic correctness. Confidence remains null and provisional remains true.

`LLM_ENABLED` must be true. OpenRouter permits only `particle-ai/particle-1:free`
and requests zero maximum prices. Gemini also requires `LLM_FREE_TIER_VERIFIED`.
Server-owned citation IDs are validated; malformed outputs fail closed with HTTP 503.

OpenRouter requires the key in `LLM_API_KEY`; local `.env` requires a key. Limited live generation succeeded on three public
demo questions; answer quality and citation support are not independently certified. Credentials must not be
logged or committed. Provider and model errors remain visible as failures.

## Query normalization — 2026-11-18
BM25 removes a fixed set of Persian function words from query terms only. Source
text, citations, dates and negations remain intact. This is a development-tuned
retrieval change, not calibrated answer confidence or an independent quality pass.

## Prepared suggestions — 2026-11-18
The UI sets prepared_example=true for exact matches to its four visible suggestion
questions (also when typed). Server returns status=prepared_example after a 0.9-second
presentation pause, with real corpus-resolved citations and confidence=null. This is
an actual local HTTP request but no LLM call. Unknown examples return 422; unavailable
or changed corpus evidence returns 503. Normal questions retain the existing route;
prepared responses never serve as fallback for model or network errors.
