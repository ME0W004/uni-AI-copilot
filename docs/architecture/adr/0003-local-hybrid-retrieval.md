# ADR 0003 — Local experimental hybrid retrieval

Status: accepted for evaluation only, 2026-11-15.

Context: BM25 is the working provisional baseline. Evaluate dense search without
sending university documents to an external embedding service or requiring Docker.

Decision: local FastEmbed multilingual MiniLM ONNX embeddings, 384 dimensions,
and Qdrant client in-memory mode. Both run within the process. Fuse BM25 and
dense rankings with equal reciprocal-rank fusion, k=60 and 20 candidates per
side. Filters for category and source version run before ranking. Model adapter
and ranked search are protocols; Qdrant remains an infrastructure adapter.
No scores are calibrated confidence. No automatic fallback masks model errors.

Alternatives: hosted embedding APIs send data externally and depend on free-tier
availability; a Qdrant server adds operational requirements unnecessary for this
experiment. Model multilingual-e5-large is substantially larger. No cross-encoder
is enabled. The local model truncates inputs to 128 tokens.

Consequences: the index is ephemeral and rebuilt on each CLI invocation, so this
is not a production persistence or deployment solution. Model weights must be
downloaded once and cached. Report records model revision and file hashes, package
versions and benchmark hashes; repeatable deployment needs pinned verified weights.
Corpus content is provisionally approved and OCR may be wrong. The measured hybrid
configuration underperforms BM25 on the current benchmark, so BM25 remains default.

References:
https://qdrant.github.io/fastembed/examples/Supported_Models/
https://huggingface.co/Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q
https://qdrant.github.io/fastembed/
