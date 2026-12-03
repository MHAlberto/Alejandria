import json
import os
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

LANGS = {"spa": "es", "eng": "en", "fra": "fr", "deu": "de", "ita": "it", "por": "pt"}
DEVICE = os.getenv("ALEJANDRIA_DEVICE", "cpu")


def describe(engine):
    languages = list(LANGS)
    if engine == "paddle":
        package = "paddlepaddle-gpu" if DEVICE.startswith("gpu") else "paddlepaddle"
        return {"engine": engine, "version": version("paddleocr"), "backend": version(package),
                "languages": languages, "model": "PP-OCRv5 mobile Latin", "device": DEVICE}
    return {"engine": engine, "version": version("docling"), "languages": languages,
            "model": "Docling layout + TableFormer + Tesseract", "device": "cpu"}


@lru_cache(maxsize=1)
def paddle():
    from paddleocr import PaddleOCR
    return PaddleOCR(
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="latin_PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=False, use_doc_unwarping=False,
        use_textline_orientation=False, device=DEVICE, enable_mkldnn=False, cpu_threads=2,
    )


def paddle_result(path):
    result = next(iter(paddle().predict(str(path))))
    raw = result.json["res"]
    lines = raw["rec_texts"]
    boxes = []
    for text, score, box in zip(lines, raw["rec_scores"], raw["rec_boxes"], strict=True):
        left, top, right, bottom = [int(point) for point in box]
        boxes.append({"text": text, "confidence": 100 * float(score),
                      "bbox": [left, top, right - left, bottom - top]})
    return {"text": "\n".join(lines), "words": boxes, "raw": json.dumps(raw, ensure_ascii=False),
            "raw_format": "json"}


@lru_cache(maxsize=3)
def docling(lang):
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    options = PdfPipelineOptions(
        accelerator_options=AcceleratorOptions(num_threads=2, device=AcceleratorDevice.CPU),
        ocr_options=TesseractCliOcrOptions(lang=lang.split("+"), force_full_page_ocr=True),
        do_ocr=True, do_table_structure=True, enable_remote_services=False,
    )
    return DocumentConverter(allowed_formats=[InputFormat.PDF],
                             format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})


def docling_result(path, lang):
    with TemporaryDirectory() as directory:
        pdf = Path(directory) / "document.pdf"
        with Image.open(path) as image:
            width, height = image.size
            image.convert("RGB").save(pdf, "PDF", resolution=150)
        document = docling(lang).convert(pdf).document
    regions = []
    page = document.pages[1]
    for item, _ in document.iterate_items():
        for provenance in item.prov:
            coords = provenance.bbox.to_top_left_origin(page.size.height)
            scale_x, scale_y = width / page.size.width, height / page.size.height
            regions.append({
                "label": str(item.label), "text": getattr(item, "text", ""),
                "bbox": [round(coords.l * scale_x), round(coords.t * scale_y),
                         round((coords.r - coords.l) * scale_x), round((coords.b - coords.t) * scale_y)],
            })
    return {"text": document.export_to_text(), "markdown": document.export_to_markdown(),
            "words": [], "regions": regions,
            "raw": json.dumps(document.export_to_dict(), ensure_ascii=False), "raw_format": "json"}


def recognize(engine, path, lang):
    if engine == "paddle":
        return paddle_result(path)
    return docling_result(path, lang)
