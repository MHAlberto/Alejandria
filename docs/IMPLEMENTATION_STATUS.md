# Estado de implementación

| Área | Entrega |
| --- | --- |
| Fundamentos | Compose, API FastAPI, Studio React, base SQLite, logs y volúmenes. |
| Digitalización | Importación, hash, escaneo por página, OCR por página, rango, región o capítulo, revisión y descarga. |
| Estructura | Rangos editables por incorporación de capítulo y detección heurística de encabezados. |
| Evidencia | Imagen original y procesada, TSV de Tesseract, confianza, historial de ejecuciones y procedencia por página. |
| Revisión | Incidencias con propuestas, historial de decisiones, control de concurrencia y aprobaciones por revisión. |
| Agentes | CLI Typer, MCP stdio y skills del proyecto. |
| Publicación | Publicador local con Pandoc, Typst, EPUBCheck y OCRmyPDF. |
| Modelos avanzados | Perfiles Docker separados. El registro y los informes de benchmark indican qué inferencias se ejecutaron. |

## Evidencia ejecutada

- Pytest en Docker: siete pruebas de importación, API, revisiones, recuperación de cola y MCP.
- Inferencia sintética Tesseract en español: CER 0, WER 0. [Medición](../benchmarks/reports/tesseract-synthetic.json)
- Inferencia sintética en CPU con PaddleOCR PP-OCRv5 Latin y Docling: CER 0, WER 0 en la salida de texto plano. [Medición PaddleOCR](../benchmarks/reports/paddle-synthetic.json) · [Medición Docling](../benchmarks/reports/docling-synthetic-cached.json)
- Los modelos descargados se reutilizan desde el volumen de Compose. El manifiesto registra hashes medidos para los pesos principales.
- La compilación TypeScript y Vite se ejecuta en el build del contenedor Studio.

[Limitaciones de alcance](KNOWN_ISSUES.md)
