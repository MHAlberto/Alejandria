# Registro de modelos

El manifiesto versionado describe orígenes, idiomas, licencias y rutas. Los archivos entrenados se mantienen en imágenes o en el volumen `models`. Los resultados OCR contienen motor, versión, parámetros, evidencia y tiempo.

Para habilitar PaddleOCR:

```sh
docker compose -f compose.yaml -f compose.engines.yaml --profile paddle up -d --build ocr-paddle
docker compose exec -T api alejandria models test ID_DEL_LIBRO --engine paddle --page 1
```

Usa `--profile docling`, `ocr-docling` y `--engine docling` para Docling. El arranque del servicio comprueba la instalación del paquete y la primera inferencia descarga e inicializa los pesos. Ejecuta el primer reconocimiento con un escaneo sintético para separar la descarga de cualquier libro real. Para usar un perfil pesado diferente, detén el anterior antes de iniciar el siguiente. El archivo `compose.gpu.yaml` agrega un perfil experimental de Paddle con CUDA 11.8, sujeto a compatibilidad con Docker Desktop y el controlador.

`alejandria models list` muestra disponibilidad del servicio. Una respuesta sana de HTTP verifica el proceso. Una ejecución completada con la página de referencia verifica la inferencia.

[Manifiesto](../models/manifest.yaml)
