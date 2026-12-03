# API

[Swagger local](http://localhost:8000/docs) expone los parámetros y tipos. Las rutas están bajo `/api/v1`.

| Grupo | Operaciones |
| --- | --- |
| `books` | Importación multipart, metadatos, PDF fuente, páginas, capítulos y candidatos de estructura. |
| `books/{id}/ocr` | Encolar OCR. Cada ejecución guarda imagen de entrada, resultados por página, duración, parámetros, versión y coordenadas si las ofrece el motor. |
| `books/{id}/manuscript` | Leer, reconstruir y guardar por revisión esperada. |
| `books/{id}/reviews` | Crear incidencias, registrar decisiones y consultar historial. |
| `books/{id}/exports` | Encolar publicación, consultar validaciones y descargar. |
| `jobs` | Consultar progreso y registros, cancelar y reintentar. |
| `engines`, `models`, `templates`, `notifications` | Inventario y actividad de Studio. |

Los trabajos devuelven HTTP 202 y un ID consultable. Las ediciones concurrentes devuelven HTTP 409. La API y Studio se instalan para acceso local individual. El control entre agente y editor se aplica a la superficie de herramientas MCP.
