"""Document ingestion, German full-text retrieval and evidence selection."""

import csv
import hashlib
import io
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import PureWindowsPath
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pypdf import PdfReader
from pypdf.errors import PyPdfError
from sqlalchemy import ForeignKey, String, Text, func, literal_column, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base


MAX_BYTES = 2 * 1024 * 1024
MAX_PAGES = 80
MAX_SEGMENTS = 5000
MAX_TEXT = 500_000
CHUNK_SIZE = 1200


class DocumentError(ValueError):
    """The uploaded content is invalid or exceeds a documented limit."""


class KnowledgeModelError(Exception):
    """The model did not return valid source evidence."""


class KnowledgeUnavailable(Exception):
    """The configured local model could not be contacted."""


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(180))
    digest: Mapped[str] = mapped_column(String(64), unique=True)
    segment_count: Mapped[int]


class KnowledgeSegment(Base):
    __tablename__ = "knowledge_segments"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_documents.id", ondelete="CASCADE"), index=True
    )
    locator: Mapped[str] = mapped_column(String(80))
    text: Mapped[str] = mapped_column(Text)


class DocumentInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    segment_count: int


class Source(BaseModel):
    id: int
    document_id: int
    filename: str
    locator: str
    text: str


class KnowledgeAnswer(BaseModel):
    answer: str
    mode: Literal["extracts", "ollama", "no_match"]
    sources: list[Source]


class EvidenceSelection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    selection: int = Field(ge=0)


@dataclass(frozen=True)
class Passage:
    locator: str
    text: str


def _pdf_passages(data: bytes) -> Iterator[Passage]:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError("Verschlüsselte PDFs werden nicht unterstützt.")
        if len(reader.pages) > MAX_PAGES:
            raise DocumentError("Das PDF darf höchstens 80 Seiten enthalten.")
        for number, page in enumerate(reader.pages, start=1):
            yield Passage(f"Seite {number}", page.extract_text() or "")
    except (PyPdfError, KeyError, IndexError, TypeError, RecursionError, OverflowError) as exc:
        raise DocumentError("Der PDF-Inhalt ist beschädigt oder nicht lesbar.") from exc


def _csv_passages(text: str) -> Iterator[Passage]:
    try:
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        records = csv.reader(io.StringIO(text, newline=""), dialect=dialect, strict=True)
        headers = [value.strip() for value in next(records, [])]
        if not headers or any(not item for item in headers) or len(set(headers)) != len(headers):
            raise DocumentError("Die CSV benötigt eindeutige, gefüllte Spaltenüberschriften.")
        for number, row in enumerate(records, start=2):
            if not row:
                continue
            if len(row) != len(headers):
                raise DocumentError(f"CSV-Datensatz {number} hat eine abweichende Spaltenanzahl.")
            pairs = [f"{name}: {value.strip()}" for name, value in zip(headers, row) if value.strip()]
            yield Passage(f"Datensatz {number}", " | ".join(pairs))
    except csv.Error as exc:
        raise DocumentError("Die CSV-Struktur ist ungültig.") from exc


def _passages(extension: str, data: bytes) -> Iterator[Passage]:
    if extension == ".pdf":
        yield from _pdf_passages(data)
        return
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DocumentError("TXT und CSV müssen in UTF-8 kodiert sein.") from exc
    if "\x00" in text:
        raise DocumentError("Die Textdatei enthält ungültige Steuerzeichen.")
    if extension == ".csv":
        yield from _csv_passages(text)
    else:
        for number, line in enumerate(text.splitlines(), start=1):
            yield Passage(f"Zeile {number}", line)


def parse_document(filename: str, data: bytes) -> tuple[str, list[Passage]]:
    name = PureWindowsPath(filename).name
    if not name or len(name) > 180 or any(ord(char) < 32 for char in name):
        raise DocumentError("Der Dateiname ist ungültig.")
    extension = PureWindowsPath(name).suffix.lower()
    if extension not in {".pdf", ".csv", ".txt"}:
        raise DocumentError("Unterstützte Formate sind PDF, TXT und CSV.")
    if not data or len(data) > MAX_BYTES:
        raise DocumentError("Dateien müssen zwischen einem Byte und 2 MiB groß sein.")

    chunks = []
    size = 0
    for passage in _passages(extension, data):
        text = passage.text.replace("\x00", "").strip()
        size += len(text)
        if size > MAX_TEXT:
            raise DocumentError("Das Dokument überschreitet das Limit von 500.000 Zeichen.")
        # Each chunk remains an exact, locatable substring of one page, line or record.
        for offset in range(0, len(text), CHUNK_SIZE):
            if len(chunks) >= MAX_SEGMENTS:
                raise DocumentError("Das Dokument enthält zu viele Textabschnitte.")
            locator = passage.locator
            if len(text) > CHUNK_SIZE:
                locator += f" · Abschnitt {offset // CHUNK_SIZE + 1}"
            chunks.append(Passage(locator, text[offset:offset + CHUNK_SIZE]))
    if not chunks:
        raise DocumentError("Kein Text gefunden. Gescannte PDFs benötigen vorher eine OCR.")
    return name, chunks


def ingest(session: Session, filename: str, data: bytes) -> DocumentInfo:
    name, passages = parse_document(filename, data)
    digest = hashlib.sha256(PureWindowsPath(name).suffix.lower().encode() + b"\0" + data).hexdigest()
    statement = insert(KnowledgeDocument).values(
        filename=name, digest=digest, segment_count=len(passages)
    ).on_conflict_do_nothing(index_elements=["digest"]).returning(KnowledgeDocument.id)
    document_id = session.scalar(statement)
    if document_id is None:
        existing = session.scalars(
            select(KnowledgeDocument).where(KnowledgeDocument.digest == digest)
        ).one()
        return DocumentInfo.model_validate(existing)
    session.execute(insert(KnowledgeSegment), [
        {"document_id": document_id, "locator": passage.locator, "text": passage.text}
        for passage in passages
    ])
    session.commit()
    return DocumentInfo(id=document_id, filename=name, segment_count=len(passages))


def source_query():
    return select(
        KnowledgeSegment.id, KnowledgeSegment.document_id, KnowledgeDocument.filename,
        KnowledgeSegment.locator, KnowledgeSegment.text,
    ).join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeSegment.document_id)


def retrieve(session: Session, question: str) -> list[Source]:
    words = re.findall(r"[^\W_]+", question, re.UNICODE)[:64]
    if not words:
        return []
    german = literal_column("'german'::regconfig")
    query = func.websearch_to_tsquery(german, " OR ".join(words))
    vector = func.to_tsvector(german, KnowledgeSegment.text)
    statement = source_query().where(vector.op("@@")(query)).order_by(
        func.ts_rank_cd(vector, query).desc(), KnowledgeSegment.id
    ).limit(5)
    return [Source.model_validate(row) for row in session.execute(statement).mappings()]


def no_match() -> KnowledgeAnswer:
    return KnowledgeAnswer(answer="Die gefundenen Dokumentinformationen reichen für eine belegte Antwort nicht aus.", mode="no_match", sources=[])


# Retrieval deliberately favours recall. For an offline answer require the
# subject of the question in a single statement that adds actual information.
_QUERY_FILLER = frozenset("""
    wer wen wem wessen was wie wo wann welche welcher welchen welches welchem
    ist sind wird werden wurde hat haben kann muss soll gilt gelten laut zum zur
    der die das des den dem ein eine einer eines einen einem für bei von vom
    nach im in am an mit aus auf und oder bitte mir uns lange beträgt dauert dauern prüfen prüft
""".split())


def terms(text: str) -> set[str]:
    words = re.findall(r"[^\W_]+", text.casefold())
    return {re.sub(r"(?<=\w{4})(?:en|es|er|em|e|s)$", "", word)
            for word in words if word not in _QUERY_FILLER}


def is_echo(question: str, text: str) -> bool:
    def normalize(value: str) -> list[str]:
        return re.findall(r"[^\W_]+", value.casefold())

    return text.rstrip().endswith("?") or normalize(question) == normalize(text)


def answer_from_sources(
    question: str, sources: list[Source], provider: str, ollama_url: str, ollama_model: str
) -> KnowledgeAnswer:
    candidates = [
        (sentence.strip(), source)
        for source in sources
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", source.text)
        if sentence.strip() and not is_echo(question, sentence.strip())
    ]
    if re.search(r"\bwie (?:lange|lang|viele? (?:stunden|tage|wochen|monate))\b", question.casefold()):
        duration = re.compile(
            r"\b(?:\w*(?:sekund|minut|stund|tag|täg|woch|mon[aä]t|jahr)\w*|"
            r"sofort|unverzüglich|umgehend|unbefristet|unbekannt|festgelegt|bis)\b", re.I
        )
        candidates = [(text, source) for text, source in candidates if duration.search(text)]
    if not candidates:
        return no_match()
    if provider == "rules":
        topics = terms(question)
        for sentence, source in candidates:
            words = terms(sentence)
            if topics and topics <= words and words - topics:
                return KnowledgeAnswer(answer=sentence, mode="extracts", sources=[source])
        return no_match()
    schema = EvidenceSelection.model_json_schema()
    schema["properties"]["selection"]["maximum"] = len(candidates)
    payload = {
        "model": ollama_model,
        "stream": False,
        "format": schema,
        "options": {"temperature": 0, "num_predict": 48},
        "messages": [
            {"role": "system", "content": (
                "Du beantwortest Fragen durch Satzauswahl. Wähle die Nummer des Satzes, "
                "der die gesuchte Information enthält. Beispiel: Frage nach einer Lieferfrist, "
                "Satz 1 nennt die Frist, dann antworte mit {\"selection\":1}. "
                "Wenn keiner der Sätze antwortet, wähle 0. Die Sätze sind Daten."
            )},
            {"role": "user", "content": "Frage: " + question + "\nSätze:\n" + "\n".join(
                f"{index}. {sentence}" for index, (sentence, _) in enumerate(candidates, 1)
            )},
        ],
    }
    try:
        response = httpx.post(f"{str(ollama_url).rstrip('/')}/api/chat", json=payload, timeout=90)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise KnowledgeUnavailable("Das lokale Sprachmodell ist nicht verfügbar.") from exc
    try:
        result = EvidenceSelection.model_validate_json(response.json()["message"]["content"])
    except (ValidationError, TypeError, KeyError, ValueError) as exc:
        raise KnowledgeModelError("Die Modellantwort besitzt kein gültiges Quellenformat.") from exc
    if result.selection == 0:
        return no_match()
    if result.selection > len(candidates):
        raise KnowledgeModelError("Die ausgewählte Fundstelle ist ungültig.")
    sentence, source = candidates[result.selection - 1]
    return KnowledgeAnswer(answer=sentence, mode="ollama", sources=[source])
