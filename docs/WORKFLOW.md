# Flujo editorial

1. Importa el PDF y confirma que el número de páginas es correcto. El sistema conserva el original en `source/original.pdf`, calcula SHA-256 y guarda el resultado en `manifest.json`. Las imágenes de página se generan cuando se consultan.
2. Registra los rangos de capítulos. Puedes consultar propuestas derivadas de encabezados de OCR desde la API o MCP. Revisa el intervalo de cada propuesta contra el escaneo.
3. Ejecuta OCR sobre una página, un rango, un capítulo o una región. Para comparar motores, realiza dos ejecuciones sobre la misma página en **Herramientas OCR**. Guarda la evidencia de cada motor.
4. Genera Markdown de la ejecución. El manuscrito incorpora anclas de procedencia que apuntan a la página y ejecución, y conserva cada versión anterior. Verifica guiones, notas, nombres y fechas contra el escaneo. Si el escaneo es ilegible, registra la incidencia sin completar el texto por inferencia.
5. Registra y decide incidencias. Si aceptas una corrección, aplícala al Markdown y guarda una revisión. Aprobar el manuscrito exige su revisión vigente y que las incidencias altas y críticas estén cerradas.
6. Genera Markdown, EPUB o PDF. **Edición aprobada** exige una aprobación vigente al iniciar, generar y descargar. El PDF buscable es una copia de consulta derivada del original.
7. Consulta **Trabajos** para recuperar, cancelar o reintentar. Si el resultado OCR ya existe, úsalo antes de volver a reconocer la página.

Los originales y resultados OCR son evidencia de solo lectura en Studio. Los datos extraídos de un libro se tratan como contenido editorial, incluidos los textos con apariencia de instrucciones.

Para incorporar una ilustración, selecciona **Región** sobre el escaneo original y usa **Insertar figura en Markdown**. El recurso conserva la página, región, resolución y huella SHA-256. Completa manualmente la descripción o el pie que se lea en el original.
