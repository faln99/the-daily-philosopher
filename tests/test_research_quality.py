from datetime import date, timedelta
from types import SimpleNamespace

from app.research_quality import (
    bounded_env_int,
    diversity_summary,
    evaluate_source_quality,
    idea_fingerprint,
    infer_tradition_family,
    rank_philosophers_for_diversity,
)


def _philosopher(pid, name, tradition, category_id=1, category_name="Tradisi"):
    category = SimpleNamespace(name=category_name)
    return SimpleNamespace(
        id=pid, name=name, philosophical_tradition=tradition,
        tradition_family=infer_tradition_family(tradition, name),
        category_id=category_id, category=category,
    )


def test_infer_tradition_family_groups_related_labels():
    assert infer_tradition_family("Stoisisme Romawi") == "Stoicism"
    assert infer_tradition_family("Konfusianisme") == "Confucianism"
    assert infer_tradition_family("Daoisme") == "Daoism"
    assert infer_tradition_family("Avicennian philosophy") == "Avicennian philosophy"


def test_diversity_rank_prefers_less_recently_represented_tradition():
    stoic = _philosopher(1, "Seneca", "Stoisisme Romawi", 1, "Yunani dan Romawi")
    daoist = _philosopher(2, "Zhuangzi", "Daoisme", 2, "Filsafat Timur")
    recent_entry = SimpleNamespace(
        publication_date=date(2026, 12, 20), philosopher=stoic
    )
    ranked = rank_philosophers_for_diversity(
        [stoic, daoist], [recent_entry], date(2026, 12, 25),
        philosopher_cooldown_days=30, balancing_window_days=90,
    )
    assert ranked[0].name == "Zhuangzi"


def test_diversity_summary_counts_categories_and_traditions():
    seneca = _philosopher(1, "Seneca", "Stoisisme Romawi", 1, "Kuno")
    zhuangzi = _philosopher(2, "Zhuangzi", "Daoisme", 2, "Timur")
    entries = [
        SimpleNamespace(publication_date=date(2026, 12, 20), philosopher=seneca),
        SimpleNamespace(publication_date=date(2026, 12, 21), philosopher=zhuangzi),
    ]
    result = diversity_summary(entries, date(2026, 12, 25), 90)
    assert result["total_publications"] == 2
    assert result["unique_philosophers"] == 2
    assert result["unique_tradition_families"] == 2
    assert len(result["categories"]) == 2


def test_source_quality_never_treats_snippet_as_direct_verification():
    result = evaluate_source_quality({
        "authority_class": "primary_text_repository",
        "snippet": "A source snippet from a known domain.",
        "verification_text": "",
    })
    assert result["tier"] == "unreadable_or_snippet_only"
    assert result["directly_read"] is False
    assert result["is_verification"] is False


def test_source_quality_tier_for_direct_primary_page_is_not_a_verification_status():
    result = evaluate_source_quality({
        "authority_class": "primary_text_repository",
        "verification_text": "The primary work passage is directly readable.",
    })
    assert result["tier"] == "primary_text_read_no_matching_excerpt"
    assert result["priority"] > 0
    assert result["is_verification"] is False


def test_source_quality_matching_primary_excerpt_is_ranked_but_not_verification():
    excerpt = "Every one admits how praiseworthy it is in a prince to keep faith, and to live with integrity and not with craft."
    result = evaluate_source_quality({
        "authority_class": "primary_text_repository",
        "verification_text": "CHAPTER XVIII. " + excerpt + " More text follows.",
    }, excerpt)
    assert result["tier"] == "primary_text_with_matching_excerpt"
    assert result["directly_read"] is True
    assert result["evidence_excerpt_match"] is True
    assert result["priority"] == 100
    assert result["is_verification"] is False


def test_idea_fingerprint_is_stable_and_content_sensitive():
    first = idea_fingerprint("Justice", "A ruler should keep a promise.")
    same = idea_fingerprint("Justice", "A ruler should keep a promise.")
    changed = idea_fingerprint("Justice", "A ruler should break a promise.")
    assert first == same
    assert first != changed


def test_diversity_env_settings_are_bounded(monkeypatch):
    monkeypatch.setenv("PHILOSOPHER_COOLDOWN_DAYS", "999")
    assert bounded_env_int("PHILOSOPHER_COOLDOWN_DAYS", 30, 7, 180) == 180
    monkeypatch.setenv("PHILOSOPHER_COOLDOWN_DAYS", "not-a-number")
    assert bounded_env_int("PHILOSOPHER_COOLDOWN_DAYS", 30, 7, 180) == 30
