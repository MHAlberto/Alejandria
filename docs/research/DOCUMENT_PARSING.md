# Procesamiento documental

pypdfium2 4.30.1 proporciona renderizado y extracción de metadatos y texto. PDFium tiene una dependencia nativa empaquetada para Linux. El backend usa Python 3.12 y serializa las llamadas concurrentes al motor en cada proceso. pypdfium2 se distribuye bajo Apache-2.0 o BSD-3-Clause y PDFium bajo licencia estilo BSD.

Pillow 11.2.1 usa HPND. Implementa escala de grises, contraste, giro y reducción de ruido. Los márgenes, orientación automática y los casos de dobles páginas deben evaluarse antes de automatizar el recorte. OCRmyPDF usa pikepdf y genera una copia buscable con transformación de orientación e inclinación. pikepdf se distribuye bajo MPL-2.0. Se aplazó incorporar OpenCV y scikit-image al núcleo hasta que haya casos de evaluación para sus transformaciones.

Docling separa análisis estructural de edición. Su JSON se conserva como evidencia y debe compararse visualmente con el original antes de trasladar tablas y encabezados al manuscrito.

[pypdfium2](https://pypi.org/project/pypdfium2/4.30.1/) · [Pillow](https://pillow.readthedocs.io/) · [pikepdf](https://pikepdf.readthedocs.io/) · [Opciones de Docling](https://docling-project.github.io/docling/reference/pipeline_options/)
