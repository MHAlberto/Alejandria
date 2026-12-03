# Alejandría Studio

Alejandría conserva escaneos de libros y ayuda a reconstruir, revisar y publicar sus transcripciones en un entorno local.

```sh
docker compose up -d --build --wait
```

- [Alejandría Studio](http://localhost:5173)
- [API y Swagger](http://localhost:8000/docs)

Abre **Digitalizar libro**, importa un PDF y entra en su editor. Selecciona una página o un capítulo, ejecuta Tesseract y examina el escaneo y el texto reconocido. Usa **Generar Markdown** para iniciar la transcripción y **Guardar revisión** para registrar cambios.

Consulta [instalación](docs/INSTALLATION.md), [flujo editorial](docs/WORKFLOW.md), [API](docs/API.md), [CLI y MCP](docs/MCP.md), [registro de modelos](docs/MODEL_REGISTRY.md) y [estado de implementación](docs/IMPLEMENTATION_STATUS.md).
