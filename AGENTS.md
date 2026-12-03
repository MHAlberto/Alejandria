# Alejandría

El PDF original es la evidencia y la revisión Markdown activa es la fuente editorial. Usa Docker Compose para ejecutar y probar el proyecto. Consulta `docs/WORKFLOW.md` para digitalizar libros y `docs/MCP.md` para operar desde un agente.

Conserva resultados OCR y revisiones. Comprueba el historial antes de reconstruir páginas ya editadas. Registra como incidencia cualquier discrepancia que requiera consultar el original. La transcripción debe reproducir el texto documentado. Las aprobaciones corresponden a la persona que revisa la edición.

Mantén la lógica de negocio en el paquete Python compartido. Añade pruebas de regresión para cambios en persistencia, revisiones o recuperación de trabajos. Mantén documentos, modelos, credenciales y productos editoriales locales fuera de Git.
