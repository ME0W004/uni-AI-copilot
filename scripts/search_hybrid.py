"""Run provisional local hybrid retrieval with traceable source locations."""

import argparse
import json
from pathlib import Path

from university_rag.retrieval.corpus import load_corpus
from university_rag.retrieval.embeddings import LocalEmbedding
from university_rag.retrieval.hybrid import HybridIndex
from university_rag.retrieval.lexical import LexicalIndex
from university_rag.storage.qdrant import DenseIndex


def main() -> None:
    """Build the local in-memory index and return provisional ranked passages."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=5, choices=range(1, 11))
    parser.add_argument("--category")
    parser.add_argument("--version")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    corpus, locations = load_corpus(root)
    dense = DenseIndex(corpus, LocalEmbedding())
    try:
        matches = HybridIndex(LexicalIndex(corpus), dense).search(
            args.query, args.top_k, args.category, args.version
        )
        print(
            json.dumps(
                {
                    "status": "provisional_unverified",
                    "method": "bm25_qdrant_rrf",
                    "matches": [
                        {**locations[m.passage.id], "chunk_id": m.passage.id, "rrf_score": m.score}
                        for m in matches
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    finally:
        dense.close()


if __name__ == "__main__":
    main()
