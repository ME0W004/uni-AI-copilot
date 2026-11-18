"""Run a versioned provisional retrieval benchmark locally."""

import hashlib
import json
from pathlib import Path
from typing import Any

from university_rag.evaluation.retrieval import evaluate
from university_rag.retrieval.corpus import load_corpus
from university_rag.retrieval.lexical import LexicalIndex, Passage


def validate_benchmark(
    corpus: list[Passage], locations: dict[str, dict[str, object]], benchmark: dict[str, Any]
) -> None:
    """Fail closed when benchmark evidence no longer matches the current corpus."""
    if len({item.id for item in corpus}) != len(corpus):
        raise ValueError("duplicate chunk IDs")
    for case in benchmark["questions"]:
        for gold in case["gold_evidence"]:
            actual = locations.get(gold["chunk_id"])
            if not actual or any(
                actual[key] != gold[other]
                for key, other in (
                    ("document_id", "document_id"),
                    ("source_sha256", "source_sha256"),
                    ("page", "page"),
                    ("excerpt", "excerpt"),
                    ("method", "extraction_method"),
                )
            ):
                raise ValueError(f"gold evidence drift: {case['id']}")


def main() -> None:
    """Verify every gold chunk against the actual corpus before measuring."""
    root = Path(__file__).resolve().parent.parent
    manifest = root / "knowledge_base/manifests"
    benchmark_path = manifest / "evaluation_benchmark_v1.json"
    benchmark_bytes = benchmark_path.read_bytes()
    benchmark = json.loads(benchmark_bytes)
    corpus, locations = load_corpus(root)
    validate_benchmark(corpus, locations, benchmark)
    index = LexicalIndex(corpus)
    results: dict[str, Any] = {
        "benchmark_sha256": hashlib.sha256(benchmark_bytes).hexdigest(),
        "artifact_report_sha256": hashlib.sha256(
            (manifest / "education_extraction_report.json").read_bytes()
        ).hexdigest(),
        "status": "provisional_not_independently_validated",
        "limitations": "Gold chunks derived from provisional extractions; negative query result counts are not abstention accuracy; MRR is truncated at 10.",
        "corpus_chunks": len(corpus),
        "splits": {
            split: evaluate(index, [q for q in benchmark["questions"] if q["split"] == split])
            for split in ("development", "held_out")
        },
    }
    (manifest / "retrieval_evaluation_v1.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "corpus_chunks": len(corpus),
                "splits": {
                    k: {key: value for key, value in v.items() if key != "details"}
                    for k, v in results["splits"].items()
                },
            },
            ensure_ascii=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
