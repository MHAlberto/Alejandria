---
name: reconstruct-chapter
description: "Prepara Markdown con procedencia de un capítulo reconocido."
---

# reconstruct-chapter

Confirma el intervalo con `list_chapters` y que existe un trabajo completo en `get_book_status`. Desde Studio usa Generar Markdown tras seleccionar el capítulo. Por CLI, `alejandria reconstruct LIBRO EJECUCIÓN --chapter CAPÍTULO --expected REVISIÓN`. Omite `--expected` si aún no existe una revisión. Para páginas ya editadas usa propuestas.
