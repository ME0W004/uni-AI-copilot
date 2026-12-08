"""Pre-computed inverted-index BM25 retriever with disk persistence and pre-filtering."""

import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from university_rag.ingestion.pipeline import normalize_digits_ascii

# Query-only function words; retain negations, conditions, dates and source text.
_QUERY_STOPWORDS = frozenset(
    {
        "از",
        "به",
        "در",
        "با",
        "و",
        "یا",
        "را",
        "برای",
        "است",
        "هست",
        "چه",
        "چگونه",
        "چطور",
        "آیا",
        "که",
        "این",
        "آن",
        "می",
        "شود",
        "کنم",
        "باید",
        "های",
        "ها",
    }
)


def tokenize(text: str) -> list[str]:
    """Normalize Arabic variants, unify digits, and treat ZWNJ as a word separator."""
    normalized = normalize_digits_ascii(text).replace("\u200c", " ").lower()
    return re.findall(r"[^\W_]+", normalized)


@dataclass(frozen=True)
class Passage:
    """A source passage and its filterable category."""

    id: str
    text: str
    category: str
    version: str | None = None


@dataclass(frozen=True)
class Match:
    """Ranking score is a retrieval signal, not a calibrated probability."""

    passage: Passage
    score: float


class LexicalIndex:
    """Inverted-index BM25 scoring with pre-filtering before ranking and JSON persistence."""

    def __init__(
        self,
        passages: list[Passage],
        *,
        _precomputed: tuple[dict[str, list[tuple[int, int]]], list[int]] | None = None,
    ) -> None:
        self.passages = list(passages)
        if _precomputed is not None:
            self._postings, self._doc_lengths = _precomputed
        else:
            postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
            doc_lengths: list[int] = []
            for idx, passage in enumerate(self.passages):
                freq = Counter(tokenize(passage.text))
                doc_lengths.append(sum(freq.values()))
                for term, count in freq.items():
                    postings[term].append((idx, count))
            self._postings = dict(postings)
            self._doc_lengths = doc_lengths
        total_len = sum(self._doc_lengths)
        self._avg_len = total_len / len(self.passages) if self.passages else 0.0

    def save(self, path: Path) -> None:
        """Persist passages and pre-computed inverted index to JSON."""
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 2,
            "passages": [
                {
                    "id": p.id,
                    "text": p.text,
                    "category": p.category,
                    "version": p.version,
                }
                for p in self.passages
            ],
            "doc_lengths": self._doc_lengths,
            "postings": self._postings,
        }
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "LexicalIndex":
        """Load a pre-computed index without re-tokenizing the corpus."""
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        passages = [
            Passage(
                id=str(item["id"]),
                text=str(item["text"]),
                category=str(item["category"]),
                version=str(item["version"]) if item.get("version") is not None else None,
            )
            for item in data["passages"]
        ]
        doc_lengths = [int(length) for length in data["doc_lengths"]]
        postings: dict[str, list[tuple[int, int]]] = {
            str(term): [(int(pair[0]), int(pair[1])) for pair in entries]
            for term, entries in data["postings"].items()
        }
        return cls(passages, _precomputed=(postings, doc_lengths))

    def search(
        self, query: str, top_k: int, category: str | None = None, version: str | None = None
    ) -> list[Match]:
        """Return only matches with positive lexical overlap."""
        if not self.passages or top_k < 1:
            return []
        words = set(tokenize(query)) - _QUERY_STOPWORDS
        if not words:
            return []

        if category is None and version is None:
            allowed: set[int] | None = None
            n_docs = len(self.passages)
            average = self._avg_len
        else:
            allowed = {
                idx
                for idx, p in enumerate(self.passages)
                if (category is None or p.category == category)
                and (version is None or p.version == version)
            }
            n_docs = len(allowed)
            if n_docs == 0:
                return []
            average = sum(self._doc_lengths[idx] for idx in allowed) / n_docs

        if average == 0:
            return []

        scores: dict[int, float] = defaultdict(float)
        for word in words:
            raw_postings = self._postings.get(word)
            if not raw_postings:
                continue
            entries = (
                raw_postings
                if allowed is None
                else [(idx, count) for idx, count in raw_postings if idx in allowed]
            )
            df = len(entries)
            if df == 0:
                continue
            idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
            for idx, count in entries:
                length = self._doc_lengths[idx]
                scores[idx] += (
                    idf * (count * 2.2) / (count + 1.2 * (0.25 + 0.75 * length / average))
                )

        if not scores:
            return []
        ranked = [Match(self.passages[idx], score) for idx, score in scores.items() if score > 0]
        return sorted(ranked, key=lambda item: (-item.score, item.passage.id))[:top_k]
