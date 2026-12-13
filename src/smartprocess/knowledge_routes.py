"""HTTP boundary for the internal document library."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_session
from .knowledge import (
    MAX_BYTES, DocumentError, DocumentInfo, KnowledgeAnswer, KnowledgeDocument,
    KnowledgeModelError, KnowledgeSegment, KnowledgeUnavailable, Source,
    answer_from_sources, ingest, retrieve, source_query,
)


router = APIRouter(prefix="/knowledge", tags=["Wissen"])
Database = Annotated[Session, Depends(get_session)]


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    question: str = Field(min_length=3, max_length=800)


@router.post("/documents", response_model=DocumentInfo)
def upload_document(session: Database, file: Annotated[UploadFile, File()]) -> DocumentInfo:
    try:
        content = file.file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "Die Datei überschreitet 2 MiB.")
        return ingest(session, file.filename or "", content)
    except DocumentError as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        file.file.close()


@router.get("/documents", response_model=list[DocumentInfo])
def list_documents(session: Database) -> list[DocumentInfo]:
    rows = session.scalars(select(KnowledgeDocument).order_by(KnowledgeDocument.id.desc()))
    return [DocumentInfo.model_validate(row) for row in rows]


@router.get("/documents/{document_id}/segments/{segment_id}", response_model=Source)
def read_source(document_id: int, segment_id: int, session: Database) -> Source:
    query = source_query().where(
        KnowledgeSegment.document_id == document_id, KnowledgeSegment.id == segment_id
    )
    record = session.execute(query).mappings().one_or_none()
    if record is None:
        raise HTTPException(404, "Die Fundstelle existiert nicht.")
    return Source.model_validate(record)


@router.post("/ask", response_model=KnowledgeAnswer)
def ask_knowledge(request: Question, session: Database) -> KnowledgeAnswer:
    sources = retrieve(session, request.question)
    # Retrieval is read-only. Release the connection before waiting for inference.
    session.rollback()
    settings = get_settings()
    try:
        return answer_from_sources(
            request.question, sources, settings.provider, settings.ollama_url, settings.ollama_model
        )
    except KnowledgeUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    except KnowledgeModelError as exc:
        raise HTTPException(502, str(exc)) from exc
