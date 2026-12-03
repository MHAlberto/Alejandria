# Motores OCR

| Motor | Interfaz adoptada | Idiomas y consideraciones |
| --- | --- | --- |
| Tesseract 5.3 Debian | CLI TSV con palabras, coordenadas, agrupación y confianza. | Seis paquetes de idiomas impresos. Los pesos de la familia fast son el punto de partida en CPU. La familia best es más costosa y requiere medir exactitud en el corpus objetivo. |
| PaddleOCR 3.1.1 y PaddlePaddle 3.0 | PP-OCRv5 móvil, detector general y reconocedor Latin. | Compatible con español. El resultado del modelo agrupa líneas. Los modelos pueden descargarse localmente a la caché de PaddleX. |
| Docling 2.43 | Layout, TableFormer y Tesseract CLI para español. | Genera Markdown, coordenadas por región y JSON estructurado. La inferencia de composición y tablas usa pesos distintos de Tesseract. |
| OCRmyPDF Debian | Copia buscable con rotación e inclinación corregidas. | Tesseract y utilidades de PDF. El original se conserva aparte y se verifica por hash. |

Tesseract, tessdata y PaddleOCR se publican bajo Apache-2.0. Docling usa MIT para el código. Consulta las tarjetas de los pesos de Docling para las condiciones particulares.

PP-OCRv6 añade español en modelos multilingües a partir de una rama posterior a la fijada en el perfil. PP-StructureV3 requiere evaluar memoria y calidad del orden de lectura, especialmente en escaneos dobles. Kraken es una alternativa entrenable para tipografías históricas. MinerU, Marker, Surya y modelos visuales requieren validar licencia de pesos, memoria y fidelidad. El adaptador interno intercambia imágenes y resultados JSON con una interfaz común.

[Tesseract y archivos de datos](https://tesseract-ocr.github.io/tessdoc/Data-Files.html) · [PaddleOCR y PP-OCRv6](https://www.paddleocr.ai/main/en/index.html) · [Docling](https://docling-project.github.io/docling/) · [OCRmyPDF](https://ocrmypdf.readthedocs.io/en/stable/)
