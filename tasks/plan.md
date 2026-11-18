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
