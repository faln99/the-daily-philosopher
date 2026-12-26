from datetime import date, timedelta
import json
from zoneinfo import ZoneInfo
from datetime import datetime

import pytest

from app.extensions import db
from app.models import (
    DailyPhilosophy,
    EntryConcept,
    PhilosophicalConcept,
    Philosopher,
    ResearchPlan,
    Source,
    SourceDiscoveryLead,
    User,
)


@pytest.fixture()
def client():
    from app import create_app
    from app.seed import seed_catalog

    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "research-intelligence-test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with application.app_context():
        db.drop_all()
        db.create_all()
        seed_catalog()
        user = User(email="reader@example.test", role="user")
        user.set_password("strong-test-password-123")
        db.session.add(user)
        db.session.commit()
    with application.test_client() as test_client:
        yield test_client
    with application.app_context():
        db.session.remove()
        db.drop_all()


def login_admin(client):
    client.get("/masuk")
    with client.session_transaction() as session:
        token = session["csrf_token"]
    response = client.post("/masuk", data={
        "csrf_token": token,
        "email": "reader@example.test",
        "password": "strong-test-password-123",
    }, follow_redirects=True)
    assert response.status_code == 200
    with client.application.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        db.session.commit()
    with client.session_transaction() as session:
        return session["csrf_token"]


def make_entry(philosopher, publication_date=None):
    entry = DailyPhilosophy(
        publication_date=publication_date or date(2026, 1, 2),
        philosopher_id=philosopher.id,
        original_text="",
        translated_text="A ruler should keep faith and live with integrity.",
        evidence_excerpt="Every one admits how praiseworthy it is in a prince to keep faith.",
        content_type="paraphrase",
        original_work="The Prince",
        passage_reference="Chapter XVIII",
        verification_status="verified",
        verification_note="Test fixture only.",
        editorial_review_status="approved",
        evidence_source_url="https://www.gutenberg.org/123",
        evidence_source_title="Test primary text",
    )
    db.session.add(entry)
    db.session.commit()
    return entry


def test_research_intelligence_is_admin_only(client):
    client.get("/masuk")
    with client.session_transaction() as session:
        token = session["csrf_token"]
    client.post("/masuk", data={
        "csrf_token": token, "email": "reader@example.test",
        "password": "strong-test-password-123",
    }, follow_redirects=True)
    response = client.get("/api/admin/research-intelligence")
    assert response.status_code == 403


def test_concept_suggestions_need_human_approval(client, monkeypatch):
    token = login_admin(client)
    with client.application.app_context():
        philosopher = Philosopher.query.filter_by(active_status=True).first()
        entry = make_entry(philosopher)
        entry_id = entry.id

    class FakeProvider:
        ai_configured = True
        def configuration_note(self):
            return ""
        def chat_json(self, system, prompt):
            return {"concepts": [{
                "name": "Promise keeping", "definition": "Keeping a commitment.",
                "domain": "ethics", "mapping_note": "The passage discusses faith and promises.",
                "evidence_anchor": "keep faith", "confidence": "high",
            }]}

    import app.research
    monkeypatch.setattr(app.research, "ResearchProviders", FakeProvider)
    response = client.post("/api/admin/research-intelligence/extract-concepts", json={}, headers={"X-CSRFToken": token})
    assert response.status_code == 200
    assert response.json["created"] == 1
    with client.application.app_context():
        mapping = EntryConcept.query.filter_by(daily_philosophy_id=entry_id).one()
        assert mapping.review_status == "proposed"
        mapping_id = mapping.id
    graph_before = client.get("/api/admin/research-intelligence").json["knowledge_graph"]
    assert graph_before["nodes"] == []
    decision = client.post(f"/api/admin/entry-concepts/{mapping_id}/decision", json={"decision": "approved"}, headers={"X-CSRFToken": token})
    assert decision.status_code == 200
    graph_after = client.get("/api/admin/research-intelligence").json["knowledge_graph"]
    assert any(node["type"] == "concept" for node in graph_after["nodes"])
    assert any(edge["type"] == "documented_in_entry" for edge in graph_after["edges"])


def test_research_plan_is_draft_until_admin_approval(client, monkeypatch):
    token = login_admin(client)
    with client.application.app_context():
        philosopher = Philosopher.query.join(__import__("app.models", fromlist=["Category"]).Category).filter(
            Philosopher.active_status.is_(True)
        ).first()
        philosopher_id = philosopher.id

    class FakeProvider:
        ai_configured = True
        def configuration_note(self):
            return ""
        def chat_json(self, system, prompt):
            return {
                "title": "Explore political obligation",
                "focus_area": "Political philosophy",
                "rationale": "This philosopher has not appeared in the visible archive.",
                "candidate_philosopher_ids": [philosopher_id],
                "concept_focus": [{"name": "Political obligation", "reason": "Underrepresented concept."}],
                "source_queries": [{"philosopher_id": philosopher_id, "query": "primary text political obligation"}],
            }

    import app.research
    monkeypatch.setattr(app.research, "ResearchProviders", FakeProvider)
    target_date = (datetime.now(ZoneInfo("Asia/Jakarta")).date() + timedelta(days=2)).isoformat()
    response = client.post("/api/admin/research-plans", json={"target_date": target_date}, headers={"X-CSRFToken": token})
    assert response.status_code == 200
    plan_id = response.json["plan"]["id"]
    with client.application.app_context():
        plan = db.session.get(ResearchPlan, plan_id)
        assert plan.status == "draft"
    approved = client.post(f"/api/admin/research-plans/{plan_id}/decision", json={"decision": "approved"}, headers={"X-CSRFToken": token})
    assert approved.status_code == 200
    with client.application.app_context():
        assert db.session.get(ResearchPlan, plan_id).status == "approved"


def test_source_discovery_is_a_lead_not_publication_evidence(client, monkeypatch):
    token = login_admin(client)
    with client.application.app_context():
        philosopher = Philosopher.query.filter_by(active_status=True).first()
        plan = ResearchPlan(
            target_date=date(2026, 1, 3), title="Source test", focus_area="Primary texts",
            rationale="Test only.", candidate_philosophers_json=json.dumps([philosopher.id]),
            concept_focus_json="[]", source_queries_json=json.dumps([{"philosopher_id": philosopher.id, "query": "test primary text"}]),
            status="draft",
        )
        db.session.add(plan)
        db.session.commit()
        plan_id = plan.id

    class FakeProvider:
        tavily_key = "test-key"
        def search(self, query):
            return [{"url": "https://www.gutenberg.org/files/1/1.txt", "title": "Primary text test", "snippet": "Short result."}]

    import app.research
    monkeypatch.setattr(app.research, "ResearchProviders", FakeProvider)
    monkeypatch.setattr(app.research, "fetch_page_text", lambda *args, **kwargs: "A directly read primary source page containing historical text.")
    response = client.post(f"/api/admin/research-plans/{plan_id}/discover-sources", json={}, headers={"X-CSRFToken": token})
    assert response.status_code == 200
    with client.application.app_context():
        lead = SourceDiscoveryLead.query.filter_by(research_plan_id=plan_id).one()
        assert lead.review_status == "pending_review"
        assert lead.directly_accessed is True
        assert lead.evidence_text_match is False
        assert Source.query.count() == 0
        assert DailyPhilosophy.query.count() == 0
