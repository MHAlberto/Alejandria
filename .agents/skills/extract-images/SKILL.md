---
name: extract-images
description: "Localiza material gráfico y registra evidencia para preparar recursos locales."
---

# extract-images

Usa `get_page_image` y, si hay análisis Docling, sus regiones y JSON de página. Llama `extract_figure` con `figure.page`, `figure.region` como izquierda, arriba, ancho y alto normalizados entre 0 y 1, y el pie visible. Usa la ruta devuelta al proponer la imagen Markdown. Registra dudas sobre el pie mediante `create_review_issue`.
