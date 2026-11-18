"""Exercise lexical ranking with neutral, non-institutional sample text."""

from university_rag.retrieval.lexical import LexicalIndex, Passage


def test_persian_normalization_and_filtering() -> None:
    index = LexicalIndex(
        [
            Passage(id="1", text="دانشكده فني آزمون", category="education"),
            Passage(id="2", text="آزمون گروه پژوهشی", category="research"),
        ]
    )
    assert [r.passage.id for r in index.search("دانشکده فنی", 5)] == ["1"]
    assert [r.passage.id for r in index.search("آزمون", 5, "research")] == ["2"]
    assert index.search("واژه نامرتبط", 5) == []


def test_more_relevant_passage_ranks_first() -> None:
    index = LexicalIndex(
        [
            Passage(id="1", text="سیب گلابی", category="a"),
            Passage(id="2", text="سیب سیب سیب", category="a"),
        ]
    )
    assert index.search("سیب", 1)[0].passage.id == "2"
