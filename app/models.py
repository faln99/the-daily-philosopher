from datetime import datetime, timezone
import json

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    bookmarks = db.relationship("Bookmark", back_populates="user", cascade="all, delete-orphan")
    reading_history = db.relationship("ReadingHistory", back_populates="user", cascade="all, delete-orphan")
    preferences = db.relationship("UserPreference", back_populates="user", cascade="all, delete-orphan")
    editorial_revisions = db.relationship("EditorialRevision", back_populates="reviewer")

    @property
    def is_admin(self):
        return self.role == "admin"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class AuthThrottle(db.Model):
    """Hashed, time-bounded login throttles without storing raw IP/email keys."""
    id = db.Column(db.Integer, primary_key=True)
    key_hash = db.Column(db.String(64), unique=True, nullable=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    window_started_at = db.Column(db.Float, nullable=False)
    blocked_until = db.Column(db.Float, nullable=True)
    updated_at = db.Column(db.Float, nullable=False)


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    period = db.Column(db.String(100), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    description = db.Column(db.Text, default="", nullable=False)

    philosophers = db.relationship("Philosopher", back_populates="category")


class Philosopher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    name = db.Column(db.String(180), nullable=False, index=True)
    alternate_names = db.Column(db.Text, default="[]", nullable=False)
    historical_period = db.Column(db.String(120), nullable=False)
    philosophical_tradition = db.Column(db.String(180), nullable=False)
    tradition_family = db.Column(db.String(160), default="Unclassified tradition", nullable=False, index=True)
    biography = db.Column(db.Text, default="", nullable=False)
    major_works = db.Column(db.Text, default="[]", nullable=False)
    active_status = db.Column(db.Boolean, default=True, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    category = db.relationship("Category", back_populates="philosophers")
    daily_entries = db.relationship("DailyPhilosophy", back_populates="philosopher")
    references = db.relationship("PhilosopherReference", back_populates="philosopher", cascade="all, delete-orphan")

    def to_dict(self, include_entries=False, include_restricted_entries=False):
        data = {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "alternate_names": json.loads(self.alternate_names or "[]"),
            "historical_period": self.historical_period,
            "philosophical_tradition": self.philosophical_tradition,
            "tradition_family": self.tradition_family or "Unclassified tradition",
            "biography": self.biography,
            "major_works": json.loads(self.major_works or "[]"),
            "active_status": self.active_status,
            "category": self.category.name if self.category else None,
            "category_key": self.category.key if self.category else None,
        }
        if include_entries:
            data["references"] = [r.to_dict() for r in sorted(self.references, key=lambda x: (not x.is_primary, x.title.lower()))]
            ordered_entries = sorted(self.daily_entries, key=lambda x: x.publication_date, reverse=True)
            if not include_restricted_entries:
                ordered_entries = [entry for entry in ordered_entries
                                   if entry.verification_status in {"verified", "partially_verified"}
                                   and (entry.editorial_review_status or "pending_human_review") not in {"rejected", "needs_revision"}]
            data["entries"] = [entry.to_dict() for entry in ordered_entries]
        return data


class DailyPhilosophy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    publication_date = db.Column(db.Date, unique=True, nullable=False, index=True)
    philosopher_id = db.Column(db.Integer, db.ForeignKey("philosopher.id"), nullable=False)
    original_text = db.Column(db.Text, nullable=False)
    translated_text = db.Column(db.Text, nullable=False)
    evidence_excerpt = db.Column(db.Text, default="", nullable=False)
    content_type = db.Column(db.String(30), nullable=False)  # direct_quote | paraphrase
    original_work = db.Column(db.String(300), default="", nullable=False)
    passage_reference = db.Column(db.String(300), default="", nullable=False)
    verification_status = db.Column(db.String(30), nullable=False)  # verified | partially_verified
    verification_note = db.Column(db.Text, default="", nullable=False)
    source_text_note = db.Column(db.Text, default="", nullable=False)
    research_notes = db.Column(db.Text, default="", nullable=False)
    topic_label = db.Column(db.String(180), default="", nullable=False)
    # Provenance and language metadata. Nullable for backward-compatible migration.
    original_language = db.Column(db.String(120), default="", nullable=False)
    source_text_language = db.Column(db.String(120), default="", nullable=False)
    translation_author = db.Column(db.String(255), default="", nullable=False)
    source_edition = db.Column(db.Text, default="", nullable=False)
    metadata_evidence_excerpt = db.Column(db.Text, default="", nullable=False)
    metadata_review_status = db.Column(db.String(60), default="human_review_required", nullable=False)
    evidence_source_url = db.Column(db.Text, default="", nullable=False)
    evidence_source_title = db.Column(db.String(500), default="", nullable=False)
    semantic_review_status = db.Column(db.String(80), default="human_review_required", nullable=False)
    semantic_review_assessment = db.Column(db.String(60), default="", nullable=False)
    semantic_review_notes = db.Column(db.Text, default="", nullable=False)
    editorial_review_status = db.Column(db.String(60), default="pending_human_review", nullable=False)
    editorial_review_notes = db.Column(db.Text, default="", nullable=False)
    editorial_reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    editorial_reviewer_id = db.Column(db.Integer, nullable=True)
    embedding = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    published_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    philosopher = db.relationship("Philosopher", back_populates="daily_entries")
    sources = db.relationship("Source", back_populates="daily_entry", cascade="all, delete-orphan")
    bookmarks = db.relationship("Bookmark", back_populates="daily_entry", cascade="all, delete-orphan")
    reading_history = db.relationship("ReadingHistory", back_populates="daily_entry", cascade="all, delete-orphan")
    editorial_revisions = db.relationship(
        "EditorialRevision", back_populates="daily_entry", cascade="all, delete-orphan",
        order_by="EditorialRevision.created_at.desc()"
    )

    def to_dict(self, user_id=None, include_research=False):
        bookmarked = False
        if user_id:
            bookmarked = Bookmark.query.filter_by(user_id=user_id, daily_philosophy_id=self.id).first() is not None
        data = {
            "id": self.id,
            "publication_date": self.publication_date.isoformat(),
            "philosopher": self.philosopher.to_dict() if self.philosopher else None,
            "original_text": self.original_text,
            "translated_text": self.translated_text,
            "content_type": self.content_type,
            "original_work": self.original_work,
            "passage_reference": self.passage_reference,
            "verification_status": self.verification_status,
            "verification_note": self.verification_note,
            "source_text_note": self.source_text_note,
            "topic_label": self.topic_label,
            "original_language": self.original_language or "",
            "source_text_language": self.source_text_language or "",
            "translation_author": self.translation_author or "",
            "source_edition": self.source_edition or "",
            "metadata_evidence_excerpt": self.metadata_evidence_excerpt or "",
            "metadata_review_status": self.metadata_review_status or "legacy_not_assessed",
            "evidence_excerpt": self.evidence_excerpt or "",
            "evidence_source_url": self.evidence_source_url or "",
            "evidence_source_title": self.evidence_source_title or "",
            "semantic_review_status": self.semantic_review_status or "legacy_not_assessed",
            "semantic_review_assessment": self.semantic_review_assessment or "",
            "semantic_review_notes": self.semantic_review_notes or "",
            "editorial_review_status": self.editorial_review_status or "pending_human_review",
            "editorial_review_notes": self.editorial_review_notes or "",
            "editorial_reviewed_at": self.editorial_reviewed_at.isoformat() if self.editorial_reviewed_at else None,
            "bookmarked": bookmarked,
            "sources": [s.to_dict() for s in self.sources],
        }
        if include_research:
            data["research_notes"] = self.research_notes
        return data


class EditorialRevision(db.Model):
    """Immutable snapshot of a human-approved editorial text revision."""
    id = db.Column(db.Integer, primary_key=True)
    daily_philosophy_id = db.Column(
        db.Integer, db.ForeignKey("daily_philosophy.id"), nullable=False, index=True
    )
    reviewer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True, index=True)
    reviewer_email_snapshot = db.Column(db.String(255), default="", nullable=False)
    previous_text = db.Column(db.Text, nullable=False)
    revised_text = db.Column(db.Text, nullable=False)
    content_type = db.Column(db.String(30), nullable=False, default="paraphrase")
    decision = db.Column(db.String(30), nullable=False, default="approved")
    change_note = db.Column(db.Text, nullable=False)
    previous_editorial_status = db.Column(db.String(60), default="", nullable=False)
    previous_editorial_review_notes = db.Column(db.Text, default="", nullable=False)
    previous_editorial_reviewer_id = db.Column(db.Integer, nullable=True)
    previous_editorial_reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    evidence_source_url = db.Column(db.Text, nullable=False)
    evidence_source_title = db.Column(db.String(500), default="", nullable=False)
    evidence_excerpt = db.Column(db.Text, nullable=False)
    original_language = db.Column(db.String(120), default="", nullable=False)
    source_text_language = db.Column(db.String(120), default="", nullable=False)
    translation_author = db.Column(db.String(255), default="", nullable=False)
    source_edition = db.Column(db.Text, default="", nullable=False)
    metadata_evidence_excerpt = db.Column(db.Text, default="", nullable=False)
    metadata_review_status = db.Column(db.String(60), default="", nullable=False)
    verification_status_at_review = db.Column(db.String(30), default="", nullable=False)
    semantic_review_status_at_review = db.Column(db.String(80), default="", nullable=False)
    semantic_review_assessment_at_review = db.Column(db.String(60), default="", nullable=False)
    semantic_review_notes_at_review = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    daily_entry = db.relationship("DailyPhilosophy", back_populates="editorial_revisions")
    reviewer = db.relationship("User", back_populates="editorial_revisions")

    def to_dict(self):
        return {
            "id": self.id,
            "daily_philosophy_id": self.daily_philosophy_id,
            "reviewer_id": self.reviewer_id,
            "reviewer_email": self.reviewer_email_snapshot or (self.reviewer.email if self.reviewer else "administrator tidak tersedia"),
            "previous_text": self.previous_text,
            "revised_text": self.revised_text,
            "content_type": self.content_type,
            "decision": self.decision,
            "change_note": self.change_note,
            "previous_editorial_status": self.previous_editorial_status,
            "previous_editorial_review_notes": self.previous_editorial_review_notes,
            "previous_editorial_reviewer_id": self.previous_editorial_reviewer_id,
            "previous_editorial_reviewed_at": self.previous_editorial_reviewed_at.isoformat() if self.previous_editorial_reviewed_at else None,
            "evidence_source_url": self.evidence_source_url,
            "evidence_source_title": self.evidence_source_title,
            "evidence_excerpt": self.evidence_excerpt,
            "original_language": self.original_language,
            "source_text_language": self.source_text_language,
            "translation_author": self.translation_author,
            "source_edition": self.source_edition,
            "metadata_evidence_excerpt": self.metadata_evidence_excerpt,
            "metadata_review_status": self.metadata_review_status,
            "verification_status_at_review": self.verification_status_at_review,
            "semantic_review_status_at_review": self.semantic_review_status_at_review,
            "semantic_review_assessment_at_review": self.semantic_review_assessment_at_review,
            "semantic_review_notes_at_review": self.semantic_review_notes_at_review,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Source(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    daily_philosophy_id = db.Column(db.Integer, db.ForeignKey("daily_philosophy.id"), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    author = db.Column(db.String(255), default="", nullable=False)
    source_type = db.Column(db.String(80), nullable=False)
    url = db.Column(db.Text, nullable=False)
    domain = db.Column(db.String(255), default="", nullable=False)
    is_primary = db.Column(db.Boolean, default=False, nullable=False)
    reliability_notes = db.Column(db.Text, default="", nullable=False)
    authority_class = db.Column(db.String(100), default="", nullable=False)
    publication_type = db.Column(db.String(100), default="", nullable=False)
    language = db.Column(db.String(120), default="", nullable=False)
    edition_details = db.Column(db.Text, default="", nullable=False)
    evidence_excerpt = db.Column(db.Text, default="", nullable=False)
    evidence_role = db.Column(db.String(60), default="context_only", nullable=False)
    quality_tier = db.Column(db.String(100), default="unassessed", nullable=False)
    quality_assessment = db.Column(db.Text, default="", nullable=False)
    directly_accessed = db.Column(db.Boolean, default=False, nullable=False)
    evidence_text_match = db.Column(db.Boolean, default=False, nullable=False)
    quality_priority = db.Column(db.Integer, default=0, nullable=False)
    accessed_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    daily_entry = db.relationship("DailyPhilosophy", back_populates="sources")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "source_type": self.source_type,
            "url": self.url,
            "domain": self.domain,
            "is_primary": self.is_primary,
            "reliability_notes": self.reliability_notes,
            "authority_class": self.authority_class or self.source_type,
            "authority_label": {
                "primary_text_repository": "Repositori teks primer",
                "academic_secondary": "Referensi akademis sekunder",
                "academic_university_publication": "Publikasi akademis universitas",
                "university_repository_unassessed": "Repositori universitas — jenis dokumen belum dinilai",
                "web_source": "Sumber web pendukung",
            }.get(self.authority_class or self.source_type, "Sumber belum diklasifikasikan"),
            "publication_type": self.publication_type or "",
            "language": self.language or "",
            "edition_details": self.edition_details or "",
            "evidence_excerpt": self.evidence_excerpt or "",
            "evidence_role": self.evidence_role or "context_only",
            "quality_tier": self.quality_tier or "unassessed",
            "quality_assessment": self.quality_assessment or "",
            "directly_accessed": bool(self.directly_accessed),
            "evidence_text_match": bool(self.evidence_text_match),
            "quality_priority": int(self.quality_priority or 0),
        }


class ResearchCandidateMemory(db.Model):
    """Durable record of ideas considered during daily research.

    Candidate memory is not a publication and must never be shown to readers.
    It exists to avoid cycling through rejected/duplicate ideas and to make the
    research process auditable for administrators.
    """
    id = db.Column(db.Integer, primary_key=True)
    target_date = db.Column(db.Date, nullable=False, index=True)
    philosopher_id = db.Column(db.Integer, db.ForeignKey("philosopher.id"), nullable=True, index=True)
    philosopher_name = db.Column(db.String(180), nullable=False)
    category_key = db.Column(db.String(80), default="", nullable=False)
    category_name = db.Column(db.String(150), default="", nullable=False)
    historical_period = db.Column(db.String(120), default="", nullable=False)
    philosophical_tradition = db.Column(db.String(180), default="", nullable=False)
    tradition_family = db.Column(db.String(160), default="Unclassified tradition", nullable=False, index=True)
    topic_label = db.Column(db.String(180), default="", nullable=False)
    idea_summary = db.Column(db.Text, default="", nullable=False)
    candidate_text = db.Column(db.Text, default="", nullable=False)
    content_type = db.Column(db.String(30), default="", nullable=False)
    original_work = db.Column(db.String(300), default="", nullable=False)
    passage_reference = db.Column(db.String(300), default="", nullable=False)
    evidence_excerpt = db.Column(db.Text, default="", nullable=False)
    source_url = db.Column(db.Text, default="", nullable=False)
    source_title = db.Column(db.String(500), default="", nullable=False)
    source_quality_report = db.Column(db.Text, default="{}", nullable=False)
    decision_status = db.Column(db.String(60), nullable=False, index=True)
    decision_reason = db.Column(db.Text, default="", nullable=False)
    published_entry_id = db.Column(db.Integer, db.ForeignKey("daily_philosophy.id"), nullable=True, index=True)
    duplicate_target_type = db.Column(db.String(40), default="", nullable=False)
    duplicate_target_id = db.Column(db.Integer, nullable=True)
    similarity_method = db.Column(db.String(60), default="", nullable=False)
    similarity_score = db.Column(db.Float, nullable=True)
    idea_fingerprint = db.Column(db.String(64), default="", nullable=False, index=True)
    embedding = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    philosopher = db.relationship("Philosopher")

    def to_dict(self):
        try:
            quality = json.loads(self.source_quality_report or "{}")
        except (TypeError, ValueError):
            quality = {}
        return {
            "id": self.id,
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "philosopher_id": self.philosopher_id,
            "philosopher_name": self.philosopher_name,
            "category_key": self.category_key,
            "category_name": self.category_name,
            "historical_period": self.historical_period,
            "philosophical_tradition": self.philosophical_tradition,
            "tradition_family": self.tradition_family,
            "topic_label": self.topic_label,
            "idea_summary": self.idea_summary,
            "candidate_text": self.candidate_text,
            "content_type": self.content_type,
            "original_work": self.original_work,
            "passage_reference": self.passage_reference,
            "evidence_excerpt": self.evidence_excerpt,
            "source_url": self.source_url,
            "source_title": self.source_title,
            "source_quality_report": quality,
            "decision_status": self.decision_status,
            "decision_reason": self.decision_reason,
            "published_entry_id": self.published_entry_id,
            "duplicate_target_type": self.duplicate_target_type,
            "duplicate_target_id": self.duplicate_target_id,
            "similarity_method": self.similarity_method,
            "similarity_score": self.similarity_score,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PhilosopherReference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    philosopher_id = db.Column(db.Integer, db.ForeignKey("philosopher.id"), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    url = db.Column(db.Text, nullable=False)
    source_type = db.Column(db.String(80), nullable=False)
    domain = db.Column(db.String(255), default="", nullable=False)
    is_primary = db.Column(db.Boolean, default=False, nullable=False)
    reliability_notes = db.Column(db.Text, default="", nullable=False)
    first_seen_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint("philosopher_id", "url", name="uq_philosopher_reference_url"),)

    philosopher = db.relationship("Philosopher", back_populates="references")

    def to_dict(self):
        return {"title": self.title, "url": self.url, "source_type": self.source_type,
                "domain": self.domain, "is_primary": self.is_primary,
                "reliability_notes": self.reliability_notes}


class Bookmark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    daily_philosophy_id = db.Column(db.Integer, db.ForeignKey("daily_philosophy.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint("user_id", "daily_philosophy_id", name="uq_user_bookmark"),)

    user = db.relationship("User", back_populates="bookmarks")
    daily_entry = db.relationship("DailyPhilosophy", back_populates="bookmarks")


class ReadingHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    daily_philosophy_id = db.Column(db.Integer, db.ForeignKey("daily_philosophy.id"), nullable=False)
    last_read_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint("user_id", "daily_philosophy_id", name="uq_user_reading"),)

    user = db.relationship("User", back_populates="reading_history")
    daily_entry = db.relationship("DailyPhilosophy", back_populates="reading_history")


class UserPreference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    key = db.Column(db.String(80), nullable=False)
    value = db.Column(db.Text, nullable=False)
    __table_args__ = (db.UniqueConstraint("user_id", "key", name="uq_user_preference"),)
    user = db.relationship("User", back_populates="preferences")


class AppSetting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class GenerationLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    target_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False)  # started, published, failed, skipped
    message = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class PhilosophicalConcept(db.Model):
    """A concept node proposed or approved for the admin knowledge map."""
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    name = db.Column(db.String(180), nullable=False, index=True)
    description = db.Column(db.Text, default="", nullable=False)
    domain = db.Column(db.String(100), default="", nullable=False)
    review_status = db.Column(db.String(40), default="proposed", nullable=False, index=True)
    origin = db.Column(db.String(40), default="ai_suggestion", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)

    entry_mappings = db.relationship("EntryConcept", back_populates="concept", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id, "slug": self.slug, "name": self.name,
            "description": self.description, "domain": self.domain,
            "review_status": self.review_status, "origin": self.origin,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EntryConcept(db.Model):
    """Proposed/approved evidence-linked concept mapping for a daily entry."""
    id = db.Column(db.Integer, primary_key=True)
    daily_philosophy_id = db.Column(db.Integer, db.ForeignKey("daily_philosophy.id"), nullable=False, index=True)
    concept_id = db.Column(db.Integer, db.ForeignKey("philosophical_concept.id"), nullable=False, index=True)
    mapping_note = db.Column(db.Text, default="", nullable=False)
    evidence_anchor = db.Column(db.Text, default="", nullable=False)
    extraction_method = db.Column(db.String(40), default="ai_advisory", nullable=False)
    confidence = db.Column(db.String(20), default="low", nullable=False)
    review_status = db.Column(db.String(40), default="proposed", nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    daily_entry = db.relationship("DailyPhilosophy")
    concept = db.relationship("PhilosophicalConcept", back_populates="entry_mappings")
    __table_args__ = (db.UniqueConstraint("daily_philosophy_id", "concept_id", name="uq_entry_concept_mapping"),)

    def to_dict(self):
        return {
            "id": self.id, "daily_philosophy_id": self.daily_philosophy_id,
            "concept_id": self.concept_id, "concept": self.concept.to_dict() if self.concept else None,
            "mapping_note": self.mapping_note, "evidence_anchor": self.evidence_anchor,
            "extraction_method": self.extraction_method, "confidence": self.confidence,
            "review_status": self.review_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ResearchPlan(db.Model):
    """Admin-reviewed, date-scoped plan; never a publication by itself."""
    id = db.Column(db.Integer, primary_key=True)
    target_date = db.Column(db.Date, nullable=False, index=True)
    title = db.Column(db.String(240), nullable=False)
    focus_area = db.Column(db.String(180), default="", nullable=False)
    rationale = db.Column(db.Text, default="", nullable=False)
    gap_analysis_json = db.Column(db.Text, default="{}", nullable=False)
    candidate_philosophers_json = db.Column(db.Text, default="[]", nullable=False)
    concept_focus_json = db.Column(db.Text, default="[]", nullable=False)
    source_queries_json = db.Column(db.Text, default="[]", nullable=False)
    status = db.Column(db.String(40), default="draft", nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    review_note = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    used_at = db.Column(db.DateTime(timezone=True), nullable=True)

    discoveries = db.relationship("SourceDiscoveryLead", back_populates="plan", cascade="all, delete-orphan")

    def to_dict(self, include_discoveries=False):
        try:
            gaps = json.loads(self.gap_analysis_json or "{}")
        except (TypeError, ValueError):
            gaps = {}
        try:
            candidates = json.loads(self.candidate_philosophers_json or "[]")
        except (TypeError, ValueError):
            candidates = []
        try:
            concepts = json.loads(self.concept_focus_json or "[]")
        except (TypeError, ValueError):
            concepts = []
        try:
            queries = json.loads(self.source_queries_json or "[]")
        except (TypeError, ValueError):
            queries = []
        data = {
            "id": self.id, "target_date": self.target_date.isoformat() if self.target_date else None,
            "title": self.title, "focus_area": self.focus_area, "rationale": self.rationale,
            "gap_analysis": gaps, "candidate_philosophers": candidates,
            "concept_focus": concepts, "source_queries": queries, "status": self.status,
            "review_note": self.review_note, "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "used_at": self.used_at.isoformat() if self.used_at else None,
        }
        if include_discoveries:
            data["discoveries"] = [item.to_dict() for item in self.discoveries]
        return data


class SourceDiscoveryLead(db.Model):
    """A candidate source found during planning; never evidence until separately validated."""
    id = db.Column(db.Integer, primary_key=True)
    research_plan_id = db.Column(db.Integer, db.ForeignKey("research_plan.id"), nullable=False, index=True)
    philosopher_name = db.Column(db.String(180), default="", nullable=False)
    title = db.Column(db.String(500), nullable=False)
    url = db.Column(db.Text, nullable=False)
    domain = db.Column(db.String(255), default="", nullable=False)
    snippet = db.Column(db.Text, default="", nullable=False)
    authority_class = db.Column(db.String(100), default="web_source", nullable=False)
    quality_tier = db.Column(db.String(100), default="unassessed", nullable=False)
    quality_assessment = db.Column(db.Text, default="", nullable=False)
    directly_accessed = db.Column(db.Boolean, default=False, nullable=False)
    evidence_text_match = db.Column(db.Boolean, default=False, nullable=False)
    review_status = db.Column(db.String(40), default="pending_review", nullable=False, index=True)
    discovered_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    review_note = db.Column(db.Text, default="", nullable=False)

    plan = db.relationship("ResearchPlan", back_populates="discoveries")
    __table_args__ = (db.UniqueConstraint("research_plan_id", "url", name="uq_plan_discovery_url"),)

    def to_dict(self):
        return {
            "id": self.id, "research_plan_id": self.research_plan_id,
            "philosopher_name": self.philosopher_name, "title": self.title, "url": self.url,
            "domain": self.domain, "snippet": self.snippet, "authority_class": self.authority_class,
            "quality_tier": self.quality_tier, "quality_assessment": self.quality_assessment,
            "directly_accessed": bool(self.directly_accessed),
            "evidence_text_match": bool(self.evidence_text_match),
            "review_status": self.review_status, "review_note": self.review_note,
            "discovered_at": self.discovered_at.isoformat() if self.discovered_at else None,
        }


class IntellectualRelation(db.Model):
    """Human-reviewed, evidence-backed relation between philosophers or concepts."""
    id = db.Column(db.Integer, primary_key=True)
    left_type = db.Column(db.String(30), nullable=False)  # philosopher | concept
    left_id = db.Column(db.Integer, nullable=False, index=True)
    right_type = db.Column(db.String(30), nullable=False)
    right_id = db.Column(db.Integer, nullable=False, index=True)
    relation_type = db.Column(db.String(40), nullable=False)  # influence, disagreement, parallel, development, critique, shared_context
    title = db.Column(db.String(240), nullable=False)
    description = db.Column(db.Text, default="", nullable=False)
    evidence_excerpt = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.Text, nullable=False)
    source_title = db.Column(db.String(500), default="", nullable=False)
    source_authority = db.Column(db.String(100), default="unassessed", nullable=False)
    review_status = db.Column(db.String(40), default="pending_review", nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    review_note = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    __table_args__ = (db.UniqueConstraint(
        "left_type", "left_id", "right_type", "right_id", "relation_type",
        name="uq_intellectual_relation_pair_type"
    ),)


class IntellectualTimelineEvent(db.Model):
    """Source-backed historical/intellectual event; only approved events are public."""
    id = db.Column(db.Integer, primary_key=True)
    philosopher_id = db.Column(db.Integer, db.ForeignKey("philosopher.id"), nullable=True, index=True)
    concept_id = db.Column(db.Integer, db.ForeignKey("philosophical_concept.id"), nullable=True, index=True)
    year_start = db.Column(db.Integer, nullable=True)  # BCE years are negative
    year_end = db.Column(db.Integer, nullable=True)
    date_label = db.Column(db.String(120), default="", nullable=False)
    date_precision = db.Column(db.String(40), default="approximate", nullable=False)
    event_type = db.Column(db.String(50), default="intellectual_context", nullable=False)
    title = db.Column(db.String(240), nullable=False)
    description = db.Column(db.Text, default="", nullable=False)
    evidence_excerpt = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.Text, nullable=False)
    source_title = db.Column(db.String(500), default="", nullable=False)
    source_authority = db.Column(db.String(100), default="unassessed", nullable=False)
    review_status = db.Column(db.String(40), default="pending_review", nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    review_note = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)


class ComparisonStudy(db.Model):
    """User-initiated comparison; findings remain private to their owner."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    subject_label = db.Column(db.String(300), default="", nullable=False)
    philosopher_ids_json = db.Column(db.Text, default="[]", nullable=False)
    result_json = db.Column(db.Text, default="{}", nullable=False)
    sources_json = db.Column(db.Text, default="[]", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    def to_dict(self):
        try:
            result = json.loads(self.result_json or "{}")
        except (TypeError, ValueError):
            result = {}
        try:
            sources = json.loads(self.sources_json or "[]")
        except (TypeError, ValueError):
            sources = []
        try:
            philosopher_ids = json.loads(self.philosopher_ids_json or "[]")
        except (TypeError, ValueError):
            philosopher_ids = []
        return {"id": self.id, "question": self.question, "subject_label": self.subject_label,
                "philosopher_ids": philosopher_ids, "result": result, "sources": sources,
                "created_at": self.created_at.isoformat() if self.created_at else None}


class OriginalTextExploration(db.Model):
    """User-initiated study guide for an original work; sources are research leads until verified."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    philosopher_id = db.Column(db.Integer, db.ForeignKey("philosopher.id"), nullable=True, index=True)
    philosopher_name = db.Column(db.String(180), default="", nullable=False)
    work_title = db.Column(db.String(300), nullable=False)
    question = db.Column(db.Text, default="", nullable=False)
    original_language = db.Column(db.String(120), default="", nullable=False)
    guide_json = db.Column(db.Text, default="{}", nullable=False)
    sources_json = db.Column(db.Text, default="[]", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    def to_dict(self):
        try:
            guide = json.loads(self.guide_json or "{}")
        except (TypeError, ValueError):
            guide = {}
        try:
            sources = json.loads(self.sources_json or "[]")
        except (TypeError, ValueError):
            sources = []
        return {"id": self.id, "philosopher_id": self.philosopher_id,
                "philosopher_name": self.philosopher_name, "work_title": self.work_title,
                "question": self.question, "original_language": self.original_language,
                "guide": guide, "sources": sources,
                "created_at": self.created_at.isoformat() if self.created_at else None}


class KnowledgeCollection(db.Model):
    """Private collection owned by one account."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    items = db.relationship("KnowledgeCollectionItem", back_populates="collection", cascade="all, delete-orphan", order_by="KnowledgeCollectionItem.created_at.desc()")

    def to_dict(self, include_items=False):
        data = {"id": self.id, "title": self.title, "description": self.description,
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "item_count": len(self.items)}
        if include_items:
            data["items"] = [item.to_dict() for item in self.items]
        return data


class KnowledgeCollectionItem(db.Model):
    """Polymorphic reference to an accessible library object."""
    id = db.Column(db.Integer, primary_key=True)
    collection_id = db.Column(db.Integer, db.ForeignKey("knowledge_collection.id"), nullable=False, index=True)
    item_type = db.Column(db.String(40), nullable=False)  # daily_entry, concept, philosopher, comparison, text_exploration
    item_id = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    collection = db.relationship("KnowledgeCollection", back_populates="items")
    __table_args__ = (db.UniqueConstraint("collection_id", "item_type", "item_id", name="uq_collection_item"),)

    def to_dict(self):
        return {"id": self.id, "collection_id": self.collection_id,
                "item_type": self.item_type, "item_id": self.item_id,
                "notes": self.notes, "created_at": self.created_at.isoformat() if self.created_at else None}
