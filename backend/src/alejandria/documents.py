import hashlib
import io
import json
import os
import re
import threading
import time
from contextlib import closing
from difflib import SequenceMatcher

import httpx
import pypdfium2 as pdfium
from jiwer import cer, wer
from PIL import Image, ImageFilter, ImageOps, ImageStat

from . import core, jobs

PDF_LOCK = threading.RLock()
ENGINE_TIMEOUT = int(os.getenv("ALEJANDRIA_ENGINE_TIMEOUT", "180"))


def ingest(stream, title="", author=""):
    with PDF_LOCK:
        return core.ingest(stream, title, author)


def ingest_inbox(name, title="", author=""):
    with PDF_LOCK:
        return core.ingest_inbox(name, title, author)


def engine_url(engine):
    if engine not in core.ENGINES:
        raise core.InputError("Motor OCR desconocido")
    defaults = {"tesseract": "http://ocr-tesseract:8010", "paddle": "http://ocr-paddle:8010",
                "docling": "http://ocr-docling:8010"}
    return os.getenv(f"ALEJANDRIA_{engine.upper()}_URL", defaults[engine])


def engine_status():
    result = []
    with httpx.Client(timeout=2, trust_env=False) as client:
        for engine in sorted(core.ENGINES):
            try:
                response = client.get(f"{engine_url(engine)}/health")
                response.raise_for_status()
                result.append({**response.json(), "state": "ready"})
            except httpx.HTTPError:
                result.append({"engine": engine, "state": "unavailable"})
    return result


def encode_image(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def view_page(book_id, page, dpi=110):
    core.page_range(book_id, page, page)
    cache = core.folder(book_id) / "pages" / "original" / f"{page:05}-{dpi}.png"
    if cache.exists():
        return cache
    with PDF_LOCK, closing(pdfium.PdfDocument(core.original(book_id))) as pdf, closing(pdf[page - 1]) as sheet:
        width, height = sheet.get_size()
        if min(width, height) <= 0 or width * height * (dpi / 72) ** 2 > 36_000_000:
            raise core.InputError("La resolución supera el límite de píxeles")
        with closing(sheet.render(scale=dpi / 72)) as bitmap:
            core.atomic(cache, encode_image(bitmap.to_pil()))
    return cache


def process_image(source, params):
    with Image.open(source) as opened:
        image = ImageOps.grayscale(opened)
    if params["contrast"]:
        image = ImageOps.autocontrast(image, cutoff=1)
    if params["denoise"]:
        image = image.filter(ImageFilter.MedianFilter(3))
    if params["rotation"]:
        image = image.rotate(params["rotation"], expand=True, fillcolor=255)
    if params.get("region"):
        left, top, width, height = params["region"]
        bounds = (int(left * image.width), int(top * image.height),
                  min(image.width, max(int((left + width) * image.width), int(left * image.width) + 1)),
                  min(image.height, max(int((top + height) * image.height), int(top * image.height) + 1)))
        image = image.crop(bounds)
    return image


def extract_figure(book_id, page, region, caption=""):
    dpi = 250
    source = view_page(book_id, page, dpi)
    left, top, width, height = region
    with Image.open(source) as image:
        x = int(left * image.width)
        y = int(top * image.height)
        right = max(x + 1, round((left + width) * image.width))
        bottom = max(y + 1, round((top + height) * image.height))
        data = encode_image(image.crop((x, y, right, bottom)))
    figure = core.identifier()
    relative = f"assets/figures/{figure}.png"
    record = {"id": figure, "path": relative, "page": page, "region": region, "dpi": dpi,
              "caption": caption, "sha256": hashlib.sha256(data).hexdigest()}
    core.atomic(core.folder(book_id) / relative, data)
    core.write_json(core.folder(book_id) / "provenance" / f"{figure}.json", record)
    return record


def start_processing(book_id, params, kind="ocr"):
    if params.get("chapter"):
        chapter = next((row for row in core.chapters(book_id) if row["id"] == params["chapter"]), None)
        if not chapter:
            raise core.Missing("Capítulo no encontrado")
        params = {**params, "first": chapter["first"], "last": chapter["last"]}
    pages = core.page_range(book_id, params["first"], params["last"])
    if params.get("region") and len(pages) != 1:
        raise core.InputError("Selecciona una sola página para reconocer una región")
    return jobs.enqueue(book_id, kind, params, len(pages))


def run_processing(job, owner, ttl):
    book_id, params = job["book"], job["params"]
    run_path = core.folder(book_id) / "ocr" / job["id"]
    for page in range(params["first"] + job["progress"], params["last"] + 1):
        jobs.checkpoint(job["id"], owner, ttl)
        source = view_page(book_id, page, params["dpi"])
        image = process_image(source, params)
        data = encode_image(image)
        image_path = run_path / f"{page:05}.png"
        if job["kind"] == "preprocess":
            core.atomic(image_path, data)
            core.write_json(run_path / f"{page:05}.json", {
                "page": page, "run": job["id"], "params": params, "width": image.width,
                "height": image.height, "possibly_blank": ImageStat.Stat(image).stddev[0] < 3,
                "possibly_spread": image.width > 1.2 * image.height,
            })
        else:
            started = time.monotonic()
            with httpx.Client(timeout=ENGINE_TIMEOUT, trust_env=False) as client:
                response = client.post(f"{engine_url(params['engine'])}/recognize",
                                       params={key: params[key] for key in ("lang", "psm", "dpi")},
                                       content=data, headers={"Content-Type": "image/png"})
                response.raise_for_status()
            jobs.checkpoint(job["id"], owner, ttl)
            core.atomic(image_path, data)
            core.write_json(run_path / f"{page:05}.json", {
                **response.json(), "page": page, "run": job["id"], "params": params,
                "duration": time.monotonic() - started, "input_sha256": hashlib.sha256(data).hexdigest(),
                "width": image.width, "height": image.height,
            })
        jobs.checkpoint(job["id"], owner, ttl, page - params["first"] + 1, f"Página {page} procesada")


def result_path(book_id, run, page, suffix="json"):
    core.page_range(book_id, page, page)
    job = jobs.get_job(run)
    if job["book"] != book_id or job["kind"] not in {"ocr", "preprocess"}:
        raise core.Missing("Ejecución no disponible para el libro")
    path = core.folder(book_id) / "ocr" / run / f"{page:05}.{suffix}"
    if not path.is_file():
        raise core.Missing("La página aún no tiene resultado")
    return path


def result(book_id, run, page):
    return json.loads(result_path(book_id, run, page).read_text(encoding="utf-8"))


def observation(book_id, run, page):
    record = result(book_id, run, page)
    if "text" not in record:
        raise core.InputError("Se requiere un resultado de reconocimiento de texto")
    return record


def reconstruct(book_id, run, expected, chapter=None):
    job = jobs.get_job(run)
    if job["book"] != book_id or job["kind"] != "ocr" or job["state"] != "completed":
        raise core.Conflict("Se requiere una ejecución OCR completada para este libro")
    if job["params"].get("region"):
        raise core.Conflict("Usa el resultado regional en el editor mediante revisión manual")
    current = core.manuscript(book_id)
    if current["id"] != expected:
        raise core.Conflict("La revisión actual cambió")
    if any(item["run"] == run and item.get("chapter") == chapter for item in current["origin"]):
        return current
    first, last = job["params"]["first"], job["params"]["last"]
    chapter_title = None
    if chapter:
        match = next((item for item in core.chapters(book_id) if item["id"] == chapter), None)
        if not match or not first <= match["first"] <= match["last"] <= last:
            raise core.InputError("El resultado OCR no cubre el capítulo")
        first, last = match["first"], match["last"]
        chapter_title = match["title"]
    if any(first <= item["page"] <= last for item in current["origin"]):
        raise core.Conflict("Estas páginas ya tienen transcripción. Compara el OCR y aplica cambios en el editor")
    pieces = [current["markdown"].rstrip()] if current["markdown"].strip() else []
    origin = list(current["origin"])
    if chapter_title:
        pieces.append("# " + chapter_title.replace("\n", " "))
    for page in range(first, last + 1):
        record = observation(book_id, run, page)
        # Preserve all tokens and hyphens. Only flatten OCR line breaks within paragraphs.
        paragraphs = [" ".join(block.splitlines()) for block in record["text"].strip().split("\n\n")]
        anchor = f"p-{page}-ocr-{run[:8]}"
        pieces.append(f"<!-- {anchor} -->\n\n" + (record.get("markdown") or "\n\n".join(paragraphs)))
        origin.append({"anchor": anchor, "page": page, "run": run, "chapter": chapter})
    return core.save_manuscript(book_id, "\n\n".join(pieces) + "\n", expected, origin)


def compare(book_id, first, second, page):
    a, b = observation(book_id, first, page), observation(book_id, second, page)
    if any(a["params"][key] != b["params"][key] for key in ("region", "rotation")):
        raise core.InputError("Compara resultados de la misma región y orientación")
    left, right = a["text"], b["text"]
    matcher = SequenceMatcher(None, left, right)
    return {
        "page": page, "runs": [first, second], "similarity": matcher.ratio(),
        "disagreements": [{"operation": op, "left": left[i:j], "right": right[k:m]}
                          for op, i, j, k, m in matcher.get_opcodes()
                          if op != "equal"],
        "seconds": [a["duration"], b["duration"]],
    }


def benchmark(book_id, run, page, reference):
    observed = observation(book_id, run, page)
    reference = re.sub(r"\s+", " ", reference).strip()
    text = re.sub(r"\s+", " ", observed["text"]).strip()
    if not reference:
        raise core.InputError("La referencia debe contener una transcripción")
    matcher = SequenceMatcher(None, reference, text, autojunk=False)
    report = {"engine": observed["engine"], "version": observed["version"],
              "params": observed["params"], "run": run, "page": page,
              "cer": cer(reference, text), "wer": wer(reference, text),
              "character_coverage": sum(block.size for block in matcher.get_matching_blocks()) / len(reference),
              "seconds": observed["duration"]}
    core.write_json(core.folder(book_id) / "reports" / f"{run}-{page:05}.json", report)
    return report


def analyze(book_id, run):
    job = jobs.get_job(run)
    if job["book"] != book_id or job["kind"] != "ocr" or job["state"] != "completed":
        raise core.Conflict("Se requiere OCR completado")
    candidates = []
    for page in core.page_range(book_id, job["params"]["first"], job["params"]["last"]):
        record = observation(book_id, run, page)
        lines = [line.strip() for line in record["text"].splitlines() if line.strip()]
        for line in lines[:6]:
            if re.match(r"^(cap[ií]tulo|prefacio|introducci[oó]n|[ií]ndice|bibliograf[ií]a|ep[ií]logo)\b",
                        line, re.IGNORECASE):
                candidates.append({"page": page, "title": line[:200]})
    return candidates


def audit(book_id, run, page):
    record = observation(book_id, run, page)
    if not record["text"].strip():
        return [{"kind": "empty_transcription", "recognized": "", "reason": "OCR sin texto en la página"}]
    return [{"kind": "low_confidence", "recognized": word["text"], "bbox": word["bbox"],
             "reason": f"Confianza OCR {word['confidence']:.0f}%"}
            for word in record.get("words", []) if word["confidence"] < 55]
