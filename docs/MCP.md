# MCP y CLI

El servidor MCP usa el SDK oficial de Python con FastMCP y transporte stdio. Para Codex, la configuración de proyecto incluye el servidor. Si lo añades desde la CLI de Codex, ejecuta este comando desde la raíz:

```sh
codex mcp add alejandria -- docker compose exec -T api python -m alejandria.mcp
```

Otros clientes compatibles con MCP stdio admiten el ejecutable `docker` con los argumentos `["compose","exec","-T","api","python","-m","alejandria.mcp"]`. El cliente debe iniciarlo con la raíz del proyecto como directorio de trabajo.

Para importar mediante MCP, primero coloca localmente el archivo en `/data/inbox` dentro del volumen. Por ejemplo:

```sh
docker compose cp mi-escaneo.pdf api:/data/inbox/mi-escaneo.pdf
```

Luego llama a `ingest_book(filename="mi-escaneo.pdf")`. `list_books`, `get_book_status`, `get_page_image` y `get_ocr_result` permiten localizar evidencia. `run_ocr` devuelve un ID que se consulta con `get_job_status`. Las propuestas se registran con `propose_manuscript_patch` y las aprobaciones se realizan en Studio.

## CLI

```sh
docker compose exec -T api alejandria --help
docker compose exec -T api alejandria books list
docker compose exec -T api alejandria books ingest /data/inbox/mi-escaneo.pdf
docker compose exec -T api alejandria ocr ID_DEL_LIBRO --first 3 --last 7 --lang spa
docker compose exec -T api alejandria jobs status ID_DEL_TRABAJO
docker compose exec -T api alejandria reconstruct ID_DEL_LIBRO ID_DEL_TRABAJO
```

Si ya existe una revisión de Markdown, indica `--expected ID_DE_REVISION` al reconstruir. La documentación oficial de cada cliente describe el formato compatible de configuración. [SDK oficial MCP](https://github.com/modelcontextprotocol/python-sdk) · [MCP en Codex](https://developers.openai.com/codex/mcp)
