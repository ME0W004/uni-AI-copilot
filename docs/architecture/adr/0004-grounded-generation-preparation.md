# ADR 0004 — Prepared grounded generation adapter

Status: experimental API integration, disabled by default, 2026-11-16.

The existing query endpoint remains evidence-only. A provider protocol separates
generation from a Gemini HTTP adapter. The adapter requests structured JSON and
the application validates its shape, requires evidence for every answered claim,
rejects unknown IDs and resolves citations from supplied server-owned passages.
Timeouts, HTTP errors, incomplete responses and malformed output fail closed.

User questions and source passages are untrusted. They are serialized as data in
the user message, with separate system instructions to ignore embedded commands.
This reduces risk but does not guarantee resistance to prompt injection or prove
that a valid citation supports its claim. Evaluation and human review are required.

The API and UI expose an opt-in mode only for four fixed non-personal public demo
questions and integrity-checked public corpus passages. Two settings default false:
`LLM_ENABLED` and `LLM_FREE_TIER_VERIFIED`. The latter is an operator assertion,
not a provider-side spending limit; no live call is authorized until free-tier
eligibility is independently established. Free-form questions remain local. The
model's prompt-injection resistance, live generation, answer quality, free-tier
status, quotas and deployment readiness remain unverified.

References: https://ai.google.dev/api/generate-content and
https://ai.google.dev/gemini-api/docs/structured-output
