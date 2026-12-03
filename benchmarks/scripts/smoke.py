"""Verifica inferencia real con un escaneo sintético en el perfil activo."""

import argparse
import io
import json
import os
import platform
import time

import httpx
from jiwer import cer, wer
from PIL import Image, ImageDraw, ImageFont

REFERENCE = "Archivo de prueba\nLa memoria de una ciudad.\nUna página para verificar la transcripción."


def sample():
    image = Image.new("RGB", (1000, 850), "white")
    font = ImageFont.truetype("DejaVuSans.ttf", 40)
    ImageDraw.Draw(image).multiline_text((80, 130), REFERENCE, font=font,
                                       fill="black", spacing=26)
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["tesseract", "paddle", "docling"])
    args = parser.parse_args()
    engine = args.engine
    service = {"tesseract": "ocr-tesseract", "paddle": "ocr-paddle", "docling": "ocr-docling"}[engine]
    endpoint = f"http://{service}:8010/recognize"
    image = sample()
    params = {"lang": "spa", "dpi": 180, "psm": 6}
    with httpx.Client(timeout=360, trust_env=False) as client:
        start = time.perf_counter()
        response = client.post(endpoint, params=params, content=image)
        if response.is_error:
            raise SystemExit(f"{response.status_code}: {response.text}")
        duration = time.perf_counter() - start
    result = response.json()
    reference = " ".join(REFERENCE.split())
    detected = " ".join(result["text"].split())
    report = {
        "engine": engine, "version": result["version"], "model": result["model"], "params": params,
        "device": result.get("device", "cpu"), "platform": platform.platform(), "cpus": os.cpu_count(),
        "cer": cer(reference, detected), "wer": wer(reference, detected), "seconds": round(duration, 3),
        "text": result["text"],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not detected or report["cer"] > 0.3:
        raise SystemExit("El OCR no reprodujo la transcripción de referencia")


if __name__ == "__main__":
    main()
