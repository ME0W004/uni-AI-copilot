"""Grounded output must reference supplied evidence, not model-invented sources."""

import pytest

from university_rag.generation.contract import Evidence, InvalidModelOutputError, validate_answer


def test_answer_citations_are_resolved_from_server_evidence() -> None:
    evidence = [Evidence(id="p1", text="متن سند", document_id="doc", page=2)]
    result = validate_answer(
        '{"status":"answered","claims":[{"text":"پاسخ", "evidence_ids":["p1"]}]}',
        evidence,
    )
    assert result.claims[0].citations[0] == evidence[0]


@pytest.mark.parametrize(
    "output",
    [
        '{"status":"answered","claims":[{"text":"جواب", "evidence_ids":["fake"]}]}',
        '{"status":"answered","claims":[{"text":"جواب", "evidence_ids":[]}]}',
        '{"status":"answered","claims":[]}',
        '{"status":"insufficient_evidence","claims":[{"text":"جواب", "evidence_ids":["p1"]}]}',
        '{"status":"answered","claims":[{"text":"جواب", '
        '"evidence_ids":["p1"], "source":"ساختگی"}]}',
        "invalid",
    ],
)
def test_invalid_or_fabricated_output_is_rejected(output: str) -> None:
    with pytest.raises(InvalidModelOutputError):
        validate_answer(output, [Evidence(id="p1", text="متن", document_id="doc", page=1)])


def test_abstention_has_no_claims() -> None:
    result = validate_answer('{"status":"insufficient_evidence","claims":[]}', [])
    assert result.status == "insufficient_evidence"
    assert result.claims == []
