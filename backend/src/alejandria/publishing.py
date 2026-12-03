import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from . import core, jobs
from .templates import DEFAULTS, TEMPLATES

FORMAT_EXT = {"md": "md", "epub": "epub", "pdf": "pdf", "searchable": "pdf"}
TEMPLATE_DIR = Path(os.getenv("ALEJANDRIA_TEMPLATES", "/app/templates"))


def approval(conn, book_id, revision):
    return conn.execute("SELECT id FROM approvals WHERE book=? AND revision=?",
                        (book_id, revision)).fetchone()


def assert_final(conn, book_id, revision):
    current = core.get_revision(conn, book_id)
    if not current or current["id"] != revision or not approval(conn, book_id, revision):
        raise core.Conflict("La edición final requiere aprobación de la revisión vigente")
    if conn.execute("SELECT 1 FROM reviews WHERE book=? AND state IN ('open','proposed') "
                    "AND severity IN ('high','critical')", (book_id,)).fetchone():
        raise core.Conflict("La edición final tiene incidencias altas o críticas pendientes")


def create_export(book_id, params):
    core.book(book_id)
    output_format = params["format"]
    template = params.get("template") or DEFAULTS.get(output_format)
    if output_format in DEFAULTS and output_format not in TEMPLATES.get(template, {}).get("formats", []):
        raise core.InputError("La plantilla seleccionada no admite este formato")
    if params["format"] == "searchable" and params["final"]:
        raise core.InputError("El PDF buscable es una copia auxiliar del original")
    with core.db(write=True) as conn:
        current = core.get_revision(conn, book_id)
        revision = current["id"] if current else None
        if params["format"] != "searchable" and not revision:
            raise core.Conflict("Guarda una revisión del manuscrito antes de exportar")
        if params["final"]:
            assert_final(conn, book_id, revision)
        return jobs.enqueue_in(conn, book_id, "export", {**params, "template": template, "revision": revision}, 1)


def run(args, cwd, timeout=180):
    result = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace").strip()[-2000:] or
                           result.stdout.decode(errors="replace").strip()[-2000:] or
                           f"Error de {args[0]}")
    return result.stdout


def prepare_ast(ast, base, directory):
    identifiers, references = set(), set()

    def walk(value):
        if isinstance(value, list):
            for part in value:
                walk(part)
        elif isinstance(value, dict):
            kind, content = value.get("t"), value.get("c")
            if kind == "Image":
                target = unquote(content[2][0])
                if not re.fullmatch(r"assets/[\w./ -]+\.(png|jpe?g|gif|webp)", target, re.I):
                    raise core.InputError("Cada imagen debe referirse a un archivo dentro de assets/")
                source = (base / target).resolve()
                if not source.is_relative_to((base / "assets").resolve()) or not source.is_file():
                    raise core.InputError(f"Imagen no disponible: {target}")
                relative = source.relative_to(base.resolve())
                destination = directory / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, destination)
                content[2][0] = relative.as_posix()
            if kind == "Link":
                url = content[2][0]
                if url.startswith("#"):
                    references.add(unquote(url[1:]))
                elif not re.match(r"^(https?://|mailto:)", url):
                    raise core.InputError(f"Enlace externo o referencia inválida: {url[:100]}")
            if kind in {"Header", "Div", "Span", "Table", "CodeBlock", "Image"}:
                attr = content[1] if kind == "Header" else content[0]
                if attr[0]:
                    identifiers.add(attr[0])
            walk(content)

    walk(ast["blocks"])
    if unresolved := references - identifiers:
        raise core.InputError("Referencias internas sin destino: " + ", ".join(sorted(unresolved)))
    return ast


def export_path(job):
    return core.folder(job["book"]) / "build" / job["id"] / f"libro.{FORMAT_EXT[job['params']['format']]}"


def run_export(job, owner, ttl):
    book_id, params = job["book"], job["params"]
    record = core.book(book_id)
    output = export_path(job)
    with TemporaryDirectory() as name:
        directory = Path(name)
        temporary = directory / output.name
        if params["format"] == "searchable":
            source = core.original(book_id)
            if not core.verify_original(book_id)["valid"]:
                raise core.Conflict("El hash del PDF original cambió")
            run(["ocrmypdf", "--rotate-pages", "--deskew", "--skip-text", "-j", "2",
                 "-l", "spa", str(source), str(temporary)], directory, 720)
        else:
            revision = core.manuscript(book_id, params["revision"])
            markdown = directory / "manuscript.md"
            markdown.write_text(revision["markdown"], encoding="utf-8")
            raw_ast = run(["pandoc", "--sandbox", "-f",
                           "markdown-raw_html-raw_tex-raw_attribute-yaml_metadata_block",
                           "-t", "json", markdown.name], directory)
            ast = prepare_ast(json.loads(raw_ast), core.folder(book_id), directory)
            ast_path = directory / "manuscript.json"
            ast_path.write_text(json.dumps(ast, ensure_ascii=False), encoding="utf-8")
            metadata = ["--metadata", f"title={record['title']}", "--metadata", "lang=es"]
            if record["author"]:
                metadata += ["--metadata", f"author={record['author']}"]
            if params["format"] == "md":
                temporary = markdown
            elif params["format"] == "epub":
                css = TEMPLATE_DIR / "epub" / f"{params['template']}.css"
                run(["pandoc", "-f", "json", "-t", "epub3", "--toc", "-M", "toc-title=Índice", "--css", str(css),
                     *metadata, ast_path.name, "-o", temporary.name], directory)
                run(["java", "-jar", "/usr/share/java/epubcheck.jar", str(temporary)], directory)
            else:
                write_pdf(params["template"], metadata, ast_path, temporary,
                          author=record["author"], with_index=any(block["t"] == "Header" for block in ast["blocks"]))
        jobs.checkpoint(job["id"], owner, ttl)
        with core.db(write=True) as conn:
            if params["final"]:
                assert_final(conn, book_id, params["revision"])
            core.atomic(output, temporary.read_bytes())
            core.write_json(output.parent / "validation.json", {
                "format": params["format"], "template": params["template"],
                "revision": params["revision"], "final": params["final"],
                "checks": {"epubcheck": params["format"] == "epub",
                           "pandoc_ast": params["format"] != "searchable",
                           "typst": params["format"] == "pdf"},
            })


def write_pdf(template_id, metadata, ast_path, output, *, author, with_index):
    directory = ast_path.parent
    options = ["--toc"]
    inputs = []
    if template_id == "typst-a5":
        style = "libro-a5.typ"
        shutil.copyfile(TEMPLATE_DIR / "typst" / style, directory / style)
        options = ["-V", f"template={style}"]
        inputs = ["--input", f"author={author}", "--input", f"index={str(with_index).lower()}"]
    else:
        template = TEMPLATES[template_id]
        layout = directory / "layout.json"
        margins = {"x": template["margin"], "y": template["margin"]}
        layout.write_text(json.dumps({"margin": margins}), encoding="utf-8")
        options += ["-V", f"mainfont={template['font']}", "-V", f"fontsize={template['size']}",
                    "--metadata-file", layout.name]
    run(["pandoc", "-f", "json", "-t", "typst", "--standalone", *options, *metadata,
         ast_path.name, "-o", "book.typ"], directory)
    run(["typst", "compile", "--root", str(directory), *inputs, "book.typ", output.name], directory)


def export_job(book_id, job_id):
    job = jobs.get_job(job_id)
    if job["book"] != book_id or job["kind"] != "export" or job["state"] != "completed":
        raise core.Missing("Exportación no disponible")
    if job["params"]["final"]:
        with core.db() as conn:
            assert_final(conn, book_id, job["params"]["revision"])
    return job


def validate_export(book_id, job_id):
    path = export_path(export_job(book_id, job_id))
    return json.loads((path.parent / "validation.json").read_text(encoding="utf-8"))
