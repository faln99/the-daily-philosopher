"""Research Intelligence v0.4.0.

Admin-governed concept mapping, coverage-gap analysis, research planning and
source-lead discovery. AI-generated material and search results are proposals,
not evidence or editorial approval.
"""
from __future__ import annotations

import json
import re
from collections import Counter


def concept_slug(value: str) -> str:
    value = (value or "").casefold().strip()
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    value = re.sub(r"[\s_-]+", "-", value).strip("-")
    return value[:170] or "concept"


def normalize_concept_anchor(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", (value or "").casefold(), flags=re.UNICODE)).strip()


def build_coverage_report(entries, philosophers, categories, concepts=None, mappings=None, memories=None):
    """Summarize public-facing publication coverage and identify research gaps."""
    concepts = list(concepts or [])
    mappings = list(mappings or [])
    memories = list(memories or [])
    eligible_entries = [
        entry for entry in entries
        if entry.verification_status in {"verified", "partially_verified"}
        and (entry.editorial_review_status or "pending_human_review") == "approved"
    ]
    philosopher_counts = Counter(entry.philosopher_id for entry in eligible_entries)
    category_counts = Counter(
        entry.philosopher.category_id for entry in eligible_entries if getattr(entry, "philosopher", None)
    )
    family_counts = Counter(
        (entry.philosopher.tradition_family or "Unclassified tradition")
        for entry in eligible_entries if getattr(entry, "philosopher", None)
    )
    missing_philosophers = [
        {"id": p.id, "name": p.name, "period": p.historical_period,
         "tradition": p.philosophical_tradition, "tradition_family": p.tradition_family,
         "category": p.category.name if p.category else "Tanpa kategori",
         "published_count": philosopher_counts.get(p.id, 0)}
        for p in philosophers if p.active_status and (not p.category or p.category.active) and philosopher_counts.get(p.id, 0) == 0
    ]
    missing_categories = [
        {"id": c.id, "name": c.name, "period": c.period, "published_count": category_counts.get(c.id, 0)}
        for c in categories if c.active and category_counts.get(c.id, 0) == 0
    ]
    eligible_entry_ids = {entry.id for entry in eligible_entries}
    mapped_entries = {m.daily_philosophy_id for m in mappings
                      if m.review_status == "approved" and m.daily_philosophy_id in eligible_entry_ids}
    approved_concepts = [c for c in concepts if c.review_status == "approved"]
    concept_usage = Counter(m.concept_id for m in mappings
                            if m.review_status == "approved" and m.daily_philosophy_id in eligible_entry_ids)
    concept_gaps = [
        {"id": c.id, "name": c.name, "domain": c.domain, "approved_entry_count": concept_usage.get(c.id, 0)}
        for c in approved_concepts if concept_usage.get(c.id, 0) == 0
    ]
    pending_mappings = sum(1 for m in mappings if m.review_status == "proposed")
    editorial_counts = Counter((getattr(entry, "editorial_review_status", "") or "pending_human_review") for entry in entries)
    verification_counts = Counter((getattr(entry, "verification_status", "") or "unverified") for entry in entries)
    semantic_counts = Counter((getattr(entry, "semantic_review_status", "") or "legacy_not_assessed") for entry in entries)
    return {
        "visible_publications": len(eligible_entries),
        "catalogue_philosophers": len([p for p in philosophers if p.active_status and (not p.category or p.category.active)]),
        "represented_philosophers": len({e.philosopher_id for e in eligible_entries}),
        "unrepresented_philosophers": missing_philosophers[:40],
        "unrepresented_categories": missing_categories,
        "tradition_distribution": [{"name": k, "count": v} for k, v in family_counts.most_common()],
        "concept_count_approved": len(approved_concepts),
        "concept_mapped_entries": len(mapped_entries),
        "concept_mapping_pending": pending_mappings,
        "approved_concept_gaps": concept_gaps[:40],
        "recent_research_outcomes": dict(Counter(m.decision_status for m in memories)),
        "editorial_analytics": {
            "total_archived_entries_in_window": len(entries),
            "editorial_statuses": dict(editorial_counts),
            "verification_statuses": dict(verification_counts),
            "semantic_review_statuses": dict(semantic_counts),
        },
        "coverage_note": (
            "Cakupan dihitung dari entri yang dapat dilihat pembaca (editorial approved dan status verifikasi yang diizinkan). "
            "Ketiadaan publikasi bukan penilaian bahwa filsuf/tradisi kurang penting; ini hanya ruang eksplorasi."
        ),
    }


def validate_plan_payload(result: dict, active_philosopher_ids: set[int]) -> dict:
    """Validate an AI proposal against the real active catalogue; reject invented IDs."""
    if not isinstance(result, dict):
        raise ValueError("Respons rencana riset bukan object JSON.")
    focus_area = str(result.get("focus_area") or "").strip()[:180]
    title = str(result.get("title") or "").strip()[:240]
    rationale = str(result.get("rationale") or "").strip()[:4000]
    if not title or not focus_area or not rationale:
        raise ValueError("Rencana riset tidak memiliki judul, fokus, atau alasan yang memadai.")
    selected_ids = []
    proposed_ids = result.get("candidate_philosopher_ids", [])
    for value in proposed_ids[:8] if isinstance(proposed_ids, list) else []:
        if isinstance(value, bool):
            continue
        try:
            candidate_id = int(value)
        except (TypeError, ValueError):
            continue
        if candidate_id in active_philosopher_ids and candidate_id not in selected_ids:
            selected_ids.append(candidate_id)
    if not selected_ids:
        raise ValueError("AI tidak memilih filsuf dari katalog aktif yang tersedia.")
    concepts = []
    proposed_concepts = result.get("concept_focus", [])
    for item in proposed_concepts[:8] if isinstance(proposed_concepts, list) else []:
        if isinstance(item, str):
            label, reason = item.strip(), ""
        elif isinstance(item, dict):
            label = str(item.get("name") or "").strip()
            reason = str(item.get("reason") or "").strip()
        else:
            continue
        if label and len(label) <= 120:
            concepts.append({"name": label, "reason": reason[:500]})
    queries = []
    proposed_queries = result.get("source_queries", [])
    for item in proposed_queries[:8] if isinstance(proposed_queries, list) else []:
        if not isinstance(item, dict):
            continue
        try:
            philosopher_id = int(item.get("philosopher_id"))
        except (TypeError, ValueError):
            continue
        query = str(item.get("query") or "").strip()
        if philosopher_id in selected_ids and query and len(query) <= 400:
            queries.append({"philosopher_id": philosopher_id, "query": query})
    if not queries:
        raise ValueError("Rencana tidak menyediakan kueri sumber yang terkait dengan filsuf katalog.")
    return {
        "title": title, "focus_area": focus_area, "rationale": rationale,
        "candidate_philosopher_ids": selected_ids,
        "concept_focus": concepts, "source_queries": queries,
    }


def knowledge_graph_payload(concepts, mappings, entries_by_id, max_nodes: int = 250, max_edges: int = 400):
    """Build a bounded provenance graph: concept -> entry -> philosopher.

    Edges are documentary associations only; they do not assert agreement,
    influence or conceptual equivalence between thinkers. Every edge endpoint
    is guaranteed to exist in the returned node set, including when the graph
    is truncated for UI performance.
    """
    approved_concepts = {c.id: c for c in concepts if c.review_status == "approved"}
    approved_mappings = [m for m in mappings if m.review_status == "approved" and m.concept_id in approved_concepts]
    nodes: list[dict] = []
    edges: list[dict] = []
    node_ids: set[str] = set()
    truncated = False

    def add_node(node: dict) -> bool:
        node_id = node["id"]
        if node_id in node_ids:
            return True
        if len(nodes) >= max_nodes:
            return False
        nodes.append(node)
        node_ids.add(node_id)
        return True

    # Prioritize complete, approved provenance paths over isolated concept labels.
    for mapping in approved_mappings:
        entry = entries_by_id.get(mapping.daily_philosophy_id)
        concept = approved_concepts.get(mapping.concept_id)
        if not entry or not entry.philosopher or not concept:
            continue
        concept_node = {"id": f"concept:{concept.id}", "type": "concept", "label": concept.name, "domain": concept.domain}
        entry_node = {
            "id": f"entry:{entry.id}", "type": "entry",
            "label": f"{entry.publication_date.isoformat()} · {entry.philosopher.name}",
            "entry_id": entry.id,
        }
        philosopher_node = {
            "id": f"philosopher:{entry.philosopher_id}", "type": "philosopher",
            "label": entry.philosopher.name,
        }
        # Do not create a partial path when the remaining node budget is too small.
        new_ids = {node["id"] for node in (concept_node, entry_node, philosopher_node)} - node_ids
        if len(nodes) + len(new_ids) > max_nodes:
            truncated = True
            continue
        add_node(concept_node)
        add_node(entry_node)
        add_node(philosopher_node)
        proposed_edges = [
            {"source": entry_node["id"], "target": philosopher_node["id"], "type": "authored_by",
             "meaning": "Entri mengacu pada filsuf ini."},
            {"source": concept_node["id"], "target": entry_node["id"], "type": "documented_in_entry",
             "meaning": "Konsep dipetakan ke entri ini dan disetujui administrator."},
        ]
        for edge in proposed_edges:
            if len(edges) >= max_edges:
                break
            edges.append(edge)

    # Include approved concepts without mappings as visible, isolated inventory nodes.
    for concept in approved_concepts.values():
        if len(nodes) >= max_nodes:
            truncated = True
            break
        add_node({"id": f"concept:{concept.id}", "type": "concept", "label": concept.name, "domain": concept.domain})

    return {
        "nodes": nodes,
        "edges": edges,
        "edge_policy": "Pemetaan konsep adalah hubungan dokumenter, bukan klaim bahwa dua filsuf menyetujui atau menafsirkan konsep secara identik.",
        "truncated": truncated,
    }


def extract_entry_concepts(provider, entry) -> list[dict]:
    """Ask AI for concise concept suggestions; caller stores them as proposed."""
    system = (
        "Anda mengindeks gagasan filosofis untuk katalog riset. Ekstrak 2-4 konsep yang benar-benar muncul "
        "dalam teks yang diberikan. Jangan menambahkan latar, tafsir, atau klaim yang tidak tertulis. "
        "Konsep harus spesifik, bukan kata umum seperti 'kehidupan' atau 'manusia'. "
        "Berikan evidence_anchor berupa frasa pendek yang muncul verbatim pada teks Indonesia atau bukti sumber; "
        "jika tidak ada jangkar yang jelas, isi string kosong. Hasilkan JSON object {concepts:[{name,definition,domain,mapping_note,evidence_anchor,confidence}]}. "
        "Ini saran indeks, bukan verifikasi atau persetujuan editorial."
    )
    payload = {
        "philosopher": entry.philosopher.name if entry.philosopher else "",
        "tradition": entry.philosopher.philosophical_tradition if entry.philosopher else "",
        "topic_label": entry.topic_label,
        "paraphrase_or_translation": entry.translated_text,
        "verified_source_excerpt": entry.evidence_excerpt,
        "task": "Usulkan peta konsep yang membantu pembaca menelusuri gagasan yang benar-benar tercermin dalam teks.",
    }
    result = provider.chat_json(system, json.dumps(payload, ensure_ascii=False))
    items = result.get("concepts") if isinstance(result, dict) else None
    if not isinstance(items, list):
        raise ValueError("AI tidak mengembalikan daftar concepts yang valid.")
    text_for_anchor = normalize_concept_anchor((entry.translated_text or "") + " " + (entry.evidence_excerpt or ""))
    clean = []
    seen = set()
    for item in items[:4]:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()[:180]
        slug = concept_slug(name)
        if not name or slug in seen:
            continue
        seen.add(slug)
        anchor = str(item.get("evidence_anchor") or "").strip()[:400]
        normalized_anchor = normalize_concept_anchor(anchor)
        # An anchor is kept only when it actually occurs in the publication text
        # or the stored source excerpt. No model-generated evidence is accepted.
        if normalized_anchor and normalized_anchor not in text_for_anchor:
            anchor = ""
        confidence = str(item.get("confidence") or "low").lower()
        if confidence not in {"low", "medium", "high"}:
            confidence = "low"
        clean.append({
            "name": name, "slug": slug,
            "definition": str(item.get("definition") or "").strip()[:1200],
            "domain": str(item.get("domain") or "").strip()[:100],
            "mapping_note": str(item.get("mapping_note") or "").strip()[:1200],
            "evidence_anchor": anchor,
            "confidence": confidence if anchor else "low",
        })
    return clean
