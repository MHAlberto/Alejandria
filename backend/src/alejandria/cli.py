import json
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError
from rich import print_json

from . import core, documents, jobs, publishing
from .contracts import ExportRequest, Processing

app = typer.Typer(no_args_is_help=True, help="Preservación y edición documental local.")
books = typer.Typer(no_args_is_help=True)
models = typer.Typer(no_args_is_help=True)
queue = typer.Typer(no_args_is_help=True)
app.add_typer(books, name="books")
app.add_typer(models, name="models")
app.add_typer(queue, name="jobs")


def show(function, *args, **kwargs):
    try:
        print_json(json.dumps(function(*args, **kwargs), ensure_ascii=False))
    except (core.InputError, ValidationError, OSError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def doctor():
    show(lambda: {"workspace": str(core.ROOT), "engines": documents.engine_status(),
                  "books": len(core.list_books())})


@app.command()
def status(book_id: str | None = None):
    if book_id is None:
        show(lambda: {"books": core.list_books(), "jobs": jobs.list_jobs()})
        return
    show(lambda: {"book": core.book(book_id), "chapters": core.chapters(book_id),
                  "jobs": jobs.list_jobs(book_id), "reviews": core.list_reviews(book_id)})


@books.command("list")
def books_list():
    show(core.list_books)


@books.command("ingest")
def books_ingest(filename: Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)],
                 title: str = "", author: str = ""):
    with filename.open("rb") as file:
        show(documents.ingest, file, title, author)


@app.command()
def analyze(book_id: str, run: str):
    show(documents.analyze, book_id, run)


def process(kind, book_id, first, last, chapter, engine, lang, dpi, denoise):
    def submit():
        params = Processing(first=first, last=last or first, chapter=chapter, engine=engine,
                            lang=lang, dpi=dpi, denoise=denoise).model_dump()
        return documents.start_processing(book_id, params, kind)
    show(submit)


@app.command()
def preprocess(book_id: str, first: int = 1, last: int = 0, chapter: str | None = None,
               dpi: int = 250, denoise: bool = False):
    process("preprocess", book_id, first, last, chapter, "tesseract", "spa", dpi, denoise)


@app.command()
def ocr(book_id: str, first: int = 1, last: int = 0, chapter: str | None = None,
        engine: str = "tesseract", lang: str = "spa", dpi: int = 250, denoise: bool = False):
    process("ocr", book_id, first, last, chapter, engine, lang, dpi, denoise)


@app.command()
def compare(book_id: str, first_run: str, second_run: str, page: int):
    show(documents.compare, book_id, first_run, second_run, page)


@app.command()
def reconstruct(book_id: str, run: str, chapter: str | None = None, expected: str | None = None):
    show(documents.reconstruct, book_id, run, expected, chapter)


@app.command()
def audit(book_id: str, run: str, page: int):
    show(documents.audit, book_id, run, page)


@app.command()
def review(book_id: str):
    show(core.list_reviews, book_id)


@app.command("export")
def export_command(book_id: str, format: str, template: str | None = None, final: bool = False):
    show(lambda: publishing.create_export(book_id, ExportRequest(
        format=format, template=template, final=final).model_dump()))


@app.command()
def benchmark(book_id: str, run: str, page: int,
              reference: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]):
    show(lambda: documents.benchmark(book_id, run, page, reference.read_text(encoding="utf-8")))


@models.command("list")
def model_list():
    show(documents.engine_status)


@models.command("test")
def model_test(book_id: str, engine: str = "tesseract", page: int = 1, lang: str = "spa"):
    process("ocr", book_id, page, page, None, engine, lang, 220, False)


@queue.command("list")
def job_list(book_id: str | None = None):
    show(jobs.list_jobs, book_id)


@queue.command("status")
def job_status(job_id: str):
    show(jobs.get_job, job_id)


@queue.command("logs")
def job_logs(job_id: str):
    show(jobs.get_logs, job_id)


@queue.command("cancel")
def job_cancel(job_id: str):
    show(jobs.change_state, job_id, "cancel")


@queue.command("retry")
def job_retry(job_id: str):
    show(jobs.change_state, job_id, "retry")
