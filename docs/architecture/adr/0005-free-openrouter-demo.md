# ADR 0005 — Free OpenRouter model for the experimental demo

Status: revised after limited live verification, 2026-11-16.

The user selected OpenRouter as the initial provider. The default local demo model
is `baidu/ernie-5.5-flash-preview:free`, found in OpenRouter's public models API
with zero prompt and completion prices on 2026-11-16. It returned a grounded Persian
answer in a live test, but two calendar questions resulted in abstention and another
hit the output limit. Quality and availability require further testing. The original
Gemma free models returned provider capacity errors during this check.

The provider is behind the existing AnswerProvider interface and enforces this exact
model ID. No automatic model fallback is configured; requests include provider
maximum prices of zero for prompt, completion and per-request pricing. API errors,
incomplete messages, malformed JSON and unknown evidence identities fail closed.
JSON mode does not enforce a schema, so validation is performed by the server.

The local `.env` is configured for the model with an empty key; `.env.example` stays
disabled. Only the four fixed non-personal questions and integrity-checked public
passages may be sent. OpenRouter and its upstream providers receive that data and
may apply their own retention or training policies; do not send personal data.
Availability, privacy settings, rate limits, and free-model pricing may change.
Live requests and answer quality remain unverified until a key is provided.

References:
- https://openrouter.ai/baidu/ernie-5.5-flash-preview:free
- https://openrouter.ai/docs/guides/routing/provider-selection
- https://openrouter.ai/collections/free-models
