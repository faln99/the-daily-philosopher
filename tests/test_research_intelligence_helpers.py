from types import SimpleNamespace

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "app" / "research_intelligence.py"
_SPEC = importlib.util.spec_from_file_location("tdp_research_intelligence", _MODULE_PATH)
_RI = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_RI)
build_coverage_report = _RI.build_coverage_report
concept_slug = _RI.concept_slug
extract_entry_concepts = _RI.extract_entry_concepts
knowledge_graph_payload = _RI.knowledge_graph_payload
validate_plan_payload = _RI.validate_plan_payload


def test_concept_slug_normalizes_labels():
    assert concept_slug("Political Power & Integrity") == "political-power-integrity"
    assert concept_slug("  Ikhtiar / Tawakkul  ") == "ikhtiar-tawakkul"


def test_plan_validation_rejects_ids_outside_active_catalogue():
    with pytest.raises(ValueError):
        validate_plan_payload({
            "title": "Plan", "focus_area": "Ethics", "rationale": "Gap",
            "candidate_philosopher_ids": [999],
            "source_queries": [{"philosopher_id": 999, "query": "primary text"}],
        }, {1, 2})


def test_plan_validation_keeps_only_catalogue_ids_and_bound_queries():
    result = validate_plan_payload({
        "title": "A plan", "focus_area": "Political thought", "rationale": "Underrepresented",
        "candidate_philosopher_ids": [2, 999, "1", 2],
        "concept_focus": [{"name": "authority", "reason": "coverage gap"}],
        "source_queries": [
            {"philosopher_id": 2, "query": "Aristotle Politics primary text"},
            {"philosopher_id": 999, "query": "invented philosopher"},
        ],
    }, {1, 2})
    assert result["candidate_philosopher_ids"] == [2, 1]
    assert result["source_queries"] == [{"philosopher_id": 2, "query": "Aristotle Politics primary text"}]


def test_coverage_report_uses_only_approved_and_allowed_public_entries():
    category = SimpleNamespace(id=1, name="Ancient", period="Ancient", active=True)
    philosopher = SimpleNamespace(id=10, name="Test Philosopher", historical_period="Ancient",
                                  philosophical_tradition="Stoicism", tradition_family="Stoicism",
                                  active_status=True, category_id=1, category=category)
    visible = SimpleNamespace(id=100, philosopher_id=10, philosopher=philosopher,
                              verification_status="verified", editorial_review_status="approved")
    hidden = SimpleNamespace(id=101, philosopher_id=10, philosopher=philosopher,
                             verification_status="verified", editorial_review_status="needs_revision")
    report = build_coverage_report([visible, hidden], [philosopher], [category])
    assert report["visible_publications"] == 1
    assert report["represented_philosophers"] == 1
    assert report["unrepresented_categories"] == []


def test_knowledge_graph_ignores_unapproved_concepts_and_mappings():
    approved_concept = SimpleNamespace(id=1, review_status="approved", name="Virtue", domain="ethics")
    proposed_concept = SimpleNamespace(id=2, review_status="proposed", name="Power", domain="politics")
    philosopher = SimpleNamespace(id=7, name="Aristotle")
    entry = SimpleNamespace(id=50, publication_date=SimpleNamespace(isoformat=lambda: "2026-01-01"),
                            philosopher=philosopher, philosopher_id=7)
    approved_mapping = SimpleNamespace(id=1, review_status="approved", concept_id=1, daily_philosophy_id=50)
    proposed_mapping = SimpleNamespace(id=2, review_status="proposed", concept_id=2, daily_philosophy_id=50)
    graph = knowledge_graph_payload([approved_concept, proposed_concept], [approved_mapping, proposed_mapping], {50: entry})
    assert {node["label"] for node in graph["nodes"] if node["type"] == "concept"} == {"Virtue"}
    assert len(graph["edges"]) == 2
    assert "not assert" not in graph["edge_policy"]  # policy is explicit and localized
    assert "bukan klaim" in graph["edge_policy"]


def test_concept_extraction_discards_unmatched_ai_evidence_anchor():
    class FakeProvider:
        def chat_json(self, system, prompt):
            return {"concepts": [
                {"name": "Promise keeping", "definition": "A concept.", "domain": "ethics",
                 "mapping_note": "Appears in the passage.", "evidence_anchor": "keep faith", "confidence": "high"},
                {"name": "Power", "definition": "A second concept.", "domain": "politics",
                 "mapping_note": "Could be related.", "evidence_anchor": "invented phrase", "confidence": "high"},
            ]}
    entry = SimpleNamespace(
        philosopher=SimpleNamespace(name="Machiavelli", philosophical_tradition="Political philosophy"),
        topic_label="Promises and rulers",
        translated_text="A ruler should keep faith with integrity.",
        evidence_excerpt="Every one admits how praiseworthy it is in a prince to keep faith.",
    )
    items = extract_entry_concepts(FakeProvider(), entry)
    assert len(items) == 2
    assert items[0]["evidence_anchor"] == "keep faith"  # appears in source excerpt after normalization
    assert items[1]["evidence_anchor"] == ""
    assert items[1]["confidence"] == "low"


def test_knowledge_graph_truncation_never_returns_dangling_edges():
    concept = SimpleNamespace(id=1, review_status="approved", name="Virtue", domain="ethics")
    philosopher = SimpleNamespace(id=7, name="Aristotle")
    entry = SimpleNamespace(id=50, publication_date=SimpleNamespace(isoformat=lambda: "2026-01-01"),
                            philosopher=philosopher, philosopher_id=7)
    mapping = SimpleNamespace(id=1, review_status="approved", concept_id=1, daily_philosophy_id=50)
    graph = knowledge_graph_payload([concept], [mapping], {50: entry}, max_nodes=2)
    node_ids = {node["id"] for node in graph["nodes"]}
    assert all(edge["source"] in node_ids and edge["target"] in node_ids for edge in graph["edges"])
    assert graph["edges"] == []
    assert graph["truncated"] is True
