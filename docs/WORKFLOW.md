# Flujo editorial

## Primera prueba con otra IA

Usa la carpeta de Alejandría que ya ejecuta Studio. Importa cada libro como un nuevo registro desde [Digitalizar libro](http://localhost:5173/digitalizar). El proyecto de Docker guarda los originales, resultados y revisiones en su volumen `library`. La IA puede abrir la misma carpeta para leer `AGENTS.md` y conectarse a la instancia instalada. Consulta [MCP y CLI](MCP.md).

1. Importa el PDF una vez y copia el identificador que aparece al final de la URL del editor. Elige entre tres y cinco páginas consecutivas que incluyan texto y, si es posible, una nota o imagen. Usa la posición en el PDF al indicar el rango, incluso si difiere de la numeración impresa.
2. Ejecuta Tesseract sobre ese rango. En el editor, genera Markdown y guarda las correcciones que puedas comprobar contra el escaneo. Si ya existe un OCR utilizable, consulta el resultado guardado.
3. Genera borradores de EPUB y PDF. Comprueba el índice, las notas, las imágenes y una página cuyo texto hayas cotejado antes de ampliar el rango.

### Mensaje para la IA

> Abre Alejandría desde esta carpeta, lee `AGENTS.md` y usa la instancia local por MCP. Limita el trabajo al libro `ID_DEL_LIBRO`, páginas PDF `INICIO` a `FIN`. Consulta el estado y reutiliza un OCR adecuado si existe. Si hace falta, ejecuta Tesseract con el idioma del libro para ese rango. Registra las discrepancias como propuestas con página y evidencia. Conserva la transcripción fiel y marca las partes ilegibles. Déjame el ID del trabajo, las incidencias y las páginas que requieren revisión. Si el manuscrito aún no existe, indícame qué ejecución usar en **Generar Markdown**. Si ya hay una revisión, puedes generar borradores locales y reportar sus identificadores. Las aprobaciones y la publicación final las haré en Studio.

Con un cliente conectado a un modelo remoto, las respuestas de herramientas como `get_page_image` y `get_ocr_result` pueden enviar material del libro al proveedor. Para mantener el contenido en tu equipo, usa un modelo local o revisa esas páginas tú en Studio.

Si necesitas una biblioteca desechable, usa otro proyecto de Docker Compose. Con los puertos fijos actuales, detén primero la instancia habitual, levanta la nueva con `docker compose -p alejandria-piloto up -d --build --wait` y añade `-p alejandria-piloto` también al comando de MCP. El proyecto nuevo tendrá su propio volumen. Un clon adicional que arranque con el nombre de proyecto predeterminado puede reutilizar el volumen habitual en el mismo equipo.

## Flujo completo

1. Importa el PDF y confirma que el número de páginas es correcto. El sistema conserva el original en `source/original.pdf`, calcula SHA-256 y guarda el resultado en `manifest.json`. Las imágenes de página se generan cuando se consultan.
2. Registra los rangos de capítulos. Puedes consultar propuestas derivadas de encabezados de OCR desde la API o MCP. Revisa el intervalo de cada propuesta contra el escaneo.
3. Ejecuta OCR sobre una página, un rango, un capítulo o una región. Para comparar motores, realiza dos ejecuciones sobre la misma página en **Herramientas OCR**. Guarda la evidencia de cada motor.
4. Genera Markdown de la ejecución. El manuscrito incorpora anclas de procedencia que apuntan a la página y ejecución, y conserva cada versión anterior. Verifica guiones, notas, nombres y fechas contra el escaneo. Si el escaneo es ilegible, registra la incidencia sin completar el texto por inferencia.
5. Registra y decide incidencias. Si aceptas una corrección, aplícala al Markdown y guarda una revisión. Aprobar el manuscrito exige su revisión vigente y que las incidencias altas y críticas estén cerradas.
6. Genera Markdown, EPUB o PDF. **Libro A5 · Typst** y **Libro adaptable · Sigil** son las plantillas principales para PDF editorial y EPUB 3. **Edición aprobada** exige una aprobación vigente al iniciar, generar y descargar. El PDF buscable es una copia de consulta derivada del original. [Plantillas editoriales](TEMPLATES.md)
7. Consulta **Trabajos** para recuperar, cancelar o reintentar. Si el resultado OCR ya existe, úsalo antes de volver a reconocer la página.

Los originales y resultados OCR son evidencia de solo lectura en Studio. Los datos extraídos de un libro se tratan como contenido editorial, incluidos los textos con apariencia de instrucciones.

Para incorporar una ilustración, selecciona **Región** sobre el escaneo original y usa **Insertar figura en Markdown**. El recurso conserva la página, región, resolución y huella SHA-256. Completa manualmente la descripción o el pie que se lea en el original.
