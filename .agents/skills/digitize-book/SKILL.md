---
name: digitize-book
description: "Coordina la digitalización reanudable de un libro o capítulo de Alejandría."
---

# digitize-book

1. Identifica el libro con `list_books` y consulta `get_book_status`. Reutiliza ejecuciones completas con parámetros adecuados y evidencia vigente.
2. Consulta `list_chapters`. Si hay OCR exploratorio, examina `detect_structure` y registra candidatos con `propose_book_structure`. Si falta aprobar límites, presenta los rangos y la evidencia al editor.
3. Previsualiza filtros con `preprocess_pages` y ejecuta `run_ocr` con el rango o capítulo acordado. Sigue el ID mediante `get_job_status`; consulta registros si el trabajo falla.
4. Compara con `compare_ocr_results` cuando exista una segunda ejecución. Consulta `get_ocr_result` y `get_page_image` para localizar incertidumbres.
5. Para un capítulo nuevo, genera Markdown desde Studio o la CLI con su revisión esperada. Si ya tiene procedencia o edición, usa propuestas. Respeta las palabras del original y registra ilegibles como incidencias.
6. Usa `audit_page`, registra incidencias priorizadas y presenta la evidencia a la persona revisora. Conserva el ID de la revisión.
7. Solicita borradores con `create_export`, comprueba `validate_export` y deja en el informe los IDs de trabajos, revisión e incidencias abiertas.
