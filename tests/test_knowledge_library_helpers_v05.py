"""Pure tests for v0.5 knowledge-library validation helpers.

Load the helper module directly so this small test suite does not require the
Flask application package to be imported.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "app" / "knowledge_library.py"
SPEC = spec_from_file_location("tdp_knowledge_library_helpers", MODULE_PATH)
knowledge = module_from_spec(SPEC)
SPEC.loader.exec_module(knowledge)


def test_public_http_url_validation():
    assert knowledge.safe_public_http_url("https://www.gutenberg.org/book/123")
    assert knowledge.safe_public_http_url("http://example.org/path")
    assert not knowledge.safe_public_http_url("javascript:alert(1)")
    assert not knowledge.safe_public_http_url("file:///etc/passwd")
    assert not knowledge.safe_public_http_url("https://user:secret@example.org")
    assert not knowledge.safe_public_http_url("not a url")


def test_relation_payload_accepts_supported_evidence():
    payload = {
        "left_type": "philosopher", "left_id": 1,
        "right_type": "concept", "right_id": 8,
        "relation_type": "parallel", "title": "Kemiripan konseptual",
        "description": "Kemiripan ini tidak menyatakan pengaruh historis.",
        "evidence_excerpt": "A sufficiently long verbatim excerpt from a source text.",
        "source_url": "https://example.org/source", "source_title": "Primary source",
    }
    clean = knowledge.validate_relation_payload(payload)
    assert clean["relation_type"] == "parallel"
    assert clean["left_id"] == 1
    assert clean["source_url"].startswith("https://")


def test_relation_payload_rejects_same_endpoint_and_bad_excerpt():
    base = {
        "left_type": "philosopher", "left_id": 1,
        "right_type": "philosopher", "right_id": 1,
        "relation_type": "influence", "title": "Same entity",
        "description": "", "evidence_excerpt": "Too short",
        "source_url": "https://example.org/source", "source_title": "Source",
    }
    try:
        knowledge.validate_relation_payload(base)
    except ValueError as exc:
        assert "entitas yang sama" in str(exc)
    else:
        raise AssertionError("same endpoint must be rejected")


def test_timeline_payload_accepts_bce_and_range():
    payload = {
        "philosopher_id": 4, "concept_id": "", "year_start": -384,
        "year_end": -322, "date_precision": "approximate",
        "event_type": "life", "title": "Kehidupan Aristoteles",
        "description": "Rentang kehidupan yang didukung sumber.",
        "evidence_excerpt": "The biography excerpt is long enough to be checked exactly.",
        "source_url": "https://example.org/biography", "source_title": "Biography",
    }
    clean = knowledge.validate_timeline_payload(payload)
    assert clean["year_start"] == -384
    assert clean["year_end"] == -322


def test_timeline_payload_rejects_reverse_year_range():
    payload = {
        "philosopher_id": 2, "year_start": 300, "year_end": 200,
        "date_precision": "range", "event_type": "work", "title": "Test",
        "description": "", "evidence_excerpt": "An excerpt long enough to satisfy the minimum length.",
        "source_url": "https://example.org/work",
    }
    try:
        knowledge.validate_timeline_payload(payload)
    except ValueError as exc:
        assert "tahun akhir" in str(exc).lower()
    else:
        raise AssertionError("reverse year range must be rejected")


def test_comparison_drops_factual_claims_without_valid_source_indexes():
    sources = [{"index": 1, "url": "https://example.org/a"}, {"index": 2, "url": "https://example.org/b"}]
    result = knowledge.validate_comparison_result({
        "overview": "Perbandingan ringkas.",
        "historical_facts": [
            {"claim": "Didukung sumber pertama.", "source_indexes": [1]},
            {"claim": "Tidak memiliki rujukan.", "source_indexes": []},
            {"claim": "Nomor sumber tidak valid.", "source_indexes": [99]},
        ],
        "similarities": [{"claim": "Persamaan dengan bukti.", "source_indexes": [2]}],
        "differences": [{"claim": "Perbedaan tanpa bukti.", "source_indexes": []}],
        "interpretive_readings": [{"claim": "Pembacaan interpretatif.", "source_indexes": []}],
        "caveats": [], "open_questions": [],
    }, sources)
    assert len(result["historical_facts"]) == 1
    assert result["historical_facts"][0]["source_indexes"] == [1]
    assert len(result["similarities"]) == 1
    assert result["differences"] == []
    assert len(result["interpretive_readings"]) == 1
    assert any("dikeluarkan" in item for item in result["caveats"])


def test_comparison_rejects_empty_unusable_result():
    try:
        knowledge.validate_comparison_result({"historical_facts": [{"claim": "Unreferenced fact"}]}, [])
    except ValueError as exc:
        assert "Tidak ada bagian perbandingan" in str(exc)
    else:
        raise AssertionError("unreferenced facts must not make a result usable")


def test_parse_json_array_is_bounded_and_safe():
    assert knowledge.parse_json_array('["a", "b", "c"]', maximum=2) == ["a", "b"]
    assert knowledge.parse_json_array("not json") == []
    assert knowledge.parse_json_array('{"not":"an array"}') == []
