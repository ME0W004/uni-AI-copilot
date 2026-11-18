"""Search local provisional passages; no external model or network is used."""

import argparse
import json
from pathlib import Path

from university_rag.retrieval.corpus import load_corpus
from university_rag.retrieval.lexical import LexicalIndex


def main() -> None:
    """Search the verified local provisional corpus."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=5, choices=range(1, 11))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    passages, locations = load_corpus(root)
    matches = LexicalIndex(passages).search(args.query, args.top_k)
    print(
        json.dumps(
            {
                "status": "provisional_unverified",
                "matches": [
                    {**locations[m.passage.id], "chunk_id": m.passage.id, "bm25_score": m.score}
                    for m in matches
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
