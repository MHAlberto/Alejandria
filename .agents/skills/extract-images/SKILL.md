---
name: extract-images
description: "Localiza material gráfico y registra evidencia para preparar recursos locales."
---

# extract-images

Usa `get_page_image` y, si hay análisis Docling, sus regiones y JSON de página. Crea una incidencia de tipo `figure` con página, región y pie visible mediante `create_review_issue`. La incorporación de una imagen a `assets/` se hace localmente y se valida en la exportación.
