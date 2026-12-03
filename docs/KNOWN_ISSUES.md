# Limitaciones

- Studio usa imágenes de página renderizadas por PDFium para la vista de escaneos. El PDF original se abre en el visor del navegador.
- La reconstrucción combina líneas de OCR en párrafos y registra procedencia por página. La identificación de notas al pie, pies de imagen, bibliografías, numeración impresa y continuidades entre páginas requiere comprobación editorial.
- Los capítulos se registran con rangos y aprobación individual. Las propuestas de estructura se apoyan en encabezados detectados en OCR y pueden omitir páginas.
- Los filtros iniciales de preprocesamiento son giro manual, contraste y reducción de ruido. El informe de preprocesamiento marca páginas posiblemente vacías o dobles. OCRmyPDF agrega inclinación y orientación en la copia buscable.
- Las decisiones sobre incidencias quedan en el historial. Las correcciones aceptadas se aplican mediante edición explícita de Markdown.
- El catálogo muestra disponibilidad de cada motor. Su infraestructura de modelos usa cachés persistentes y configuración mediante Compose. Las métricas iniciales incluyen CER, WER, cobertura y duración. La segmentación, orden de lectura y memoria máxima requieren un corpus anotado y un recolector de recursos.
- Los estilos iniciales definen fuente, márgenes y CSS. La interfaz muestra sus atributos y permite seleccionarlos al exportar.
- La API está restringida a loopback y usa un único espacio editorial local. Usuarios independientes y autenticación no están incluidos.
- La interfaz usa actualizaciones por sondeo para progreso y notificaciones. El perfil GPU requiere una comprobación con el controlador del anfitrión.
- El núcleo usa `sqlite3` y migración inicial por `PRAGMA user_version`. La configuración prevista con SQLAlchemy y Alembic queda pendiente.
