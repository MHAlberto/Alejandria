import hashlib
import json
import os
import re
import shutil
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

import pypdfium2 as pdfium

ROOT = Path(os.getenv("ALEJANDRIA_ROOT", "/data")).resolve()
LANGUAGES = {"spa", "eng", "fra", "deu", "ita", "por"}
ENGINES = {"tesseract", "paddle", "docling"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
 id TEXT PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, sha256 TEXT NOT NULL,
 pages INTEGER NOT NULL, digital INTEGER NOT NULL, metadata TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS chapters (
 id TEXT PRIMARY KEY, book TEXT REFERENCES books(id), title TEXT NOT NULL,
 first INTEGER NOT NULL, last INTEGER NOT NULL, approved INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS jobs (
 id TEXT PRIMARY KEY, book TEXT REFERENCES books(id), kind TEXT NOT NULL, params TEXT NOT NULL,
 state TEXT NOT NULL, progress INTEGER DEFAULT 0, total INTEGER NOT NULL,
 owner TEXT, lease REAL, error TEXT, created REAL NOT NULL, updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS job_logs (
 id INTEGER PRIMARY KEY, job TEXT REFERENCES jobs(id), message TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS revisions (
 id TEXT PRIMARY KEY, book TEXT REFERENCES books(id), parent TEXT, sha256 TEXT NOT NULL,
 origin TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS approvals (
 id TEXT PRIMARY KEY, book TEXT REFERENCES books(id), revision TEXT REFERENCES revisions(id),
 reviewer TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
 id TEXT PRIMARY KEY, book TEXT REFERENCES books(id), page INTEGER NOT NULL,
 severity TEXT NOT NULL, kind TEXT NOT NULL, recognized TEXT NOT NULL, proposed TEXT NOT NULL,
 reason TEXT NOT NULL, author TEXT NOT NULL, state TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS review_events (
 id INTEGER PRIMARY KEY, review TEXT REFERENCES reviews(id), state TEXT NOT NULL,
 proposed TEXT NOT NULL, actor TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS notifications (
 id INTEGER PRIMARY KEY, book TEXT REFERENCES books(id), message TEXT NOT NULL, created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS claim_jobs ON jobs(kind,state,created);
CREATE INDEX IF NOT EXISTS book_revisions ON revisions(book,created);
"""


class InputError(ValueError):
    pass


class Missing(InputError):
    pass


class Conflict(InputError):
    pass


def identifier():
    return uuid4().hex


def check_id(value):
    if not re.fullmatch(r"[a-f0-9]{32}", value):
        raise Missing("Identificador inválido")
    return value


def ensure_root():
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "books").mkdir(exist_ok=True)
    (ROOT / "inbox").mkdir(exist_ok=True)


@contextmanager
def db(write=False):
    ensure_root()
    conn = sqlite3.connect(ROOT / "library.sqlite", timeout=25)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        if conn.execute("PRAGMA user_version").fetchone()[0] == 0:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(f"BEGIN IMMEDIATE; {SCHEMA} PRAGMA user_version=1; COMMIT;")
        if write:
            conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def one(conn, sql, args=()):
    row = conn.execute(sql, args).fetchone()
    if row is None:
        raise Missing("No se encontró el registro")
    return dict(row)


def rows(conn, sql, args=()):
    return [dict(row) for row in conn.execute(sql, args)]


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{identifier()}.tmp")
    try:
        temp.write_bytes(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def write_json(path, value):
    atomic(path, json.dumps(value, ensure_ascii=False, indent=2).encode())


def folder(book_id):
    return ROOT / "books" / check_id(book_id)


def original(book_id):
    return folder(book_id) / "source" / "original.pdf"


def verify_original(book_id):
    expected = book(book_id)["sha256"]
    with original(book_id).open("rb") as stream:
        observed = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"expected": expected, "observed": observed, "valid": expected == observed}


def list_books(limit=100, offset=0):
    with db() as conn:
        return rows(conn, "SELECT * FROM books ORDER BY created DESC LIMIT ? OFFSET ?", (limit, offset))


def book(book_id):
    with db() as conn:
        return one(conn, "SELECT * FROM books WHERE id=?", (check_id(book_id),))


def max_upload_bytes():
    return int(os.getenv("ALEJANDRIA_MAX_UPLOAD_MB", "250")) * 1024 * 1024


def ingest(stream, title="", author=""):
    ensure_root()
    book_id = identifier()
    staging = ROOT / f".ingest-{book_id}"
    source = staging / "source" / "original.pdf"
    source.parent.mkdir(parents=True)
    digest = hashlib.sha256()
    limit = max_upload_bytes()
    try:
        with source.open("xb") as output:
            header = stream.read(1024)
            if b"%PDF-" not in header or len(header) > limit:
                raise InputError("El archivo debe ser un PDF válido dentro del límite de tamaño")
            size = len(header)
            output.write(header)
            digest.update(header)
            while chunk := stream.read(1024 * 1024):
                size += len(chunk)
                if size > limit:
                    raise InputError("El PDF supera el límite de tamaño")
                output.write(chunk)
                digest.update(chunk)
        try:
            with closing(pdfium.PdfDocument(source)) as pdf:
                count = len(pdf)
                if not 1 <= count <= 20000:
                    raise InputError("Cantidad de páginas fuera de rango")
                metadata = pdf.get_metadata_dict()
                digital = False
                for index in range(min(count, 5)):
                    with closing(pdf[index]) as page, closing(page.get_textpage()) as text_page:
                        if text_page.count_chars() > 0:
                            digital = True
                            break
        except (pdfium.PdfiumError, ValueError) as exc:
            raise InputError("PDF ilegible, cifrado o inválido") from exc
        title = (title.strip() or metadata.get("Title") or "Sin título")[:300]
        author = (author.strip() or metadata.get("Author") or "")[:300]
        created = time.time()
        write_json(staging / "manifest.json", {
            "id": book_id, "title": title, "author": author, "sha256": digest.hexdigest(),
            "pages": count, "source": "source/original.pdf", "metadata": metadata,
        })
        source.chmod(0o444)
        staging.rename(folder(book_id))
        try:
            with db(write=True) as conn:
                conn.execute("INSERT INTO books VALUES (?,?,?,?,?,?,?,?)", (
                    book_id, title, author, digest.hexdigest(), count, int(digital),
                    json.dumps(metadata, ensure_ascii=False), created,
                ))
        except BaseException:
            original(book_id).chmod(0o644)
            shutil.rmtree(folder(book_id), ignore_errors=True)
            raise
        return book(book_id)
    finally:
        if source.is_file():
            source.chmod(0o644)
        shutil.rmtree(staging, ignore_errors=True)


def ingest_inbox(name, title="", author=""):
    if not name or name in {".", ".."} or "/" in name or "\\" in name:
        raise InputError("Selecciona un archivo PDF de la carpeta inbox por nombre")
    ensure_root()
    inbox = ROOT / "inbox"
    candidate = inbox / name
    if candidate.is_symlink() or candidate.resolve().parent != inbox.resolve() or not candidate.is_file():
        raise Missing("PDF no disponible en inbox")
    with candidate.open("rb") as stream:
        return ingest(stream, title, author)


def page_range(book_id, first, last):
    if not 1 <= first <= last <= book(book_id)["pages"]:
        raise InputError("Rango de páginas inválido")
    return range(first, last + 1)


def chapters(book_id):
    book(book_id)
    with db() as conn:
        return rows(conn, "SELECT * FROM chapters WHERE book=? ORDER BY first, id", (book_id,))


def add_chapter(book_id, title, first, last, approved=False):
    page_range(book_id, first, last)
    title = title.strip()
    if not title:
        raise InputError("Escribe un título para el capítulo")
    chapter_id = identifier()
    with db(write=True) as conn:
        conn.execute("INSERT INTO chapters VALUES (?,?,?,?,?,?)",
                     (chapter_id, book_id, title, first, last, int(approved)))
        return one(conn, "SELECT * FROM chapters WHERE id=?", (chapter_id,))


def approve_chapter(book_id, chapter_id):
    with db(write=True) as conn:
        conn.execute("UPDATE chapters SET approved=1 WHERE book=? AND id=?",
                     (check_id(book_id), check_id(chapter_id)))
        return one(conn, "SELECT * FROM chapters WHERE book=? AND id=?", (book_id, chapter_id))


def get_revision(conn, book_id, revision=None):
    if revision is None:
        row = conn.execute("SELECT * FROM revisions WHERE book=? ORDER BY rowid DESC LIMIT 1",
                           (book_id,)).fetchone()
        return dict(row) if row else None
    return one(conn, "SELECT * FROM revisions WHERE book=? AND id=?", (book_id, check_id(revision)))


def revision_path(book_id, revision):
    return folder(book_id) / "revisions" / f"{check_id(revision)}.md"


def manuscript(book_id, revision=None):
    book(book_id)
    with db() as conn:
        row = get_revision(conn, book_id, revision)
    if row is None:
        return {"book": book_id, "id": None, "markdown": "", "origin": []}
    return {
        **row, "markdown": revision_path(book_id, row["id"]).read_text(encoding="utf-8"),
        "origin": json.loads(row["origin"]),
    }


def revision_history(book_id):
    book(book_id)
    with db() as conn:
        return rows(conn, "SELECT * FROM revisions WHERE book=? ORDER BY rowid DESC", (book_id,))


def save_manuscript(book_id, markdown, expected, origin=None):
    book(book_id)
    revision = identifier()
    data = markdown.encode()
    path = revision_path(book_id, revision)
    with db(write=True) as conn:
        current = get_revision(conn, book_id)
        parent = current["id"] if current else None
        if parent != expected:
            raise Conflict("El manuscrito cambió. Carga la revisión actual antes de guardar")
        if current and current["sha256"] == hashlib.sha256(data).hexdigest():
            return {**current, "markdown": markdown, "origin": json.loads(current["origin"])}
        if origin is None:
            origin = json.loads(current["origin"]) if current else []
        atomic(path, data)
        conn.execute("INSERT INTO revisions VALUES (?,?,?,?,?,?)", (
            revision, book_id, parent, hashlib.sha256(data).hexdigest(), json.dumps(origin), time.time(),
        ))
        if parent and conn.execute("SELECT 1 FROM approvals WHERE revision=?", (parent,)).fetchone():
            notify(conn, book_id, "La revisión anterior ya no autoriza la edición actual")
    return manuscript(book_id, revision)


def approve_revision(book_id, revision, reviewer):
    with db(write=True) as conn:
        current = get_revision(conn, check_id(book_id))
        if not current or current["id"] != revision:
            raise Conflict("Solo se puede aprobar la revisión actual")
        if conn.execute("SELECT 1 FROM reviews WHERE book=? AND state IN ('open','proposed') "
                        "AND severity IN ('high','critical')", (book_id,)).fetchone():
            raise Conflict("Resuelve las incidencias altas y críticas antes de aprobar")
        approval_id = identifier()
        conn.execute("INSERT INTO approvals VALUES (?,?,?,?,?)",
                     (approval_id, book_id, revision, reviewer, time.time()))
        return one(conn, "SELECT * FROM approvals WHERE id=?", (approval_id,))


def notify(conn, book_id, message):
    conn.execute("INSERT INTO notifications(book,message,created) VALUES (?,?,?)",
                 (book_id, message, time.time()))


def list_reviews(book_id, state=None):
    book(book_id)
    with db() as conn:
        return rows(conn, "SELECT * FROM reviews WHERE book=? AND (? IS NULL OR state=?) ORDER BY created DESC",
                    (book_id, state, state))


def add_review(book_id, page, severity, kind, recognized, proposed, reason, author):
    page_range(book_id, page, page)
    review_id = identifier()
    state = "proposed" if proposed else "open"
    with db(write=True) as conn:
        conn.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (review_id, book_id, page, severity, kind, recognized, proposed,
                      reason, author, state, time.time()))
        conn.execute("INSERT INTO review_events(review,state,proposed,actor,created) VALUES (?,?,?,?,?)",
                     (review_id, state, proposed, author, time.time()))
        notify(conn, book_id, f"Incidencia {severity} en la página {page}")
        return one(conn, "SELECT * FROM reviews WHERE id=?", (review_id,))


def review_history(book_id, review_id):
    with db() as conn:
        one(conn, "SELECT id FROM reviews WHERE id=? AND book=?", (check_id(review_id), check_id(book_id)))
        return rows(conn, "SELECT * FROM review_events WHERE review=? ORDER BY id", (review_id,))


def decide_review(book_id, review_id, state, actor, proposed=None):
    with db(write=True) as conn:
        row = one(conn, "SELECT * FROM reviews WHERE id=? AND book=?",
                  (check_id(review_id), check_id(book_id)))
        proposed = row["proposed"] if proposed is None else proposed
        if row["state"] not in {"open", "proposed"}:
            raise Conflict("La incidencia ya fue decidida")
        conn.execute("UPDATE reviews SET state=?, proposed=? WHERE id=?", (state, proposed, review_id))
        conn.execute("INSERT INTO review_events(review,state,proposed,actor,created) VALUES (?,?,?,?,?)",
                     (review_id, state, proposed, actor, time.time()))
        return one(conn, "SELECT * FROM reviews WHERE id=?", (review_id,))
