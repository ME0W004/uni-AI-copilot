# Provisional evidence query

POST /api/v1/query accepts query, optional category_filter, top_k (1–10), and
`mode` (`evidence` by default; `generate` is an opt-in experimental path).
It searches the integrity-checked provisional BM25 corpus and returns request_id,
status (evidence_only or no_evidence), answer, provisional=true and citations.
Citations contain chunk ID, title, URL, version, page, excerpt and extraction method.
They are matches, not certified answers. confidence remains null and abstention true.
If the corpus is unavailable or invalid, HTTP 503 is returned; no fallback is invented.

The `generate` mode accepts only four fixed, public,
non-personal demonstration questions. Only integrity-checked public corpus passages
and the selected fixed question are passed to the provider. `LLM_ENABLED` must be
true. OpenRouter permits only `particle-ai/particle-1:free` and requests zero maximum
prices. For Gemini, `LLM_FREE_TIER_VERIFIED` must also be true; this is an operator
assertion, not an automatic billing guarantee or spending cap. Generated
claims have server-owned citation numbers; unknown IDs or malformed responses fail
with HTTP 503. A valid citation does not establish semantic support.

OpenRouter requires the key in `LLM_API_KEY`; local `.env` requires a key. Limited live generation succeeded on three public
demo questions; answer quality and citation support are not independently certified. Credentials must not be
logged or committed. Provider and model errors remain visible as failures.
