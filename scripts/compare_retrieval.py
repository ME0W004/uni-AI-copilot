"""Compare BM25 and local Qdrant/RRF on exactly the same provisional benchmark."""

import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from evaluate_retrieval import validate_benchmark

from university_rag.evaluation.retrieval import evaluate
from university_rag.retrieval.corpus import load_corpus
from university_rag.retrieval.embeddings import LocalEmbedding
from university_rag.retrieval.hybrid import HybridIndex
from university_rag.retrieval.lexical import LexicalIndex
from university_rag.storage.qdrant import DenseIndex


def digest(path: Path) -> str:
    """Hash files in bounded memory, including the local model weights."""
    h = hashlib.sha256()
    with path.open("rb") as file:
        while data := file.read(1024 * 1024):
            h.update(data)
    return h.hexdigest()


def main() -> None:
    """Build an ephemeral local index, then evaluate both methods on each split."""
    root = Path(__file__).resolve().parent.parent
    manifests = root / "knowledge_base/manifests"
    benchmark_path = manifests / "evaluation_benchmark_v1.json"
    benchmark = json.loads(benchmark_path.read_text(encoding="utf-8"))
    corpus, locations = load_corpus(root)
    validate_benchmark(corpus, locations, benchmark)
    print(
        f"Loaded {len(corpus)} provisional passages; loading local embedding model...", flush=True
    )
    embedder = LocalEmbedding()
    # FastEmbed 0.9 exposes the resolved snapshot path via its ONNX model wrapper.
    resolved = getattr(embedder.model.model, "_model_dir", None)
    if not isinstance(resolved, (str, Path)):
        raise ValueError("cannot identify loaded model snapshot")
    snapshot = Path(resolved)
    model_files = {
        str(path.relative_to(snapshot)): digest(path)
        for path in sorted(snapshot.rglob("*"))
        if path.is_file()
    }
    if not model_files or "model_optimized.onnx" not in model_files:
        raise ValueError("cannot fingerprint loaded model")
    print("Embedding corpus and building in-memory Qdrant...", flush=True)
    dense = DenseIndex(corpus, embedder)
    try:
        lexical = LexicalIndex(corpus)
        hybrid = HybridIndex(lexical, dense, candidate_k=20, rrf_k=60)
        results = {}
        for split in ("development", "held_out"):
            questions = [q for q in benchmark["questions"] if q["split"] == split]
            print(f"Evaluating {split}: {len(questions)} questions...", flush=True)
            results[split] = {
                "bm25": evaluate(lexical, questions),
                "hybrid": evaluate(hybrid, questions),
            }
        result = {
            "status": "provisional_not_independently_validated",
            "benchmark_sha256": digest(benchmark_path),
            "artifact_report_sha256": digest(manifests / "education_extraction_report.json"),
            "corpus_chunks": len(corpus),
            "model": {
                "name": embedder.model_name,
                "repository": "Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q",
                "snapshot": snapshot.name,
                "files_sha256": model_files,
                "dimension": embedder.dimension,
                "max_tokens": 128,
            },
            "versions": {
                "fastembed": version("fastembed"),
                "qdrant_client": version("qdrant-client"),
            },
            "configuration": {
                "qdrant": "in-memory",
                "distance": "cosine",
                "rrf_k": 60,
                "candidate_k": 20,
                "reranker": False,
            },
            "limitations": "Provisional corpus and gold labels; model truncates input to 128 tokens; nonempty results are not answerability or abstention metrics; MRR@10.",
            "splits": results,
        }
        target = manifests / "hybrid_comparison_v1.json"
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            json.dumps(
                {
                    split: {
                        method: {k: v for k, v in metrics.items() if k != "details"}
                        for method, metrics in methods.items()
                    }
                    for split, methods in results.items()
                },
                indent=2,
            ),
            flush=True,
        )
        print(f"Saved comparison to {target}", flush=True)
    finally:
        dense.close()


if __name__ == "__main__":
    main()
