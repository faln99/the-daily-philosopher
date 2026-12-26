from datetime import date

import pytest

from app import create_app
from app.extensions import db
from app.models import Category, DailyPhilosophy, GenerationLog, Philosopher
from app.research import (DailyResearchEngine, ResearchError, exact_excerpt_match, classify_source,
                          extract_evidence_context, fetch_page_text, inspect_machiavelli_gutenberg_text)
from app.seed import seed_catalog


VERBATIM = ("The unexamined life is not worth living for a human being." )
INDONESIAN = "Kehidupan yang tidak diperiksa tidak layak dijalani oleh seorang manusia."


class FakeProviders:
    def __init__(self, candidate=None, source_text=None):
        self.candidate = candidate or {
            "decision": "publish",
            "content_type": "direct_quote",
            "original_text": VERBATIM,
            "translated_text": INDONESIAN,
            "evidence_excerpt": VERBATIM,
            "original_work": "Apology",
            "passage_reference": "38a",
            "topic_label": "Pemeriksaan kehidupan",
            "source_indices": [0],
            "research_notes": "Teks diperoleh dari repositori primer untuk keperluan pengujian.",
        }
        self.source_text = source_text if source_text is not None else f"Plato's Apology: {VERBATIM}"

    def ready(self):
        return True

    def search(self, query):
        return [{
            "title": "Apology - Primary text",
            "url": "https://www.gutenberg.org/ebooks/1656",
            "content": self.source_text,
            "snippet": self.source_text,
            "domain": "www.gutenberg.org",
            "is_primary": True,
            "is_academic": False,
            "source_type": "primary_text_repository",
            "verification_text": self.source_text,
        }]

    def chat_json(self, system_prompt, user_prompt):
        return self.candidate

    def embedding(self, text):
        return None


@pytest.fixture()
def app():
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "testing-secret-key-not-for-production",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
    })
    with application.app_context():
        db.drop_all()
        db.create_all()
        seed_catalog()
        yield application
        db.session.remove()
        db.drop_all()


def test_initial_categories_include_disabled_modern_contemporary(app):
    with app.app_context():
        categories = {c.key: c.active for c in Category.query.all()}
        assert categories["greek_roman"] is True
        assert categories["islamic"] is True
        assert categories["eastern"] is True
        assert categories["medieval"] is True
        assert categories["early_modern"] is True
        assert categories["modern_contemporary"] is False


def test_catalog_contains_requested_modern_thinkers_but_category_is_off(app):
    with app.app_context():
        names = {p.name for p in Philosopher.query.all()}
        assert "Friedrich Nietzsche" in names
        assert "Hannah Arendt" in names
        assert "Michel Foucault" in names
        modern = Category.query.filter_by(key="modern_contemporary").one()
        assert modern.active is False


def test_exact_excerpt_match_requires_substantial_verbatim_excerpt():
    assert exact_excerpt_match(VERBATIM, f"Context. {VERBATIM} Additional text.")
    assert not exact_excerpt_match("Life is worth living.", VERBATIM)
    assert not exact_excerpt_match("short", "a short quote")


def test_daily_publication_is_persisted_once_per_date(app):
    with app.app_context():
        target = date(2026, 12, 24)
        engine = DailyResearchEngine(FakeProviders())
        first = engine.publish_for_date(target)
        second = engine.publish_for_date(target)
        assert first is not None
        assert second.id == first.id
        assert first.publication_date == target
        assert first.content_type == "direct_quote"
        assert first.verification_status == "verified"
        assert DailyPhilosophy.query.filter_by(publication_date=target).count() == 1
        assert len(first.sources) == 1
        assert first.evidence_source_url == first.sources[0].url
        assert first.sources[0].evidence_role == "primary_evidence"
        assert first.editorial_review_status == "pending_human_review"


def test_unmatched_direct_quote_is_not_published(app):
    with app.app_context():
        target = date(2026, 12, 25)
        fake = FakeProviders(source_text="This source does not contain the submitted wording.")
        engine = DailyResearchEngine(fake)
        result = engine.publish_for_date(target)
        assert result is None
        assert DailyPhilosophy.query.filter_by(publication_date=target).count() == 0
        log = GenerationLog.query.filter_by(target_date=target).order_by(GenerationLog.created_at.desc()).first()
        assert log is not None
        assert log.status == "failed"


def test_non_active_category_is_excluded_from_research_rotation(app):
    with app.app_context():
        engine = DailyResearchEngine(FakeProviders())
        eligible = engine._eligible_philosophers()
        assert eligible
        assert all(p.category.key != "modern_contemporary" for p in eligible)


def test_paraphrase_can_be_verified_from_primary_evidence(app):
    with app.app_context():
        paraphrase = {
            "decision": "publish", "content_type": "paraphrase", "original_text": "",
            "translated_text": "Parafrasa yang cukup panjang untuk memenuhi persyaratan minimum teks yang dapat dibaca.",
            "evidence_excerpt": VERBATIM, "original_work": "Apology", "passage_reference": "38a",
            "topic_label": "Pemeriksaan kehidupan", "source_indices": [0], "research_notes": "Bukti primer.",
        }
        engine = DailyResearchEngine(FakeProviders(candidate=paraphrase))
        status, note = engine._validate_candidate(paraphrase, engine.providers.search("test"))
        assert status == "verified"
        assert "bukan kutipan langsung" in note


def test_paraphrase_supported_only_by_secondary_source_is_partial(app):
    with app.app_context():
        paraphrase = {
            "decision": "publish", "content_type": "paraphrase", "original_text": "",
            "translated_text": "Parafrasa akademis yang cukup panjang untuk memenuhi batas teks minimal dan dapat diperiksa.",
            "evidence_excerpt": "This source discusses the historical philosopher and their documented account of the topic in context.",
            "original_work": "", "passage_reference": "", "topic_label": "Topik filosofis",
            "source_indices": [0], "research_notes": "Secondary evidence.",
        }
        sources = [{"is_primary": False, "is_academic": True,
                    "content": paraphrase["evidence_excerpt"], "snippet": paraphrase["evidence_excerpt"],
                    "verification_text": paraphrase["evidence_excerpt"]}]
        engine = DailyResearchEngine(FakeProviders(candidate=paraphrase))
        status, note = engine._validate_candidate(paraphrase, sources)
        assert status == "partially_verified"
        assert "belum dikonfirmasi" in note


class FakeDiscoveryProviders:
    def ready(self):
        return True

    def search(self, query):
        text = "A scholarly overview discusses this historical philosopher, their ideas, and surviving works in context."
        return [{"title": "Academic reference", "url": "https://plato.stanford.edu/entries/hypatia/",
                 "content": text, "snippet": text, "domain": "plato.stanford.edu",
                 "is_primary": False, "is_academic": True, "source_type": "academic_secondary",
                 "verification_text": text}]

    def chat_json(self, system_prompt, user_prompt):
        return {"philosophers": [{
            "name": "Hypatia of Alexandria", "alternate_names": ["Hypatia"],
            "historical_period": "Late Antiquity", "philosophical_tradition": "Neoplatonism",
            "biography": "A late antique philosopher and mathematician associated with Alexandria, known through historical accounts and later scholarly study.",
            "major_works": ["No securely surviving authored philosophical work"],
            "category_key": "greek_roman", "source_indices": [0],
            "evidence_note": "Academic secondary reference about the historical figure."
        }]}

    def embedding(self, text):
        return None


def test_catalog_discovery_adds_new_thinker_with_reference(app):
    with app.app_context():
        engine = DailyResearchEngine(FakeDiscoveryProviders())
        engine._maybe_discover_philosophers(date(2026, 12, 24))
        new_person = Philosopher.query.filter_by(name="Hypatia of Alexandria").one()
        assert new_person.category.key == "greek_roman"
        assert new_person.references
        assert new_person.references[0].domain == "plato.stanford.edu"


def test_catalog_discovery_does_not_add_to_disabled_category(app):
    with app.app_context():
        provider = FakeDiscoveryProviders()
        original_chat = provider.chat_json
        def modern_candidate(system_prompt, user_prompt):
            result = original_chat(system_prompt, user_prompt)
            result["philosophers"][0]["name"] = "Modern Test Thinker"
            result["philosophers"][0]["category_key"] = "modern_contemporary"
            return result
        provider.chat_json = modern_candidate
        engine = DailyResearchEngine(provider)
        engine._maybe_discover_philosophers(date(2026, 12, 24))
        assert Philosopher.query.filter_by(name="Modern Test Thinker").first() is None


class FallbackProviders(FakeProviders):
    def chat_json(self, system_prompt, user_prompt):
        if "koreksi konservatif" in system_prompt:
            return {
                "decision": "publish", "content_type": "paraphrase", "original_text": "",
                "translated_text": "Parafrasa yang setia terhadap gagasan yang dijelaskan dalam teks sumber primer yang diberikan.",
                "evidence_excerpt": VERBATIM, "original_work": "Apology", "passage_reference": "38a",
                "topic_label": "Pemeriksaan kehidupan", "source_indices": [0],
                "research_notes": "Diterbitkan sebagai parafrasa karena kutipan langsung tidak cocok secara verbatim.",
                "source_text_note": "Bukti diambil dari teks primer yang diberikan."
            }
        return self.candidate


def test_unmatched_quote_can_become_verified_paraphrase(app):
    with app.app_context():
        candidate = {
            "decision": "publish", "content_type": "direct_quote",
            "original_text": "A different wording mistakenly presented as a direct quote from Socrates.",
            "translated_text": "Versi terjemahan yang akan diganti dengan parafrasa setelah pemeriksaan kutipan gagal.",
            "evidence_excerpt": VERBATIM, "original_work": "Apology", "passage_reference": "38a",
            "topic_label": "Pemeriksaan kehidupan", "source_indices": [0],
            "research_notes": "Initial candidate."
        }
        fake = FallbackProviders(candidate=candidate, source_text=f"Plato's Apology: {VERBATIM}")
        engine = DailyResearchEngine(fake)
        result = engine.publish_for_date(date(2026, 12, 26))
        assert result is not None
        assert result.content_type == "paraphrase"
        assert result.original_text == ""
        assert result.verification_status == "verified"


def test_search_snippet_alone_cannot_verify_direct_quote(app):
    with app.app_context():
        candidate = {
            "decision": "publish", "content_type": "direct_quote", "original_text": VERBATIM,
            "translated_text": INDONESIAN, "evidence_excerpt": VERBATIM,
            "original_work": "Apology", "passage_reference": "38a", "source_indices": [0],
        }
        source = {"is_primary": True, "is_academic": False, "content": VERBATIM,
                  "snippet": VERBATIM, "verification_text": ""}
        engine = DailyResearchEngine(FakeProviders(candidate=candidate))
        with pytest.raises(ResearchError, match="diambil langsung"):
            engine._validate_candidate(candidate, [source], allow_paraphrase_fallback=False)


def test_archive_hosting_domain_is_not_automatically_primary():
    from app.research import classify_source
    assert classify_source("https://archive.org/details/some-book")[0] is False
    assert classify_source("https://plato.stanford.edu/entries/socrates/") == (False, True, "academic_secondary")


def test_archive_audit_rechecks_live_source_without_mutating_entry(app, monkeypatch):
    from app.models import Source
    from app.research import ArchiveAuditEngine
    import app.research as research_module
    with app.app_context():
        philosopher = Philosopher.query.filter_by(name="Socrates").first()
        entry = DailyPhilosophy(
            publication_date=date(2026, 12, 24), philosopher_id=philosopher.id,
            original_text=VERBATIM, translated_text=INDONESIAN, evidence_excerpt=VERBATIM,
            content_type="direct_quote", original_work="Apology", passage_reference="38a",
            verification_status="verified", verification_note="test", source_text_note="",
            research_notes="", topic_label="test",
        )
        db.session.add(entry); db.session.flush()
        entry.evidence_source_url = "https://www.gutenberg.org/ebooks/1656"
        entry.evidence_source_title = "Apology text"
        db.session.add(Source(daily_philosophy_id=entry.id, title="Apology text", url="https://www.gutenberg.org/ebooks/1656",
                              domain="www.gutenberg.org", source_type="primary_text_repository", is_primary=True,
                              evidence_excerpt=VERBATIM, evidence_role="primary_evidence", reliability_notes="test"))
        db.session.commit()
        monkeypatch.setattr(research_module, "fetch_page_text", lambda *args, **kwargs: f"Apology text section 38a: {VERBATIM}")
        original_status = entry.verification_status
        report = ArchiveAuditEngine().audit_entry(entry)
        assert report["source_evidence_reconfirmed"] is True
        assert report["overall_status"] == "needs_human_review"
        assert report["source_audit"][0]["evidence_excerpt_match"] is True
        assert entry.verification_status == original_status


def test_unassessed_university_student_work_is_not_academic_evidence():
    primary, academic, kind = classify_source(
        "https://digitalcommons.bard.edu/cgi/viewcontent?article=1034",
        "Victoria's ARP Final",
        "An undergraduate ARP final project submitted for a class."
    )
    assert primary is False
    assert academic is False
    assert kind == "university_repository_unassessed"


def test_explicit_scholarly_reference_remains_secondary_academic():
    assert classify_source("https://plato.stanford.edu/entries/machiavelli/") == (
        False, True, "academic_secondary"
    )


def test_extract_evidence_context_returns_surrounding_passage():
    before = "Context before the passage. " * 8
    after = " Context after the passage." * 8
    corpus = before + VERBATIM + after
    context = extract_evidence_context(corpus, VERBATIM, window=35)
    assert VERBATIM in context
    assert "Context before" in context
    assert "Context after" in context


def test_metadata_is_kept_only_when_its_verbatim_proof_is_on_page(app):
    with app.app_context():
        proof = "English translation from the Italian by W. K. Marriott."
        source = {"verification_text": f"Edition details: {proof} {VERBATIM}"}
        candidate = {
            "original_language": "Italian",
            "source_text_language": "English",
            "translation_author": "W. K. Marriott",
            "source_edition": "English translation from the Italian by W. K. Marriott",
            "edition_metadata_evidence": proof,
        }
        data = DailyResearchEngine._metadata_supported(candidate, source)
        assert data["original_language"] == "Italian"
        assert data["source_text_language"] == "English"
        assert data["translation_author"] == "W. K. Marriott"
        assert data["metadata_review_status"] == "source_metadata_supported_pending_human"

        candidate["edition_metadata_evidence"] = "This translator metadata is invented and not on the page."
        data = DailyResearchEngine._metadata_supported(candidate, source)
        assert data["translation_author"] == ""
        assert data["metadata_review_status"] == "human_review_required"


class SemanticReviewProviders(FakeProviders):
    def chat_json(self, system_prompt, user_prompt):
        if "pemeriksa kesetiaan teks filosofis" in system_prompt:
            return {"assessment": "faithful", "concerns": [], "reason": "Tidak ditemukan perubahan makna yang jelas.", "suggested_revision": ""}
        if "membantu memperluas direktori filsafat" in system_prompt:
            return {"philosophers": []}
        return self.candidate


def test_ai_semantic_review_is_advisory_and_human_review_stays_pending(app):
    with app.app_context():
        source_text = "The chapter presents the question in context. " * 4 + VERBATIM + " The following sentence explains the argument. " * 4
        provider = SemanticReviewProviders(source_text=source_text)
        entry = DailyResearchEngine(provider).publish_for_date(date(2026, 12, 27))
        assert entry is not None
        assert entry.semantic_review_status == "ai_assessed_faithful_human_review_required"
        assert entry.editorial_review_status == "pending_human_review"
        assert "Tidak ditemukan" in entry.semantic_review_notes


def test_ai_semantic_review_can_reject_unsupported_candidate(app):
    class UnsupportedProviders(SemanticReviewProviders):
        def chat_json(self, system_prompt, user_prompt):
            if "pemeriksa kesetiaan teks filosofis" in system_prompt:
                return {"assessment": "unsupported", "concerns": ["Makna tidak ditemukan dalam konteks."], "reason": "Tidak didukung.", "suggested_revision": ""}
            return super().chat_json(system_prompt, user_prompt)

    with app.app_context():
        source_text = "The chapter presents the question in context. " * 4 + VERBATIM + " The following sentence explains the argument. " * 4
        entry = DailyResearchEngine(UnsupportedProviders(source_text=source_text)).publish_for_date(date(2026, 12, 28))
        assert entry is None
        assert DailyPhilosophy.query.filter_by(publication_date=date(2026, 12, 28)).count() == 0



def test_audit_does_not_promote_unlinked_context_source_to_evidence(app, monkeypatch):
    from app.models import Source
    from app.research import ArchiveAuditEngine
    import app.research as research_module
    with app.app_context():
        philosopher = Philosopher.query.filter_by(name="Socrates").first()
        entry = DailyPhilosophy(
            publication_date=date(2026, 12, 30), philosopher_id=philosopher.id,
            original_text=VERBATIM, translated_text=INDONESIAN, evidence_excerpt=VERBATIM,
            content_type="direct_quote", original_work="Apology", passage_reference="38a",
            verification_status="verified", verification_note="test", source_text_note="",
            research_notes="", topic_label="test",
            evidence_source_url="https://example.edu/context-only",
            evidence_source_title="Unassessed university repository",
        )
        db.session.add(entry); db.session.flush()
        db.session.add(Source(
            daily_philosophy_id=entry.id, title="Context copy", url="https://www.gutenberg.org/ebooks/1656",
            domain="www.gutenberg.org", source_type="primary_text_repository", is_primary=True,
            evidence_excerpt=VERBATIM, evidence_role="context_only", reliability_notes="context only"
        ))
        db.session.add(Source(
            daily_philosophy_id=entry.id, title="Unassessed university repository", url="https://example.edu/context-only",
            domain="example.edu", source_type="university_repository_unassessed", is_primary=False,
            evidence_excerpt="", evidence_role="context_only", reliability_notes="not assessed"
        ))
        db.session.commit()
        monkeypatch.setattr(research_module, "fetch_page_text", lambda url, **kwargs: f"Apology text section 38a: {VERBATIM}" if "gutenberg" in url else f"Context notes: {VERBATIM}")
        report = ArchiveAuditEngine().audit_entry(entry)
        assert report["source_evidence_reconfirmed"] is False
        assert report["provenance"]["evidence_source_linked"] is True
        assert report["overall_status"] == "needs_human_review"


MACHIAVELLI_SOURCE_FIXTURE = """
The Project Gutenberg eBook of The Prince, by Niccolo Machiavelli
Translated by W. K. Marriott
CHAPTER XVIII
How Princes Should Keep Their Word
Every one admits how praiseworthy it is in a prince to keep faith, and to live with integrity and not with craft; nevertheless our experience has been that those princes who have done great things have held good faith of little account, and have known how to circumvent the intellect of men by craft, and in the end have overcome those who have relied on their word.
CHAPTER XIX
That One Should Avoid Being Despised and Hated
"""


def test_machiavelli_inspector_requires_the_prince_chapter_and_verbatim_passage():
    inspected = inspect_machiavelli_gutenberg_text(MACHIAVELLI_SOURCE_FIXTURE)
    assert inspected["ok"] is True
    assert inspected["chapter_marker_found"] is True
    assert "Every one admits" in inspected["evidence_excerpt"]
    assert inspected["translation_author"] == "W. K. Marriott"
    assert inspected["metadata_review_status"] == "source_metadata_supported_pending_human"
    assert inspected["original_language"] == ""


def test_machiavelli_inspector_rejects_excerpt_outside_chapter_eighteen():
    wrong_chapter = MACHIAVELLI_SOURCE_FIXTURE.replace("CHAPTER XVIII", "CHAPTER XVII", 1)
    inspected = inspect_machiavelli_gutenberg_text(wrong_chapter)
    assert inspected["ok"] is False
    assert inspected["diagnostics"]["chapter_marker_found"] is False
    assert "Chapter XVIII" in inspected["reason"]


def test_machiavelli_inspector_returns_non_evidentiary_chapter_diagnostic_on_marker_mismatch():
    altered = MACHIAVELLI_SOURCE_FIXTURE.replace(
        "Every one admits how praiseworthy it is in a prince to keep faith",
        "A prince is often praised for keeping faith",
        1,
    )
    inspected = inspect_machiavelli_gutenberg_text(altered)
    assert inspected["ok"] is False
    assert inspected["diagnostics"]["chapter_marker_found"] is True
    assert inspected["diagnostics"]["opening_marker_found"] is False
    assert "CHAPTER XVIII" in inspected["diagnostics"]["chapter_excerpt"]


def test_machiavelli_inspector_handles_gutenberg_contents_and_line_wrapped_chapter_text():
    contents = "CONTENTS\nCHAPTER XVIII How Princes Should Keep Their Word\nCHAPTER XIX That One Should Avoid Being Despised\n"
    body = MACHIAVELLI_SOURCE_FIXTURE.replace(
        "and to live with integrity", "and\n to live with integrity"
    )
    inspected = inspect_machiavelli_gutenberg_text(contents + body)
    assert inspected["ok"] is True
    assert "and\n to live with integrity" in inspected["evidence_excerpt"]
    assert "good faith of little account" in inspected["evidence_excerpt"]


def test_machiavelli_inspector_finds_chapter_after_long_front_matter():
    long_front_matter = "The Prince by Niccolo Machiavelli\n" + ("Front matter and notes. " * 6000)
    inspected = inspect_machiavelli_gutenberg_text(long_front_matter + MACHIAVELLI_SOURCE_FIXTURE)
    assert inspected["ok"] is True
    assert inspected["diagnostics"]["chapter_start_offset"] > 100_000


def test_fetch_page_text_supports_larger_character_limit_for_long_primary_text(monkeypatch):
    import app.research as research_module

    payload = ("The Prince by Niccolo Machiavelli\n" + ("Front matter. " * 9000) + MACHIAVELLI_SOURCE_FIXTURE).encode("utf-8")

    class FakeResponse:
        is_redirect = False
        is_permanent_redirect = False
        headers = {"Content-Type": "text/plain; charset=utf-8"}
        encoding = "utf-8"

        def raise_for_status(self):
            return None

        def iter_content(self, chunk_size):
            for offset in range(0, len(payload), chunk_size):
                yield payload[offset:offset + chunk_size]

    monkeypatch.setattr(research_module, "_public_url", lambda _url: True)
    monkeypatch.setattr(research_module.requests, "get", lambda *args, **kwargs: FakeResponse())
    fetched = fetch_page_text(
        "https://www.gutenberg.org/cache/epub/1232/pg1232.txt",
        max_bytes=2_000_000,
        max_chars=500_000,
    )
    assert len(fetched) > 100_000
    assert "Every one admits how praiseworthy" in fetched
    assert inspect_machiavelli_gutenberg_text(fetched)["ok"] is True
