import pytest

from app import create_app
from app.extensions import db
from app.models import User, DailyPhilosophy, Philosopher, Source
from app.seed import seed_catalog


@pytest.fixture()
def client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        db.drop_all(); db.create_all(); seed_catalog()
        user = User(email="reader@example.test", role="user")
        user.set_password("strong-test-password-123")
        db.session.add(user); db.session.commit()
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        db.session.remove(); db.drop_all()


def login(client):
    # Token CSRF diperoleh dari sesi dengan membuka halaman masuk.
    client.get('/masuk')
    with client.session_transaction() as sess:
        token = sess['csrf_token']
    return client.post('/masuk', data={
        'csrf_token': token, 'email': 'reader@example.test', 'password': 'strong-test-password-123'
    }, follow_redirects=True)


def test_home_requires_authentication(client):
    response = client.get('/')
    assert response.status_code in (302, 303)


def test_login_and_settings_api(client):
    response = login(client)
    assert response.status_code == 200
    status = client.get('/api/settings')
    assert status.status_code == 200
    assert status.json['global']['timezone'] == 'Asia/Jakarta'
    assert all(c['active'] is False for c in status.json['global']['categories'] if c['key'] == 'modern_contemporary')


def test_logout_clears_remembered_login(client):
    login_response = login(client)
    assert login_response.status_code == 200

    with client.session_transaction() as sess:
        assert "_user_id" in sess
        csrf_token = sess["csrf_token"]

    response = client.post("/keluar", data={"csrf_token": csrf_token})
    assert response.status_code in (302, 303)
    assert response.headers["Location"].endswith("/masuk")

    # The remembered-login cookie must be revoked; the next protected page
    # must ask the user to sign in instead of silently returning home.
    protected = client.get("/", follow_redirects=False)
    assert protected.status_code in (302, 303)
    assert "/masuk" in protected.headers["Location"]

    with client.session_transaction() as sess:
        assert "_user_id" not in sess



def _add_review_entry(app, editorial_status="needs_revision"):
    with app.app_context():
        philosopher = Philosopher.query.filter_by(name="Niccolò Machiavelli").first()
        if philosopher is None:
            philosopher = Philosopher.query.first()
        entry = DailyPhilosophy(
            publication_date=__import__("datetime").date(2026, 12, 24),
            philosopher_id=philosopher.id,
            original_text="A source-grounded passage used for archive visibility regression testing.",
            translated_text="Parafrasa untuk pengujian visibilitas arsip administrator.",
            evidence_excerpt="A sufficiently long verbatim excerpt for archive visibility regression testing.",
            content_type="paraphrase",
            original_work="The Prince",
            passage_reference="Chapter XVIII",
            verification_status="partially_verified",
            verification_note="Regression test fixture.",
            source_text_note="Not a real publication.",
            editorial_review_status=editorial_status,
        )
        db.session.add(entry)
        db.session.commit()
        return entry.id


def test_admin_archive_includes_entries_withheld_from_readers(client):
    login(client)
    app = client.application
    entry_id = _add_review_entry(app, "needs_revision")

    # A normal reader must not see an entry explicitly held for revision.
    reader_response = client.get("/api/archive")
    assert reader_response.status_code == 200
    assert reader_response.json["count"] == 0
    assert reader_response.json["viewer_is_admin"] is False

    # The same record remains available to an administrator for correction.
    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        db.session.commit()

    admin_response = client.get("/api/archive")
    assert admin_response.status_code == 200
    assert admin_response.json["viewer_is_admin"] is True
    assert admin_response.json["count"] == 1
    assert admin_response.json["items"][0]["id"] == entry_id
    assert admin_response.json["items"][0]["editorial_review_status"] == "needs_revision"

    filtered = client.get("/api/archive?editorial_status=needs_revision")
    assert filtered.status_code == 200
    assert filtered.json["count"] == 1


def test_admin_can_open_withheld_entry_and_reader_cannot(client):
    login(client)
    app = client.application
    entry_id = _add_review_entry(app, "needs_revision")

    reader_response = client.get("/api/daily?date=2026-12-24")
    assert reader_response.status_code == 200
    assert reader_response.json["entry"] is None

    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        db.session.commit()

    admin_response = client.get("/api/daily?date=2026-12-24")
    assert admin_response.status_code == 200
    assert admin_response.json["entry"]["id"] == entry_id
    assert admin_response.json["entry"]["editorial_review_status"] == "needs_revision"
    assert "2026-12-24" in client.get("/api/dates").json["dates"]

def test_archive_audit_endpoint_requires_admin(client):
    login(client)
    with client.session_transaction() as sess:
        token = sess["csrf_token"]
    response = client.post("/api/admin/audit-archive", json={}, headers={"X-CSRFToken": token})
    assert response.status_code == 403


def test_admin_can_record_editorial_review_with_audit_note(client):
    login(client)
    app = client.application
    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        philosopher = Philosopher.query.filter_by(name="Socrates").first()
        entry = DailyPhilosophy(
            publication_date=__import__("datetime").date(2026, 12, 29),
            philosopher_id=philosopher.id,
            original_text="A sufficiently long direct quotation that is only for route testing.",
            translated_text="Terjemahan yang cukup panjang untuk menguji penyimpanan tinjauan editorial.",
            evidence_excerpt="A verbatim evidence excerpt that is sufficiently long for the test case.",
            content_type="direct_quote", original_work="Apology", passage_reference="",
            verification_status="verified", verification_note="test", source_text_note="test",
        )
        db.session.add(entry); db.session.commit()
        entry_id = entry.id
    with client.session_transaction() as sess:
        token = sess["csrf_token"]
    response = client.post("/api/admin/editorial-review", json={
        "entry_id": entry_id,
        "decision": "approved",
        "notes": "Saya memeriksa sumber, konteks, dan terjemahan secara manual.",
    }, headers={"X-CSRFToken": token})
    assert response.status_code == 200
    assert response.json["editorial_review_status"] == "approved"
    with app.app_context():
        saved = db.session.get(DailyPhilosophy, entry_id)
        assert saved.editorial_review_status == "approved"
        assert saved.editorial_reviewer_id is not None


MACHIAVELLI_SOURCE_FIXTURE = """
The Project Gutenberg eBook of The Prince, by Niccolo Machiavelli
Translated by W. K. Marriott
CHAPTER XVIII
How Princes Should Keep Their Word
Every one admits how praiseworthy it is in a prince to keep faith, and to live with integrity and not with craft; nevertheless our experience has been that those princes who have done great things have held good faith of little account, and have known how to circumvent the intellect of men by craft, and in the end have overcome those who have relied on their word.
CHAPTER XIX
That One Should Avoid Being Despised and Hated
"""


def test_admin_machiavelli_source_verification_links_primary_evidence_without_approval(client, monkeypatch):
    from app.models import User, Philosopher, Source
    import app.research as research_module
    from app.research import ResearchProviders
    login(client)
    app = client.application
    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        philosopher = Philosopher.query.filter_by(name="Niccolò Machiavelli").one()
        entry = DailyPhilosophy(
            publication_date=__import__("datetime").date(2026, 12, 24),
            philosopher_id=philosopher.id, original_text="",
            translated_text="Parafrasa tentang kesetiaan pada janji dan kelicikan penguasa.",
            evidence_excerpt="Bukti lama yang berasal dari dokumen repositori yang belum dinilai.",
            content_type="paraphrase", original_work="The Prince", passage_reference="Chapter XVIII",
            verification_status="partially_verified", verification_note="Perlu bukti primer.",
            source_text_note="", editorial_review_status="needs_revision",
        )
        db.session.add(entry); db.session.flush()
        db.session.add(Source(
            daily_philosophy_id=entry.id, title="Victoria's ARP Final",
            author="", source_type="university_repository_unassessed",
            url="https://digitalcommons.bard.edu/cgi/viewcontent?article=1034",
            domain="digitalcommons.bard.edu", is_primary=False,
            authority_class="university_repository_unassessed", evidence_role="context_only",
            evidence_excerpt="", reliability_notes="Sumber lama untuk konteks saja.",
        ))
        entry_id = entry.id
        original_paraphrase = entry.translated_text
        db.session.commit()

    monkeypatch.setattr(research_module, "fetch_page_text", lambda *args, **kwargs: MACHIAVELLI_SOURCE_FIXTURE)
    monkeypatch.setattr(ResearchProviders, "ai_configured", property(lambda self: False))
    with client.session_transaction() as sess:
        token = sess["csrf_token"]
    response = client.post("/api/admin/verify-machiavelli-source", json={"date": "2026-12-24"},
                           headers={"X-CSRFToken": token})
    assert response.status_code == 200
    assert response.json["verification_status"] == "verified"
    assert response.json["editorial_review_status"] == "needs_revision"
    assert response.json["editorial_approval_changed"] is False
    with app.app_context():
        saved = db.session.get(DailyPhilosophy, entry_id)
        assert saved.translated_text == original_paraphrase
        assert saved.verification_status == "verified"
        assert saved.editorial_review_status == "needs_revision"
        assert saved.evidence_source_url == "https://www.gutenberg.org/cache/epub/1232/pg1232.txt"
        primary = Source.query.filter_by(daily_philosophy_id=entry_id, evidence_role="primary_evidence").one()
        assert primary.authority_class == "primary_text_repository"
        assert primary.quality_tier == "primary_text_with_matching_excerpt"
        assert primary.directly_accessed is True
        assert primary.evidence_text_match is True
        assert primary.quality_priority == 100
        old = Source.query.filter_by(daily_philosophy_id=entry_id, domain="digitalcommons.bard.edu").one()
        assert old.evidence_role == "context_only"


def test_admin_machiavelli_source_failure_does_not_change_archive(client, monkeypatch):
    from app.models import User, Philosopher
    import app.research as research_module
    login(client)
    app = client.application
    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one(); user.role = "admin"
        philosopher = Philosopher.query.filter_by(name="Niccolò Machiavelli").one()
        entry = DailyPhilosophy(
            publication_date=__import__("datetime").date(2026, 12, 24),
            philosopher_id=philosopher.id, original_text="", translated_text="Parafrasa yang masih perlu ditinjau manusia.",
            evidence_excerpt="Bukti lama tidak memadai dan harus tetap disimpan.", content_type="paraphrase",
            original_work="The Prince", passage_reference="Chapter XVIII",
            verification_status="partially_verified", editorial_review_status="needs_revision",
        )
        db.session.add(entry); db.session.commit(); entry_id = entry.id
    monkeypatch.setattr(research_module, "fetch_page_text", lambda *args, **kwargs: "")
    with client.session_transaction() as sess: token = sess["csrf_token"]
    response = client.post("/api/admin/verify-machiavelli-source", json={"date": "2026-12-24"},
                           headers={"X-CSRFToken": token})
    assert response.status_code == 502
    with app.app_context():
        saved = db.session.get(DailyPhilosophy, entry_id)
        assert saved.verification_status == "partially_verified"
        assert saved.editorial_review_status == "needs_revision"
        assert saved.evidence_source_url == ""


def _add_verified_paraphrase_for_revision(app):
    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        philosopher = Philosopher.query.filter_by(name="Niccolò Machiavelli").one()
        entry = DailyPhilosophy(
            publication_date=__import__("datetime").date(2026, 12, 24),
            philosopher_id=philosopher.id,
            original_text="",
            translated_text="Parafrasa lama yang tersimpan sebelum revisi editorial manusia.",
            evidence_excerpt=("Every one admits how praiseworthy it is in a prince to keep faith, "
                              "and to live with integrity and not with craft. "
                              "Nevertheless our experience has been that those princes who have done great things "
                              "have held good faith of little account, and have known how to circumvent the intellect "
                              "of men by craft, and in the end have overcome those who have relied on their word."),
            content_type="paraphrase",
            original_work="The Prince",
            passage_reference="Chapter XVIII",
            verification_status="verified",
            verification_note="Primary source excerpt verified in test fixture.",
            source_text_note="English translation, W. K. Marriott.",
            evidence_source_url="https://www.gutenberg.org/cache/epub/1232/pg1232.txt",
            evidence_source_title="The Prince — Project Gutenberg eBook #1232",
            source_text_language="English",
            translation_author="W. K. Marriott",
            source_edition="Project Gutenberg eBook #1232",
            editorial_review_status="approved",
            semantic_review_status="ai_assessed_faithful_human_review_required",
            semantic_review_assessment="faithful",
            semantic_review_notes="Penilaian AI untuk parafrasa lama; akan menjadi snapshot saat direvisi.",
        )
        db.session.add(entry)
        db.session.flush()
        db.session.add(Source(
            daily_philosophy_id=entry.id,
            title="The Prince — Project Gutenberg eBook #1232",
            author="Niccolò Machiavelli",
            source_type="primary_text_repository",
            url=entry.evidence_source_url,
            domain="www.gutenberg.org",
            is_primary=True,
            authority_class="primary_text_repository",
            evidence_role="primary_evidence",
            evidence_excerpt=entry.evidence_excerpt,
            edition_details=entry.source_edition,
        ))
        entry_id = entry.id
        previous_text = entry.translated_text
        db.session.commit()
        return entry_id, previous_text


def test_admin_can_save_human_approved_paraphrase_with_immutable_history(client):
    from app.models import EditorialRevision

    login(client)
    app = client.application
    entry_id, previous_text = _add_verified_paraphrase_for_revision(app)
    with client.session_transaction() as sess:
        token = sess["csrf_token"]

    revised_text = (
        "Setiap orang mengakui bahwa seorang penguasa patut dipuji apabila menepati janji, hidup dengan integritas, "
        "dan tidak menggunakan kelicikan. Namun, pengalaman menunjukkan bahwa para penguasa yang mencapai "
        "keberhasilan besar sering kali tidak terlalu mengindahkan kesetiaan pada janji. Mereka mengetahui cara "
        "mengelabui pikiran orang lain melalui kelicikan dan pada akhirnya mengalahkan mereka yang mengandalkan "
        "perkataan mereka."
    )
    notes = "Parafrasa diperiksa terhadap keseluruhan bukti Chapter XVIII dan disetujui manusia sebagai versi final."
    response = client.post("/api/admin/editorial-entry/revise", json={
        "entry_id": entry_id,
        "expected_previous_text": previous_text,
        "revised_text": revised_text,
        "notes": notes,
    }, headers={"X-CSRFToken": token})
    assert response.status_code == 200
    assert response.json["editorial_review_status"] == "approved"

    with app.app_context():
        saved = db.session.get(DailyPhilosophy, entry_id)
        assert saved.translated_text == revised_text
        assert saved.editorial_review_status == "approved"
        revision = EditorialRevision.query.filter_by(daily_philosophy_id=entry_id).one()
        assert revision.previous_text == previous_text
        assert revision.revised_text == revised_text
        assert revision.evidence_source_url == saved.evidence_source_url
        assert revision.evidence_excerpt == saved.evidence_excerpt
        assert revision.reviewer_id is not None
        assert revision.reviewer_email_snapshot == "reader@example.test"
        assert revision.previous_editorial_status == "approved"

    history_response = client.get("/api/admin/editorial-entry?date=2026-12-24")
    assert history_response.status_code == 200
    assert history_response.json["entry"]["translated_text"] == revised_text
    assert len(history_response.json["revisions"]) == 1
    assert history_response.json["revisions"][0]["previous_text"] == previous_text

    # The same approved wording is what a normal reader receives.
    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "user"
        db.session.commit()
    reader_archive = client.get("/api/archive")
    assert reader_archive.status_code == 200
    assert reader_archive.json["count"] == 1
    assert reader_archive.json["items"][0]["translated_text"] == revised_text

    with app.app_context():
        saved = db.session.get(DailyPhilosophy, entry_id)
        saved_revision = EditorialRevision.query.filter_by(daily_philosophy_id=entry_id).one()
        assert saved.semantic_review_status == "ai_assessment_stale_after_editorial_revision"
        assert saved.semantic_review_assessment == "not_assessed_after_revision"
        assert "tidak otomatis berlaku" in saved.semantic_review_notes
        assert saved_revision.semantic_review_status_at_review == "ai_assessed_faithful_human_review_required"
        assert saved_revision.semantic_review_assessment_at_review == "faithful"
        assert "parafrasa lama" in saved_revision.semantic_review_notes_at_review
        assert saved_revision.original_language == ""
        assert saved_revision.source_text_language == "English"
        assert saved_revision.translation_author == "W. K. Marriott"


def test_editorial_revision_requires_verified_primary_evidence(client):
    login(client)
    app = client.application
    entry_id, previous_text = _add_verified_paraphrase_for_revision(app)
    with app.app_context():
        source = Source.query.filter_by(daily_philosophy_id=entry_id).one()
        source.evidence_role = "context_only"
        db.session.commit()
    with client.session_transaction() as sess:
        token = sess["csrf_token"]
    response = client.post("/api/admin/editorial-entry/revise", json={
        "entry_id": entry_id,
        "expected_previous_text": previous_text,
        "revised_text": "Parafrasa revisi yang cukup panjang untuk melewati validasi panjang teks, tetapi sumbernya belum ditautkan dengan benar.",
        "notes": "Saya telah meninjau teks ini tetapi sumber primer tidak ditautkan sebagai bukti utama.",
    }, headers={"X-CSRFToken": token})
    assert response.status_code == 409
    with app.app_context():
        saved = db.session.get(DailyPhilosophy, entry_id)
        assert saved.translated_text == previous_text
        assert saved.editorial_review_status == "approved"


def test_editorial_revision_rejects_stale_previous_text(client):
    login(client)
    app = client.application
    entry_id, _previous_text = _add_verified_paraphrase_for_revision(app)
    with client.session_transaction() as sess:
        token = sess["csrf_token"]
    response = client.post("/api/admin/editorial-entry/revise", json={
        "entry_id": entry_id,
        "expected_previous_text": "Teks lama yang sudah tidak cocok.",
        "revised_text": "Parafrasa yang cukup panjang untuk menjadi teks revisi yang hendak disimpan ke dalam arsip.",
        "notes": "Catatan revisi yang cukup panjang untuk menjelaskan keputusan editorial manusia.",
    }, headers={"X-CSRFToken": token})
    assert response.status_code == 409


def test_reader_cannot_access_editorial_revision_workspace(client):
    login(client)
    with client.session_transaction() as sess:
        token = sess["csrf_token"]
    response = client.get("/api/admin/editorial-entry?date=2026-12-24")
    assert response.status_code == 403
    response = client.post("/api/admin/editorial-entry/revise", json={}, headers={"X-CSRFToken": token})
    assert response.status_code == 403


def test_research_insights_endpoint_is_admin_only_and_persists_memory(client):
    from app.models import ResearchCandidateMemory, User, Source
    from app import local_today
    login(client)
    denied = client.get('/api/admin/research-insights?days=90')
    assert denied.status_code == 403

    app = client.application
    with app.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        philosopher = Philosopher.query.filter_by(name="Seneca").one()
        today = local_today()
        entry = DailyPhilosophy(
            publication_date=today, philosopher_id=philosopher.id,
            original_text="", translated_text="A human-reviewed idea for diversity-insights testing.",
            evidence_excerpt="A sufficiently long text excerpt for the source quality test.",
            content_type="paraphrase", original_work="Letters to Lucilius",
            passage_reference="", verification_status="verified",
            verification_note="Test fixture", editorial_review_status="approved",
        )
        db.session.add(entry)
        db.session.flush()
        db.session.add(Source(
            daily_philosophy_id=entry.id, title="Primary text test source", author="",
            source_type="primary_text_repository", url="https://example.org/text",
            domain="example.org", is_primary=True,
            authority_class="primary_text_repository", evidence_role="primary_evidence",
            quality_tier="primary_text_with_matching_excerpt",
            quality_assessment="Directly read test source with matching excerpt.",
            directly_accessed=True, evidence_text_match=True, quality_priority=100,
        ))
        db.session.add(ResearchCandidateMemory(
            target_date=today, philosopher_id=philosopher.id,
            philosopher_name=philosopher.name,
            category_key=philosopher.category.key,
            category_name=philosopher.category.name,
            historical_period=philosopher.historical_period,
            philosophical_tradition=philosopher.philosophical_tradition,
            tradition_family=philosopher.tradition_family,
            topic_label="Time and attention", idea_summary="A candidate idea considered during research.",
            candidate_text="A candidate idea considered during research.",
            decision_status="published", decision_reason="Test memory.",
            published_entry_id=entry.id,
        ))
        db.session.commit()

    response = client.get('/api/admin/research-insights?days=90')
    assert response.status_code == 200
    assert response.json['diversity']['total_publications'] == 1
    assert response.json['research_memory']['total_candidates'] == 1
    assert response.json['source_quality_counts'][0]['tier'] == 'primary_text_with_matching_excerpt'
    assert response.json['research_memory']['recent_items'][0]['philosopher_name'] == 'Seneca'
