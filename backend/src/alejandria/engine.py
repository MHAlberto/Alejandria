import csv
import io
import os
import re
import subprocess
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from .core import LANGUAGES

app = FastAPI(title="Motor OCR interno")
ENGINE = os.getenv("ALEJANDRIA_ENGINE", "tesseract")


def command(args, timeout=90):
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-2000:] or "Falló Tesseract")
    return result.stdout


def parse_tsv(tsv):
    groups = {}
    words = []
    for row in csv.DictReader(io.StringIO(tsv), delimiter=chr(9), quoting=csv.QUOTE_NONE):
        if row["level"] != "5" or not row["text"].strip():
            continue
        word = {
            "text": row["text"],
            "bbox": [int(row[key]) for key in ("left", "top", "width", "height")],
            "confidence": float(row["conf"]),
        }
        words.append(word)
        paragraph = groups.setdefault((row["block_num"], row["par_num"]), {})
        paragraph.setdefault(row["line_num"], []).append(word)
    paragraphs = [[line for line in paragraph.values()] for paragraph in groups.values()]
    text = "\n\n".join("\n".join(" ".join(word["text"] for word in line) for line in paragraph)
                       for paragraph in paragraphs)
    return {"text": text, "words": words, "paragraphs": paragraphs, "raw": tsv, "raw_format": "tsv"}


@lru_cache
def description():
    if ENGINE == "tesseract":
        version = command(["tesseract", "--version"], 10).splitlines()[0]
        languages = command(["tesseract", "--list-langs"], 10).splitlines()[1:]
        return {"engine": ENGINE, "version": version, "languages": languages,
                "model": "Debian tessdata_fast"}
    from .optional_engines import describe
    return describe(ENGINE)


@app.get("/health")
def health():
    return description()


def infer(data, lang, psm, dpi):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "page.png"
        path.write_bytes(data)
        if ENGINE != "tesseract":
            from .optional_engines import recognize
            return {**description(), **recognize(ENGINE, path, lang)}
        tsv = command(["tesseract", str(path), "stdout", "-l", lang,
                       "--dpi", str(dpi), "--psm", str(psm), "tsv"])
        return {**description(), **parse_tsv(tsv)}


@app.post("/recognize")
async def recognize_page(request: Request, lang: str = Query(max_length=31),
                         psm: int = Query(ge=3, le=13), dpi: int = Query(ge=72, le=400)):
    if not re.fullmatch(r"[a-z]{3}(\+[a-z]{3})*", lang) or not set(lang.split("+")) <= LANGUAGES:
        raise HTTPException(422, "Idiomas OCR no admitidos")
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 24 * 1024 * 1024:
            raise HTTPException(413, "Imagen demasiado grande")
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(422, "Se requiere una imagen PNG")
    try:
        return await run_in_threadpool(infer, bytes(data), lang, psm, dpi)
    except (RuntimeError, subprocess.TimeoutExpired) as exc:
        raise HTTPException(503, str(exc)) from exc
