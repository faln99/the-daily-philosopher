"""Validation and serialization helpers for v0.5.0 knowledge library features.

These helpers intentionally do not assign verification or editorial approval.
"""
from __future__ import annotations

import json
from urllib.parse import urlparse

RELATION_TYPES = {
    "influence": "Pengaruh yang terdokumentasi",
    "disagreement": "Pertentangan atau kritik",
    "parallel": "Kemiripan tanpa klaim pengaruh",
    "development": "Pengembangan atau tanggapan",
    "critique": "Kritik atau sanggahan",
    "shared_context": "Konteks historis bersama",
}
ENTITY_TYPES = {"philosopher", "concept"}
TIMELINE_TYPES = {"life", "work", "publication", "intellectual_context", "historical_context"}
DATE_PRECISIONS = {"exact", "year", "decade", "century", "approximate", "range", "unknown"}
COLLECTION_ITEM_TYPES = {"daily_entry", "concept", "philosopher", "comparison", "text_exploration"}


def safe_public_http_url(value: str) -> bool:
    try:
        parsed = urlparse(str(value or "").strip())
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname) and not parsed.username and not parsed.password
    except Exception:
        return False


def validate_relation_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Data hubungan tidak valid.")
    left_type = str(payload.get("left_type") or "").strip().lower()
    right_type = str(payload.get("right_type") or "").strip().lower()
    if left_type not in ENTITY_TYPES or right_type not in ENTITY_TYPES:
        raise ValueError("Endpoint hubungan harus berupa filsuf atau konsep.")
    try:
        left_id, right_id = int(payload.get("left_id")), int(payload.get("right_id"))
    except (TypeError, ValueError):
        raise ValueError("Pilih dua entitas yang valid.")
    if left_id <= 0 or right_id <= 0 or (left_type == right_type and left_id == right_id):
        raise ValueError("Hubungan tidak boleh mengarah ke entitas yang sama.")
    relation_type = str(payload.get("relation_type") or "").strip().lower()
    if relation_type not in RELATION_TYPES:
        raise ValueError("Jenis hubungan tidak dikenal.")
    title = str(payload.get("title") or "").strip()
    description = str(payload.get("description") or "").strip()
    excerpt = str(payload.get("evidence_excerpt") or "").strip()
    source_url = str(payload.get("source_url") or "").strip()
    source_title = str(payload.get("source_title") or "").strip()
    if not title or len(title) > 240:
        raise ValueError("Judul hubungan wajib diisi (maksimal 240 karakter).")
    if len(description) > 4000:
        raise ValueError("Deskripsi hubungan terlalu panjang.")
    if len(excerpt) < 35 or len(excerpt) > 12000:
        raise ValueError("Bukti tekstual harus berisi 35–12.000 karakter.")
    if not safe_public_http_url(source_url):
        raise ValueError("URL bukti harus berupa alamat HTTP/HTTPS publik yang valid.")
    return {
        "left_type": left_type, "left_id": left_id,
        "right_type": right_type, "right_id": right_id,
        "relation_type": relation_type, "title": title,
        "description": description, "evidence_excerpt": excerpt,
        "source_url": source_url, "source_title": source_title[:500],
    }


def validate_timeline_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Data peristiwa linimasa tidak valid.")
    philosopher_id = payload.get("philosopher_id")
    concept_id = payload.get("concept_id")
    try:
        philosopher_id = int(philosopher_id) if philosopher_id not in (None, "") else None
        concept_id = int(concept_id) if concept_id not in (None, "") else None
    except (TypeError, ValueError):
        raise ValueError("Filsuf atau konsep tidak valid.")
    if not philosopher_id and not concept_id:
        raise ValueError("Peristiwa harus dikaitkan dengan filsuf atau konsep.")
    year_start_raw, year_end_raw = payload.get("year_start"), payload.get("year_end")
    try:
        year_start = int(year_start_raw) if year_start_raw not in (None, "") else None
        year_end = int(year_end_raw) if year_end_raw not in (None, "") else None
    except (TypeError, ValueError):
        raise ValueError("Tahun harus berupa angka; gunakan angka negatif untuk SM/BCE.")
    for year in (year_start, year_end):
        if year is not None and not -4000 <= year <= 2100:
            raise ValueError("Tahun berada di luar rentang yang didukung (-4000 sampai 2100).")
    if year_start is not None and year_end is not None and year_end < year_start:
        raise ValueError("Tahun akhir tidak boleh lebih awal dari tahun awal.")
    precision = str(payload.get("date_precision") or "approximate").strip().lower()
    if precision not in DATE_PRECISIONS:
        raise ValueError("Presisi tanggal tidak dikenal.")
    event_type = str(payload.get("event_type") or "intellectual_context").strip().lower()
    if event_type not in TIMELINE_TYPES:
        raise ValueError("Jenis peristiwa tidak dikenal.")
    title = str(payload.get("title") or "").strip()
    description = str(payload.get("description") or "").strip()
    excerpt = str(payload.get("evidence_excerpt") or "").strip()
    source_url = str(payload.get("source_url") or "").strip()
    if not title or len(title) > 240:
        raise ValueError("Judul peristiwa wajib diisi (maksimal 240 karakter).")
    if len(description) > 5000:
        raise ValueError("Deskripsi peristiwa terlalu panjang.")
    if len(excerpt) < 35 or len(excerpt) > 12000:
        raise ValueError("Bukti tekstual harus berisi 35–12.000 karakter.")
    if not safe_public_http_url(source_url):
        raise ValueError("URL bukti harus berupa alamat HTTP/HTTPS publik yang valid.")
    return {
        "philosopher_id": philosopher_id, "concept_id": concept_id,
        "year_start": year_start, "year_end": year_end,
        "date_label": str(payload.get("date_label") or "").strip()[:120],
        "date_precision": precision, "event_type": event_type,
        "title": title, "description": description,
        "evidence_excerpt": excerpt, "source_url": source_url,
        "source_title": str(payload.get("source_title") or "").strip()[:500],
    }


def validate_comparison_result(result: dict, sources: list[dict]) -> dict:
    """Keep comparison sections separate and strip invalid source indexes."""
    if not isinstance(result, dict):
        raise ValueError("Respons perbandingan bukan objek JSON.")
    source_count = len(sources)

    def clean_claims(items, maximum=12):
        cleaned = []
        if not isinstance(items, list):
            return cleaned
        for item in items[:maximum]:
            if isinstance(item, str):
                claim, refs = item.strip(), []
            elif isinstance(item, dict):
                claim = str(item.get("claim") or item.get("point") or "").strip()
                raw_refs = item.get("source_indexes") or item.get("sources") or []
                refs = []
                if isinstance(raw_refs, list):
                    for raw in raw_refs:
                        try:
                            value = int(raw)
                        except (TypeError, ValueError):
                            continue
                        if 1 <= value <= source_count and value not in refs:
                            refs.append(value)
            else:
                continue
            if claim:
                cleaned.append({"claim": claim[:2200], "source_indexes": refs})
        return cleaned

    facts = clean_claims(result.get("historical_facts"))
    # Historical/biographical claims without a valid source reference are not
    # allowed into the factual section. Keep interpretive material separate.
    unsupported_fact_count = sum(1 for item in facts if not item["source_indexes"])
    facts = [item for item in facts if item["source_indexes"]]
    readings = clean_claims(result.get("interpretive_readings"))
    similarities = clean_claims(result.get("similarities"))
    differences = clean_claims(result.get("differences"))
    contexts = clean_claims(result.get("historical_contexts"))
    unsupported_comparison_count = sum(
        1 for group in (similarities, differences, contexts)
        for item in group if not item["source_indexes"]
    )
    similarities = [item for item in similarities if item["source_indexes"]]
    differences = [item for item in differences if item["source_indexes"]]
    contexts = [item for item in contexts if item["source_indexes"]]
    caveats = [str(x).strip()[:1200] for x in (result.get("caveats") or [])[:10] if str(x).strip()] if isinstance(result.get("caveats"), list) else []
    if unsupported_fact_count:
        caveats.insert(0, f"{unsupported_fact_count} klaim historis tanpa referensi sumber valid dikeluarkan dari bagian fakta.")
    if unsupported_comparison_count:
        caveats.insert(0, f"{unsupported_comparison_count} klaim persamaan/perbedaan/konteks tanpa referensi sumber valid dikeluarkan.")
    open_questions = [str(x).strip()[:800] for x in (result.get("open_questions") or [])[:10] if str(x).strip()] if isinstance(result.get("open_questions"), list) else []
    if not any((facts, readings, similarities, differences, contexts)):
        raise ValueError("Tidak ada bagian perbandingan yang dapat digunakan.")
    return {
        "overview": str(result.get("overview") or "").strip()[:3000],
        "historical_facts": facts,
        "similarities": similarities,
        "differences": differences,
        "historical_contexts": contexts,
        "interpretive_readings": readings,
        "caveats": caveats,
        "open_questions": open_questions,
        "method_note": "Fakta sejarah dan interpretasi dipisahkan. Klaim hanya menautkan nomor sumber yang tersedia; model tidak menetapkan status verifikasi sumber.",
    }


def parse_json_array(value: str, maximum: int = 20) -> list:
    try:
        data = json.loads(value or "[]")
    except (TypeError, ValueError):
        return []
    return data[:maximum] if isinstance(data, list) else []
