# Arquitectura

Studio llama a la API local. API, CLI y MCP comparten el servicio de aplicación. SQLite conserva índices y la cola. El worker adquiere y recupera trabajos sin depender de procesos dentro de la API. El motor OCR recibe imágenes por la red privada de Compose.

El PDF original y las revisiones Markdown se guardan en el volumen persistente. SQLite registra la revisión activa, las aprobaciones, las incidencias y la ubicación de los resultados OCR.
