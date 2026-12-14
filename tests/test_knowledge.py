"""Document provenance, structured model output and live PostgreSQL retrieval."""

import json
from unittest.mock import patch

import httpx
import pytest

from smartprocess.knowledge import (
    DocumentError, KnowledgeModelError, KnowledgeUnavailable, Source,
    answer_from_sources, parse_document,
)


def text_pdf() -> bytes:
    """One synthetic text page, including a real cross-reference table."""
    stream = b"BT /F1 12 Tf 12 60 Td (Synthetic process manual) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 100] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    content = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(content))
        content.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(content)
    content.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets:
        content.extend(f"{offset:010d} 00000 n \n".encode())
    content.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(content)


def test_pdf_text_has_page_reference():
    _, chunks = parse_document("demo.pdf", text_pdf())
    assert [(chunk.locator, chunk.text) for chunk in chunks] == [
        ("Seite 1", "Synthetic process manual")
    ]


def test_txt_chunks_stay_locatable():
    name, rows = parse_document("../guide.txt", ("Übung\n\n" + "A" * 1300).encode())
    assert name == "guide.txt"
    assert [row.locator for row in rows] == ["Zeile 1", "Zeile 3 · Abschnitt 1", "Zeile 3 · Abschnitt 2"]
    assert rows[-1].text == "A" * 100


def test_csv_records_include_headers_and_preserve_quoted_multiline_fields():
    _, rows = parse_document("demo.csv", b'Prozess;Regel\n"Versand";"Frist; intern\n24 h"\n')
    assert rows[0].locator == "Datensatz 2"
    assert rows[0].text == "Prozess: Versand | Regel: Frist; intern\n24 h"


@pytest.mark.parametrize(("filename", "content"), [
    ("empty.txt", b""), ("corrupt.pdf", b"invalid"), ("binary.txt", b"A\x00B"),
    ("data.csv", b"Typ,Wert\nA,1,2"), ("file.exe", b"invalid"), ("encoding.txt", b"\xff"),
])
def test_invalid_document(filename, content):
    with pytest.raises(DocumentError):
        parse_document(filename, content)


def test_live_knowledge_workflow(client):
    content = b"Einleitung\nReklamationen werden vom Serviceteam geprueft."
    file = {"file": ("handbuch.txt", content, "text/plain")}
    response = client.post("/knowledge/documents", files=file)
    assert response.status_code == 200, response.text
    document = response.json()
    assert document["segment_count"] == 2
    assert client.post("/knowledge/documents", files=file).json()["id"] == document["id"]
    assert document in client.get("/knowledge/documents").json()
    result = client.post("/knowledge/ask", json={"question": "Wer prüft Reklamationen?"}).json()
    assert result["mode"] == "extracts"
    source = next(item for item in result["sources"] if item["document_id"] == document["id"])
    assert source["locator"] == "Zeile 2"
    url = f"/knowledge/documents/{document['id']}/segments/{source['id']}"
    assert client.get(url).json() == source
    assert source["text"] in result["answer"]
    assert client.get(f"/knowledge/documents/0/segments/{source['id']}").status_code == 404
    assert client.post("/knowledge/ask", json={"question": "Xyzzyquux"}).json()["mode"] == "no_match"
    assert client.post("/knowledge/ask", json={"question": "   "}).status_code == 422


def test_upload_limit(client):
    result = client.post("/knowledge/documents", files={"file": ("large.txt", b"x" * (2097152 + 1))})
    assert result.status_code == 413


SOURCE = Source(id=42, document_id=2, filename="guide.txt", locator="Zeile 1", text="Die Frist beträgt zwölf Tage.")


def ollama_answer():
    return answer_from_sources("Welche Frist gilt?", [SOURCE], "ollama", "http://localhost:11434", "demo")


@pytest.mark.parametrize("selection", [
    {"selection": 2}, {"selection": -1}, {"selection": "1"}, {"selection": 1, "answer": "erfunden"},
])
def test_unsupported_model_citation_rejected(selection):
    with patch("smartprocess.knowledge.httpx.post") as post:
        post.return_value.json.return_value = {"message": {"content": json.dumps(selection)}}
        with pytest.raises(KnowledgeModelError):
            ollama_answer()


def test_model_supported_quote():
    with patch("smartprocess.knowledge.httpx.post") as post:
        post.return_value.json.return_value = {"message": {"content": '{"selection":1}'}}
        result = ollama_answer()
        assert result.mode == "ollama" and result.sources == [SOURCE]
        assert result.answer == SOURCE.text


def test_model_abstains_on_insufficient_evidence():
    with patch("smartprocess.knowledge.httpx.post") as post:
        post.return_value.json.return_value = {"message": {"content": '{"selection":0}'}}
        assert ollama_answer().mode == "no_match"


def test_unavailable_model():
    with patch("smartprocess.knowledge.httpx.post", side_effect=httpx.ConnectError("offline")):
        with pytest.raises(KnowledgeUnavailable):
            ollama_answer()

@pytest.mark.parametrize("provider", ["rules", "ollama"])
def test_question_in_source_is_not_the_answer(provider):
    question = "Welche Prüffrist gilt?"
    fact = "Die Prüffrist beträgt sieben Werktage."
    source = SOURCE.model_copy(update={"text": f"{question} {fact} Ein anderer Prozess dauert länger."})
    with patch("smartprocess.knowledge.httpx.post") as post:
        post.return_value.json.return_value = {"message": {"content": '{"selection":1}'}}
        answer = answer_from_sources(question, [source], provider, "http://localhost", "demo")
    assert answer.answer == fact
    assert [(s.filename, s.locator) for s in answer.sources] == [("guide.txt", "Zeile 1")]


@pytest.mark.parametrize("provider", ["rules", "ollama"])
def test_question_without_an_answer_in_source(provider):
    question = "Welche Prüffrist gilt?"
    source = SOURCE.model_copy(update={"text": question})
    with patch("smartprocess.knowledge.httpx.post") as post:
        post.return_value.json.return_value = {"message": {"content": '{"selection":1}'}}
        answer = answer_from_sources(question, [source], provider, "http://localhost", "demo")
    assert answer.mode == "no_match"
    assert answer.sources == []


def test_partial_topic_match_does_not_answer_cost_question():
    answer = answer_from_sources("Welche Kosten hat die Frist?", [SOURCE], "rules", "", "")
    assert answer.mode == "no_match"

def test_duration_question_needs_temporal_evidence():
    question = "Wie lange dauert die Prüfung?"
    intro = SOURCE.model_copy(update={"text": "Die Prüfung erfolgt intern."})
    timing = SOURCE.model_copy(update={"text": "Die Prüfung dauert sieben Werktage."})
    assert answer_from_sources(question, [intro], "rules", "", "").mode == "no_match"
    assert answer_from_sources(question, [intro, timing], "rules", "", "").answer == timing.text
