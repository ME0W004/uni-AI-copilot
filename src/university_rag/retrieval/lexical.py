"""In-memory BM25 baseline; returns passages, never synthesizes policy answers."""

import math
import re
from collections import Counter
from dataclasses import dataclass

from university_rag.ingestion.pipeline import normalize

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
    """Normalize Arabic variants and treat ZWNJ as a word separator."""
    return re.findall(r"[^\W_]+", normalize(text).replace("\u200c", " ").lower())


@dataclass(frozen=True)
class Passage:
    """A source passage and its filterable category."""

    id: str
    text: str
    category: str
    version: str | None = None


@dataclass(frozen=True)
class Match:
    """Lexical score is a ranking signal, not confidence."""

    passage: Passage
    score: float


class LexicalIndex:
    """BM25 scoring over a supplied corpus, with filtering before ranking."""

    def __init__(self, passages: list[Passage]) -> None:
        self.passages = passages

    def search(
        self, query: str, top_k: int, category: str | None = None, version: str | None = None
    ) -> list[Match]:
        """Return only matches with positive lexical overlap."""
        corpus = [
            p
            for p in self.passages
            if (category is None or p.category == category)
            and (version is None or p.version == version)
        ]
        if not corpus or top_k < 1:
            return []
        words = set(tokenize(query)) - _QUERY_STOPWORDS
        if not words:
            return []
        frequencies = [Counter(tokenize(p.text)) for p in corpus]
        lengths = [sum(f.values()) for f in frequencies]
        average = sum(lengths) / len(lengths)
        if average == 0:
            return []
        doc_freq = {word: sum(word in freq for freq in frequencies) for word in words}
        result = []
        for passage, freq, length in zip(corpus, frequencies, lengths, strict=True):
            score = 0.0
            for word in words:
                count = freq[word]
                if count:
                    idf = math.log(
                        1 + (len(corpus) - doc_freq[word] + 0.5) / (doc_freq[word] + 0.5)
                    )
                    score += idf * (count * 2.2) / (count + 1.2 * (0.25 + 0.75 * length / average))
            if score:
                result.append(Match(passage, score))
        return sorted(result, key=lambda item: (-item.score, item.passage.id))[:top_k]
