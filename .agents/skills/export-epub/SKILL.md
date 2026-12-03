---
name: export-epub
description: "Genera un EPUB 3 local y comprueba el trabajo EPUBCheck."
---

# export-epub

Llama a `create_export` con `format: epub`. Consulta `get_job_status`; al completar llama `validate_export` y comprueba `checks.epubcheck`. La publicación aprobada se genera desde Studio.
