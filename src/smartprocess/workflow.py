"""Application service for human review, optimistic concurrency and event recording."""

from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .config import Settings
from .models import Inquiry, ReviewEvent
from .providers import Profile, ProviderError, get_provider, profiles


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


    @field_validator("*")
    @classmethod
    def validate_text(cls, value: object) -> object:
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("Text darf keine Nullzeichen enthalten.")
        return value


class NewInquiry(InputModel):
    profile_id: str = Field(min_length=1, max_length=40)
    subject: str = Field(min_length=1, max_length=160)
    message: str = Field(min_length=1, max_length=6000)


class VersionInput(InputModel):
    version: int = Field(ge=1, strict=True)


class ReviewInput(VersionInput):
    decision: Literal["approve", "rework"]
    category: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)
    draft: str = Field(min_length=1, max_length=4000)
    reviewer: str = Field(min_length=1, max_length=80)
    note: str = Field(default="", max_length=1000)


def get_profile(profile_id: str) -> Profile:
    if profile_id not in profiles():
        raise HTTPException(422, "Unbekanntes Branchenprofil.")
    return profiles()[profile_id]


def get_inquiry(session: Session, inquiry_id: int) -> Inquiry:
    inquiry = session.get(Inquiry, inquiry_id)
    if inquiry is None:
        raise HTTPException(404, "Vorgang nicht gefunden.")
    return inquiry


def event(inquiry: Inquiry, action: str, actor: str, note: str) -> ReviewEvent:
    snapshot = {name: getattr(inquiry, name) for name in (
        "status", "version", "category", "department", "reference",
        "draft", "provider", "analysis_error")}
    return ReviewEvent(inquiry_id=inquiry.id, action=action, actor=actor, note=note,
                       created_at=datetime.now(UTC), snapshot=snapshot)


def ensure_editable(inquiry: Inquiry, version: int) -> None:
    if inquiry.status == "approved" or inquiry.version != version:
        raise HTTPException(409, "Der Vorgang ist abgeschlossen oder wurde geändert. Bitte neu laden.")


def change(session: Session, inquiry_id: int, version: int, values: dict,
           action: str, actor: str, note: str) -> Inquiry:
    # The version predicate and snapshot insert share a single transaction.
    statement = (update(Inquiry).where(Inquiry.id == inquiry_id, Inquiry.version == version,
                                       Inquiry.status != "approved")
                 .values(**values, version=version + 1).returning(Inquiry.id))
    if session.scalar(statement) is None:
        session.rollback()
        raise HTTPException(409, "Die Änderung ist veraltet. Bitte den Vorgang neu laden.")
    updated = session.scalars(select(Inquiry).where(Inquiry.id == inquiry_id)
                              .execution_options(populate_existing=True)).one()
    session.add(event(updated, action, actor, note))
    session.commit()
    session.expire(updated)
    return updated


def analyze_inquiry(session: Session, inquiry_id: int, version: int, settings: Settings) -> Inquiry:
    inquiry = get_inquiry(session, inquiry_id)
    ensure_editable(inquiry, version)
    profile = get_profile(inquiry.profile_id)
    subject, message = inquiry.subject, inquiry.message
    # Release the DB connection before a potentially slow HTTP request.
    session.commit()
    try:
        analysis = get_provider(settings).analyze(profile, subject, message)
    except ProviderError as error:
        return change(session, inquiry_id, version,
                      {"analysis_error": str(error), "provider": settings.provider,
                       "status": "needs_rework"},
                      "analysis_failed", settings.provider, str(error))
    return change(session, inquiry_id, version,
                  {**analysis.model_dump(), "provider": settings.provider,
                   "department": profile.categories[analysis.category], "analysis_error": None,
                   "status": "pending_review"},
                  "analyzed_with_template" if analysis.used_reply_fallback else "analyzed",
                  settings.provider, "Ungeeignete Modellauswahl. Regelbasierte Antwortvorlage verwendet."
                  if analysis.used_reply_fallback else "Analysevorschlag gespeichert.")


def create_inquiry(session: Session, request: NewInquiry, settings: Settings) -> Inquiry:
    profile = get_profile(request.profile_id)
    inquiry = Inquiry(**request.model_dump(), version=1, status="pending_review",
                      created_at=datetime.now(UTC), category="Sonstiges",
                      department=profile.categories["Sonstiges"], draft="", provider=settings.provider)
    session.add(inquiry)
    session.flush()
    inquiry_id = inquiry.id
    session.add(event(inquiry, "created", "System", "Anfrage erfasst."))
    session.commit()
    return analyze_inquiry(session, inquiry_id, 1, settings)


def review_inquiry(session: Session, inquiry_id: int, review: ReviewInput) -> Inquiry:
    inquiry = get_inquiry(session, inquiry_id)
    ensure_editable(inquiry, review.version)
    categories = get_profile(inquiry.profile_id).categories
    if review.category not in categories or review.department not in categories.values():
        raise HTTPException(422, "Kategorie oder Fachabteilung gehört nicht zum Branchenprofil.")
    if review.decision == "rework" and not review.note:
        raise HTTPException(422, "Bitte die gewünschte Überarbeitung beschreiben.")
    approved = review.decision == "approve"
    return change(session, inquiry_id, review.version,
                  {"category": review.category, "department": review.department,
                   "draft": review.draft, "status": "approved" if approved else "needs_rework",
                   "approved_at": datetime.now(UTC) if approved else None, "analysis_error": None},
                  "approved" if approved else "rework_requested", review.reviewer, review.note)
