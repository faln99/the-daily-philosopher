"""Source-quality and philosophical-diversity helpers.

These helpers produce transparent heuristics. They never turn a source ranking,
AI novelty opinion, or diversity score into a claim of textual authenticity.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter
from datetime import date, timedelta


def bounded_env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    import os
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(value, maximum))


def infer_tradition_family(tradition: str, name: str = "") -> str:
    """Map a catalog label to a broad, editable-by-data family for balancing.

    The label is a scheduling aid, not a scholarly claim that traditions are
    identical. More specific traditions take precedence over broad geography.
    """
    text = f"{tradition or ''} {name or ''}".casefold()
    rules = [
        (("stoic", "stoa", "stois"), "Stoicism"),
        (("epicurean", "epikure"), "Epicureanism"),
        (("confuc", "konfus"), "Confucianism"),
        (("daoism", "daoist", "taoism", "taoist"), "Daoism"),
        (("buddhis",), "Buddhist philosophy"),
        (("neoplaton",), "Neoplatonism"),
        (("platon",), "Platonism"),
        (("aristotel",), "Aristotelianism"),
        (("sufi", "tasawuf"), "Sufi philosophy"),
        (("avicen",), "Avicennian philosophy"),
        (("falsafah islam", "islamic philosophy"), "Islamic falsafa"),
        (("scholastic",), "Scholasticism"),
        (("rationalis", "rasionalis"), "Rationalism"),
        (("empiric", "empiris"), "Empiricism"),
        (("skeptic", "skeptik", "skeptis"), "Skepticism"),
        (("existential", "eksistens"), "Existentialism"),
        (("phenomenolog", "fenomenolog"), "Phenomenology"),
        (("marx",), "Marxist philosophy"),
        (("republican", "republikan", "political philosophy", "filsafat politik"), "Political philosophy"),
    ]
    for needles, label in rules:
        if any(needle in text for needle in needles):
            return label
    # Preserve a meaningful known tradition; only use a broad fallback when empty.
    cleaned = re.sub(r"\s+", " ", (tradition or "").strip())
    if cleaned:
        first = re.split(r"[;|/]", cleaned, maxsplit=1)[0].strip()
        return first[:160] or "Unclassified tradition"
    return "Unclassified tradition"


def evaluate_source_quality(source: dict, evidence_excerpt: str = "") -> dict:
    """Return a cautious source-quality tier and transparent ranking heuristic.

    `priority` helps order research material only. It is not a probability or a
    verification status. Exact excerpt matching is checked separately by the
    research engine and never inferred from a URL/domain.
    """
    authority = str(source.get("authority_class") or source.get("source_type") or "web_source")
    directly_read = bool(str(source.get("verification_text") or "").strip())
    evidence_match = False
    if evidence_excerpt and directly_read:
        # Import lazily to avoid a dependency cycle with research.py.
        try:
            from .research import exact_excerpt_match
            evidence_match = exact_excerpt_match(evidence_excerpt, source.get("verification_text", ""))
        except Exception:
            evidence_match = False

    if not directly_read:
        tier, priority = "unreadable_or_snippet_only", 10
        assessment = "URL belum berhasil dibaca langsung; cuplikan pencarian hanya boleh menjadi konteks."
    elif authority == "primary_text_repository":
        if evidence_match:
            tier, priority = "primary_text_with_matching_excerpt", 100
            assessment = "Repositori teks primer dibaca langsung dan excerpt cocok; mutu edisi/konteks tetap memerlukan telaah."
        else:
            tier, priority = "primary_text_read_no_matching_excerpt", 85
            assessment = "Repositori teks primer dibaca langsung, tetapi kecocokan excerpt spesifik belum terbukti."
    elif authority in {"academic_secondary", "academic_university_publication"}:
        if evidence_match:
            tier, priority = "scholarly_secondary_with_matching_excerpt", 75
            assessment = "Publikasi/referensi akademis dibaca langsung dan excerpt cocok; bukan bukti teks primer."
        else:
            tier, priority = "scholarly_secondary_read", 65
            assessment = "Sumber akademis dibaca langsung, tetapi excerpt spesifik belum cocok."
    elif authority == "university_repository_unassessed":
        tier, priority = "unassessed_university_repository", 30
        assessment = "Repositori universitas terbaca, tetapi jenis dokumen belum dapat diklasifikasikan secara akademis."
    else:
        tier, priority = "supporting_web_text", 20
        assessment = "Halaman terbaca langsung, tetapi otoritasnya hanya sebagai sumber pendukung yang belum diklasifikasikan."

    return {
        "tier": tier,
        "priority": priority,
        "authority_class": authority,
        "directly_read": directly_read,
        "evidence_excerpt_match": evidence_match,
        "assessment": assessment,
        "is_verification": False,
    }


def idea_fingerprint(topic_label: str, content: str) -> str:
    normalized = re.sub(r"[^\w\s]", " ", f"{topic_label or ''} {content or ''}".casefold())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def rank_philosophers_for_diversity(candidates, published_entries, reference_date: date,
                                    philosopher_cooldown_days: int = 30,
                                    balancing_window_days: int = 90):
    """Rank eligible philosophers by category/tradition exposure and recency.

    The function only orders candidates; evidence thresholds are unchanged.
    """
    candidates = list(candidates or [])
    if not candidates:
        return []
    recent_floor = reference_date - timedelta(days=max(1, philosopher_cooldown_days))
    balance_floor = reference_date - timedelta(days=max(1, balancing_window_days))
    recent_entries = [e for e in published_entries if e.publication_date >= balance_floor
                      and e.publication_date <= reference_date]

    philosopher_recent = Counter()
    tradition_counts = Counter()
    category_counts = Counter()
    philosopher_last = {}
    tradition_last = {}
    category_last = {}
    for entry in recent_entries:
        philosopher = entry.philosopher
        if not philosopher:
            continue
        philosopher_recent[philosopher.id] += 1
        family = getattr(philosopher, "tradition_family", "") or infer_tradition_family(
            philosopher.philosophical_tradition, philosopher.name
        )
        category_id = philosopher.category_id
        tradition_counts[family] += 1
        category_counts[category_id] += 1
        philosopher_last[philosopher.id] = max(philosopher_last.get(philosopher.id, date.min), entry.publication_date)
        tradition_last[family] = max(tradition_last.get(family, date.min), entry.publication_date)
        category_last[category_id] = max(category_last.get(category_id, date.min), entry.publication_date)

    non_recent = [p for p in candidates if philosopher_last.get(p.id, date.min) < recent_floor]
    pool = non_recent or candidates

    def rank(philosopher):
        family = getattr(philosopher, "tradition_family", "") or infer_tradition_family(
            philosopher.philosophical_tradition, philosopher.name
        )
        # Low exposure first; tie-break by least-recently-seen family, category,
        # then philosopher. Stable name ordering makes test runs reproducible.
        return (
            tradition_counts[family],
            category_counts[philosopher.category_id],
            philosopher_recent[philosopher.id],
            tradition_last.get(family, date.min),
            category_last.get(philosopher.category_id, date.min),
            philosopher_last.get(philosopher.id, date.min),
            philosopher.name.casefold(),
        )

    return sorted(pool, key=rank)


def diversity_summary(entries, reference_date: date, days: int = 90) -> dict:
    floor = reference_date - timedelta(days=max(1, min(int(days), 365)))
    relevant = [e for e in entries if floor <= e.publication_date <= reference_date and e.philosopher]
    categories = Counter()
    traditions = Counter()
    philosophers = Counter()
    for entry in relevant:
        p = entry.philosopher
        categories[p.category.name if p.category else "Tanpa kategori"] += 1
        traditions[getattr(p, "tradition_family", "") or infer_tradition_family(p.philosophical_tradition, p.name)] += 1
        philosophers[p.name] += 1
    return {
        "window_days": max(1, min(int(days), 365)),
        "total_publications": len(relevant),
        "unique_philosophers": len(philosophers),
        "unique_tradition_families": len(traditions),
        "categories": [{"label": key, "count": value} for key, value in categories.most_common()],
        "traditions": [{"label": key, "count": value} for key, value in traditions.most_common()],
        "philosophers": [{"label": key, "count": value} for key, value in philosophers.most_common(12)],
    }
