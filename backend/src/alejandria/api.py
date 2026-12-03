import json
import logging
import os
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI, File, Form, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import core, documents, jobs, publishing
from .contracts import (
    ApprovalRequest, Chapter, Decision, ExportRequest, Figure, Manuscript, Processing, Reconstruction, Review,
)

app = FastAPI(title="Alejandría", version="0.1.0")
STUDIO_ORIGINS = {"http://localhost:5173", "http://127.0.0.1:5173"}
STUDIO_ORIGINS.update(origin for origin in os.getenv("ALEJANDRIA_EXTRA_ORIGINS", "").split(",") if origin)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "api", "testserver"])
app.add_middleware(CORSMiddleware, allow_origins=sorted(STUDIO_ORIGINS),
                   allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type"])
router = APIRouter(prefix="/api/v1")
logger = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def trace(request: Request, call_next):
    request_id = core.identifier()
    # Restrict browser write requests, including simple cross-origin form submissions.
    origin = request.headers.get("origin")
    allowed = STUDIO_ORIGINS | {"http://localhost:8000", "http://127.0.0.1:8000"}
    if request.method not in {"GET", "HEAD", "OPTIONS"} and origin and origin not in allowed:
        return JSONResponse({"detail": "Origen no permitido"}, 403)
    if request.method == "POST" and request.url.path == "/api/v1/books":
        length = request.headers.get("content-length")
        if length and length.isdecimal() and int(length) > core.max_upload_bytes() + 1024 * 1024:
            return JSONResponse({"detail": "El PDF supera el límite de tamaño"}, 413)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    logger.info(json.dumps({"request": request_id, "method": request.method, "path": request.url.path,
                            "status": response.status_code}))
    return response


@app.exception_handler(core.InputError)
def input_error(_request, exc):
    code = 404 if isinstance(exc, core.Missing) else 409 if isinstance(exc, core.Conflict) else 422
    return JSONResponse({"detail": str(exc)}, code)


@router.get("/health")
def health():
    with core.db() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}


@router.get("/books")
def books(limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    return core.list_books(limit, offset)


@router.post("/books", status_code=201)
def ingest(file: Annotated[UploadFile, File()], title: Annotated[str, Form(max_length=300)] = "",
           author: Annotated[str, Form(max_length=300)] = ""):
    return documents.ingest(file.file, title, author)


@router.get("/books/{book_id}")
def get_book(book_id: str):
    return core.book(book_id)


@router.get("/books/{book_id}/source")
def get_source(book_id: str):
    core.book(book_id)
    return FileResponse(core.original(book_id), media_type="application/pdf")


@router.get("/books/{book_id}/source/integrity")
def source_integrity(book_id: str):
    return core.verify_original(book_id)


@router.get("/books/{book_id}/pages")
def list_pages(book_id: str, limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    count = core.book(book_id)["pages"]
    return {"total": count, "pages": list(range(offset + 1, min(count, offset + limit) + 1))}


@router.get("/books/{book_id}/pages/{page}/image")
def image(book_id: str, page: int, dpi: int = Query(110, ge=72, le=250)):
    return FileResponse(documents.view_page(book_id, page, dpi), media_type="image/png")


@router.post("/books/{book_id}/figures", status_code=201)
def figure(book_id: str, body: Figure):
    return documents.extract_figure(book_id, **body.model_dump())


@router.get("/books/{book_id}/figures/{figure_id}")
def get_figure(book_id: str, figure_id: str):
    core.book(book_id)
    path = core.folder(book_id) / "assets" / "figures" / f"{core.check_id(figure_id)}.png"
    if not path.is_file():
        raise core.Missing("Figura no disponible")
    return FileResponse(path, media_type="image/png")


@router.get("/books/{book_id}/chapters")
@router.get("/books/{book_id}/structure")
def structure(book_id: str):
    return core.chapters(book_id)


@router.post("/books/{book_id}/chapters", status_code=201)
def chapter(book_id: str, body: Chapter):
    return core.add_chapter(book_id, **body.model_dump())


@router.post("/books/{book_id}/chapters/{chapter_id}/approve")
def approve_chapter(book_id: str, chapter_id: str):
    return core.approve_chapter(book_id, chapter_id)


@router.get("/books/{book_id}/structure/candidates")
def analyze(book_id: str, run: str):
    return documents.analyze(book_id, run)


@router.post("/books/{book_id}/ocr", status_code=202)
def ocr(book_id: str, body: Processing):
    return documents.start_processing(book_id, body.model_dump())


@router.post("/books/{book_id}/preprocess", status_code=202)
def preprocess(book_id: str, body: Processing):
    return documents.start_processing(book_id, body.model_dump(), "preprocess")


@router.get("/books/{book_id}/ocr/{run}/{page}")
def ocr_result(book_id: str, run: str, page: int):
    return documents.result(book_id, run, page)


@router.get("/books/{book_id}/ocr/{run}/{page}/image")
def ocr_image(book_id: str, run: str, page: int):
    return FileResponse(documents.result_path(book_id, run, page, "png"), media_type="image/png")


@router.get("/books/{book_id}/compare")
def compare(book_id: str, first: str, second: str, page: int):
    return documents.compare(book_id, first, second, page)


@router.get("/books/{book_id}/audit")
def audit(book_id: str, run: str, page: int):
    return documents.audit(book_id, run, page)


@router.get("/books/{book_id}/manuscript")
def manuscript(book_id: str, revision: str | None = None):
    return core.manuscript(book_id, revision)


@router.put("/books/{book_id}/manuscript")
def save(book_id: str, body: Manuscript):
    return core.save_manuscript(book_id, body.markdown, body.expected)


@router.post("/books/{book_id}/manuscript/reconstruct")
def reconstruct(book_id: str, body: Reconstruction):
    return documents.reconstruct(book_id, **body.model_dump())


@router.get("/books/{book_id}/revisions")
def revisions(book_id: str):
    return core.revision_history(book_id)


@router.post("/books/{book_id}/approvals", status_code=201)
def approve(book_id: str, body: ApprovalRequest):
    return core.approve_revision(book_id, **body.model_dump())


@router.get("/books/{book_id}/reviews")
def reviews(book_id: str, state: str | None = None):
    return core.list_reviews(book_id, state)


@router.post("/books/{book_id}/reviews", status_code=201)
def create_review(book_id: str, body: Review):
    return core.add_review(book_id, **body.model_dump())


@router.get("/books/{book_id}/reviews/{review_id}/history")
def review_history(book_id: str, review_id: str):
    return core.review_history(book_id, review_id)


@router.post("/books/{book_id}/reviews/{review_id}/decision")
def decide(book_id: str, review_id: str, body: Decision):
    return core.decide_review(book_id, review_id, **body.model_dump())


@router.get("/jobs")
def all_jobs(book_id: str | None = None, limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    return jobs.list_jobs(book_id, limit, offset)


@router.get("/jobs/{job}")
def job_detail(job: str):
    return jobs.get_job(job)


@router.get("/jobs/{job}/logs")
def logs(job: str):
    return jobs.get_logs(job)


@router.post("/jobs/{job}/{action}")
def job_action(job: str, action: Literal["retry", "cancel"]):
    return jobs.change_state(job, action)


@router.get("/engines")
def engines():
    return documents.engine_status()


@router.get("/models")
def models():
    return documents.engine_status()


@router.get("/templates")
def templates():
    return publishing.TEMPLATES


@router.get("/books/{book_id}/exports")
def list_exports(book_id: str):
    core.book(book_id)
    with core.db() as conn:
        return [jobs.unpack(row) for row in core.rows(conn, "SELECT * FROM jobs WHERE book=? AND kind='export' "
                                                       "ORDER BY created DESC", (book_id,))]


@router.post("/books/{book_id}/exports", status_code=202)
def export(book_id: str, body: ExportRequest):
    return publishing.create_export(book_id, body.model_dump())


@router.get("/books/{book_id}/exports/{job}/validation")
def validate_export(book_id: str, job: str):
    return publishing.validate_export(book_id, job)


@router.get("/books/{book_id}/exports/{job}/download")
def download(book_id: str, job: str):
    path = publishing.export_path(publishing.export_job(book_id, job))
    return FileResponse(path, filename=path.name)


@router.get("/notifications")
def notifications(after: int = Query(0, ge=0)):
    with core.db() as conn:
        return core.rows(conn, "SELECT * FROM notifications WHERE id>? ORDER BY id DESC LIMIT 100", (after,))


@router.get("/system")
def system():
    with core.db() as conn:
        queries = {
            "books": "SELECT count(*) FROM books",
            "chapters": "SELECT count(*) FROM chapters",
            "pages": "SELECT coalesce(sum(pages),0) FROM books",
            "active_jobs": "SELECT count(*) FROM jobs WHERE state IN ('queued','running')",
            "reviews": "SELECT count(*) FROM reviews WHERE state IN ('open','proposed')",
        }
        return {key: conn.execute(sql).fetchone()[0] for key, sql in queries.items()}


app.include_router(router)
