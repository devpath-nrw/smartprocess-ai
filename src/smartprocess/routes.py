"""HTTP endpoints for configuration, inquiry review and aggregate process metrics."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import extract, func, or_, select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .db import get_session
from .models import Inquiry
from .providers import profiles
from .workflow import (NewInquiry, ReviewInput, VersionInput, analyze_inquiry, create_inquiry,
                       get_inquiry, review_inquiry)

router = APIRouter()
Db = Annotated[Session, Depends(get_session)]
Config = Annotated[Settings, Depends(get_settings)]
Status = Literal["pending_review", "needs_rework", "approved"]


class ProfileView(BaseModel):
    id: str
    label: str
    categories: dict[str, str]
    departments: list[str]


class InquiryView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    profile_id: str
    subject: str
    message: str
    status: Status
    version: int
    created_at: datetime
    approved_at: datetime | None
    category: str
    department: str
    draft: str
    reference: str | None
    provider: str
    analysis_error: str | None


class EventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    action: str
    actor: str
    note: str
    created_at: datetime
    snapshot: dict


class InquiryDetail(InquiryView):
    history: list[EventView]


class Metrics(BaseModel):
    total: int
    pending: int
    approved: int
    median_minutes: float | None
    by_status: dict[str, int]
    by_category: dict[str, int]


@router.get("/profiles")
def list_profiles() -> list[ProfileView]:
    return [ProfileView(id=key, label=profile.label, categories=profile.categories,
                        departments=sorted(set(profile.categories.values())))
            for key, profile in profiles().items()]


@router.post("/inquiries", status_code=201, response_model=InquiryDetail)
def create(request: NewInquiry, session: Db, settings: Config) -> Inquiry:
    return create_inquiry(session, request, settings)


@router.get("/inquiries", response_model=list[InquiryView])
def search(session: Db, profile_id: str | None = None, status: Status | None = None,
           department: str | None = None, q: Annotated[str, Query(max_length=160)] = "",
           limit: Annotated[int, Query(ge=1, le=200)] = 50,
           offset: Annotated[int, Query(ge=0)] = 0) -> list[Inquiry]:
    query = select(Inquiry)
    if profile_id:
        query = query.where(Inquiry.profile_id == profile_id)
    if status:
        query = query.where(Inquiry.status == status)
    if department:
        query = query.where(Inquiry.department == department)
    if q.strip():
        query = query.where(or_(*(column.icontains(q.strip(), autoescape=True)
                                  for column in (Inquiry.subject, Inquiry.message, Inquiry.reference))))
    return list(session.scalars(query.order_by(Inquiry.id.desc()).offset(offset).limit(limit)))


@router.get("/inquiries/{inquiry_id}", response_model=InquiryDetail)
def detail(inquiry_id: int, session: Db) -> Inquiry:
    return get_inquiry(session, inquiry_id)


@router.post("/inquiries/{inquiry_id}/analyze", response_model=InquiryDetail)
def analyze(inquiry_id: int, request: VersionInput, session: Db, settings: Config) -> Inquiry:
    return analyze_inquiry(session, inquiry_id, request.version, settings)


@router.post("/inquiries/{inquiry_id}/review", response_model=InquiryDetail)
def review(inquiry_id: int, request: ReviewInput, session: Db) -> Inquiry:
    return review_inquiry(session, inquiry_id, request)


@router.get("/metrics")
def metrics(session: Db) -> Metrics:
    by_status = dict(session.execute(select(Inquiry.status, func.count()).group_by(Inquiry.status)).all())
    by_category = dict(session.execute(select(Inquiry.category, func.count()).group_by(Inquiry.category)).all())
    minutes = extract("epoch", Inquiry.approved_at - Inquiry.created_at) / 60.0
    median = session.scalar(select(func.percentile_cont(0.5).within_group(minutes))
                            .where(Inquiry.approved_at.is_not(None)))
    total = sum(by_status.values())
    approved = by_status.get("approved", 0)
    return Metrics(total=total, pending=total-approved, approved=approved, median_minutes=median,
                   by_status=by_status, by_category=by_category)
