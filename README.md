# Alejandría Studio

[![CI](https://github.com/MHAlberto/Alejandria/actions/workflows/ci.yaml/badge.svg)](https://github.com/MHAlberto/Alejandria/actions/workflows/ci.yaml)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-17624f)](LICENSE)

Preservación digital de libros escaneados con OCR, revisión editorial y publicación local.

![Recreación artística de la Biblioteca de Alejandría con columnas de piedra, mesas de lectura y estanterías de papiros](docs/assets/biblioteca-alejandria.jpg)

*Recreación artística de la Biblioteca de Alejandría generada con IA.*

## Inicio rápido

Con Docker y Docker Compose disponibles, ejecuta estos comandos:

```sh
git clone https://github.com/MHAlberto/Alejandria.git
cd Alejandria
docker compose up -d --build --wait
```

1. Abre [Alejandría Studio](http://localhost:5173) e importa un PDF desde **Digitalizar libro**.
2. Selecciona una página o un capítulo en el editor y pulsa **Ejecutar OCR**. Puedes cotejar el texto reconocido con el escaneo.
3. Pulsa **Generar Markdown**, edita el manuscrito y guarda una revisión. Usa **Exportaciones** para generar un EPUB, un PDF editorial, una copia buscable o el archivo Markdown.

La [API interactiva](http://localhost:8000/docs) también queda disponible al levantar los servicios.

## Qué incluye

- Conservación del PDF original con SHA-256 y trazabilidad del texto reconocido por página.
- Tesseract en el perfil predeterminado y perfiles opcionales de PaddleOCR y Docling. [Registro de modelos](docs/MODEL_REGISTRY.md) · [Pruebas de OCR](benchmarks/README.md)
- Historial de revisiones Markdown, incidencias editoriales y aprobación de ediciones.
- Publicación en EPUB 3 con EPUBCheck, PDF mediante Typst y copia buscable mediante OCRmyPDF.
- CLI y servidor MCP para consultar la biblioteca, programar trabajos y registrar propuestas. [CLI y MCP](docs/MCP.md)

## Documentación

- [Primera prueba con un libro y otra IA](docs/WORKFLOW.md#primera-prueba-con-otra-ia)
- [Instalación](docs/INSTALLATION.md), [flujo editorial](docs/WORKFLOW.md) y [plantillas principales](docs/TEMPLATES.md)
- [Arquitectura](docs/ARCHITECTURE.md) y [API](docs/API.md)
- [Estado y pruebas verificadas](docs/IMPLEMENTATION_STATUS.md) y [limitaciones](docs/KNOWN_ISSUES.md)

## Reportar un problema

Usa [Issues en GitHub](https://github.com/MHAlberto/Alejandria/issues/new/choose) para reportar un fallo o documentar un caso de OCR. Para que otra persona pueda reproducirlo, incluye la versión, los pasos y, si procede, una muestra sintética o autorizada.
