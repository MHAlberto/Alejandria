# Plantillas principales

| Formato | Plantilla | Características |
| --- | --- | --- |
| PDF editorial | **Libro A5 · Typst** (`typst-a5`) | Portada tipográfica, márgenes de encuadernación, índice con enlaces, capítulos en página recta y notas al pie. |
| EPUB 3 | **Libro adaptable · Sigil** (`epub-sigil`) | Portadilla, índice de navegación, texto adaptable y estilos para citas, notas, figuras y tablas. El EPUB exportado se puede abrir en Sigil. |

Studio ofrece primero la plantilla principal del formato elegido. En API, CLI y MCP se selecciona automáticamente al omitir el parámetro de plantilla. También puedes elegir Clásica, Historia, Ensayo académico o Literatura.

## Preparar el manuscrito

El título y el autor se toman de la ficha registrada en Alejandría. Cada encabezado Markdown de nivel 1 da comienzo a un capítulo o sección principal, y los de nivel 2 son sus secciones. Usa encabezados para incluir, cuando proceda, dedicatoria, introducción, apéndices o créditos. Las notas al pie usan la sintaxis `[^nota]` y sus definiciones. Las imágenes provienen de `assets/` del libro.

La portada y el índice los genera el exportador. Las secciones editoriales y sus contenidos proceden de la revisión Markdown. En el EPUB, Pandoc genera el paquete y su navegación, y EPUBCheck valida el resultado.

## Archivos de estilo

- [Configuración Typst](../backend/templates/typst/libro-a5.typ)
- [CSS para EPUB](../backend/templates/epub/epub-sigil.css)
