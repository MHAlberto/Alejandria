# Hardware

Máquina observada: NVIDIA GTX 1660 Ti de 6144 MiB de VRAM. Docker Desktop reportó seis CPU y 8 292 249 600 bytes de RAM asignados. Los límites iniciales son 2 GB para cada uno de los procesos worker y Tesseract, 3 GB para PaddleOCR y 4 GB para Docling. Son límites operativos configurables, no mediciones de consumo.

Los perfiles pesados deben probarse individualmente. CPU es el perfil predeterminado. La aceleración de Docker Desktop en Windows requiere el backend WSL 2 y un controlador NVIDIA compatible. La presencia de la GPU en Windows no demuestra acceso desde el contenedor ni compatibilidad de las ruedas CUDA.

[GPU con Docker Desktop](https://docs.docker.com/desktop/features/gpu/) · [Opciones de aceleración de Docling](https://docling-project.github.io/docling/reference/pipeline_options/)
