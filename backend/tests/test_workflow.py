import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image, ImageDraw, ImageFont

from alejandria import core, jobs, publishing
from alejandria.api import app
from alejandria.contracts import Processing
from alejandria.engine import parse_tsv


def scan_bytes():
    image = Image.new("RGB", (800, 460), "white")
    ImageDraw.Draw(image).text((70, 95), "Archivo de prueba", font=ImageFont.load_default(32), fill="black")
    stream = io.BytesIO()
    image.save(stream, "PDF", resolution=120)
    return stream.getvalue()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "ROOT", tmp_path)
    with TestClient(app) as test_client:
        yield test_client


def ingest(client):
    response = client.post("/api/v1/books", files={"file": ("scan.pdf", scan_bytes())},
                           data={"title": "Archivo de prueba"})
    assert response.status_code == 201, response.text
    return response.json()


def test_ingest_view_and_path_restriction(client):
    book = ingest(client)
    assert book["pages"] == 1
    assert not book["digital"]
    prefix = "/api/v1/books/" + book["id"]
    assert client.get(prefix + "/source").content.startswith(b"%PDF")
    assert client.get(prefix + "/pages/1/image").content.startswith(b"\x89PNG")
    assert client.get(prefix + "/source/integrity").json()["valid"]
    figure = client.post(prefix + "/figures", json={"page": 1, "region": [0.1, 0.1, 0.2, 0.2]})
    assert figure.status_code == 201
    assert client.get(prefix + "/figures/" + figure.json()["id"]).content.startswith(b"\x89PNG")
    assert client.get(prefix + "/pages/2/image").status_code == 422
    assert client.get("/api/v1/books/arbitrary/source").status_code == 404
    assert client.post("/api/v1/books", files={"file": ("bad.pdf", b"invalid")}).status_code == 422
    assert client.post("/api/v1/books", headers={"Origin": "https://untrusted.example"},
                       files={"file": ("scan.pdf", scan_bytes())}).status_code == 403


def test_revision_conflict_and_stale_approval(client):
    book = ingest(client)
    prefix = "/api/v1/books/" + book["id"]
    revision = client.put(prefix + "/manuscript", json={"markdown": "# Test", "expected": None}).json()["id"]
    assert client.post(prefix + "/approvals", json={"revision": revision, "reviewer": "Lector"}).status_code == 201
    first = client.post(prefix + "/exports", json={"format": "md", "final": True})
    assert first.status_code == 202
    duplicate = client.put(prefix + "/manuscript", json={"markdown": "# Test", "expected": revision})
    assert duplicate.json()["id"] == revision
    assert client.put(prefix + "/manuscript", json={"markdown": "# Cambio", "expected": revision}).status_code == 200
    assert client.put(prefix + "/manuscript", json={"markdown": "# Conflicto", "expected": revision}).status_code == 409
    assert client.post(prefix + "/exports", json={"format": "md", "final": True}).status_code == 409
    with core.db() as conn, pytest.raises(core.Conflict):
        publishing.assert_final(conn, book["id"], revision)


def test_review_history_is_audited(client):
    prefix = "/api/v1/books/" + ingest(client)["id"]
    review = client.post(prefix + "/reviews", json={"page": 1, "kind": "text", "reason": "Consulta",
                                                  "recognized": "A", "proposed": "B"}).json()
    decision = prefix + "/reviews/" + review["id"] + "/decision"
    assert client.post(decision, json={"state": "accepted", "proposed": "C"}).status_code == 200
    assert client.post(decision, json={"state": "rejected"}).status_code == 409
    history = client.get(prefix + "/reviews/" + review["id"] + "/history").json()
    assert [row["proposed"] for row in history] == ["B", "C"]


def test_job_exclusive_claim_recovery_and_cancel(client):
    book = ingest(client)
    job = jobs.enqueue(book["id"], "ocr", Processing().model_dump(), 1)
    with ThreadPoolExecutor(max_workers=4) as workers:
        claims = list(workers.map(lambda i: jobs.claim(("ocr",), f"worker-{i}"), range(4)))
    assert sum(claim is not None for claim in claims) == 1
    with core.db(write=True) as conn:
        conn.execute("UPDATE jobs SET lease=0 WHERE id=?", (job["id"],))
    assert jobs.claim(("ocr",), "recovery")["id"] == job["id"]
    jobs.change_state(job["id"], "cancel")
    with pytest.raises(core.Conflict):
        jobs.checkpoint(job["id"], "recovery", 10)
    jobs.release(job["id"], "recovery")
    assert jobs.change_state(job["id"], "retry")["state"] == "queued"


def test_tsv_coordinates_and_confidence():
    tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
           "5\t1\t2\t3\t4\t1\t2\t3\t4\t5\t91.2\tÁrbol\n")
    assert parse_tsv(tsv)["words"] == [{"text": "Árbol", "bbox": [2, 3, 4, 5], "confidence": 91.2}]


def test_markdown_resources_are_local(tmp_path):
    ast = {"blocks": [{"t": "Image", "c": [["", [], []], [], ["https://example.com/image.png", ""]]}]}
    with pytest.raises(core.InputError):
        publishing.prepare_ast(ast, tmp_path, tmp_path)


def test_main_templates_are_selected_by_format(client):
    prefix = "/api/v1/books/" + ingest(client)["id"]
    assert client.put(prefix + "/manuscript", json={"markdown": "# Muestra", "expected": None}).is_success
    exports = prefix + "/exports"
    for format_name, template in (("pdf", "typst-a5"), ("epub", "epub-sigil")):
        response = client.post(exports, json={"format": format_name})
        assert response.status_code == 202
        assert response.json()["params"]["template"] == template
    assert client.post(exports, json={"format": "epub", "template": "typst-a5"}).status_code == 422
    assert client.post(exports, json={"format": "pdf", "template": "epub-sigil"}).status_code == 422
    legacy = client.post(exports, json={"format": "pdf", "template": "clasica"})
    assert legacy.json()["params"]["template"] == "clasica"


def test_mcp_discovery_tools_and_restrictions(client):
    core.ensure_root()
    (core.ROOT / "inbox" / "prueba.pdf").write_bytes(scan_bytes())

    async def use_server():
        params = StdioServerParameters(command=sys.executable, args=["-m", "alejandria.mcp"],
                                       env={"ALEJANDRIA_ROOT": str(core.ROOT),
                                            "PYTHONPATH": str(Path(core.__file__).resolve().parents[1])})
        async with stdio_client(params) as (incoming, outgoing):
            async with ClientSession(incoming, outgoing) as session:
                await session.initialize()
                listing = await session.list_tools()
                names = {tool.name for tool in listing.tools}
                assert {"ingest_book", "list_books", "run_ocr", "get_job_status"} <= names
                assert all("approve" not in name for name in names)
                rejected = await session.call_tool("ingest_book", {"filename": "../prueba.pdf"})
                assert rejected.isError
                imported = await session.call_tool("ingest_book", {
                    "filename": "prueba.pdf", "title": "Prueba desde MCP",
                })
                assert not imported.isError
                book, = core.list_books()
                assert book["title"] == "Prueba desde MCP"
                assert core.verify_original(book["id"])["valid"]
                assert not (await session.call_tool("get_book", {"book_id": book["id"]})).isError
                assert (await session.call_tool("get_book", {"book_id": "../etc"})).isError
                outcome = await session.call_tool("run_ocr", {"book_id": book["id"], "processing": {}})
                assert not outcome.isError
                assert jobs.list_jobs(book["id"])[0]["state"] == "queued"

    anyio.run(use_server)
