# Instalación

Requisitos: Docker con Compose v2.24.4 o superior, modo Linux en Docker Desktop, y acceso a registros de imágenes y paquetes durante la construcción. Los perfiles de OCR avanzado realizan descargas adicionales de pesos. El entorno predeterminado es CPU.

En PowerShell, ejecuta `./infrastructure/scripts/install.ps1`. En Linux, ejecuta `sh infrastructure/scripts/install.sh`. Ambos lanzan `docker compose up -d --build --wait`.

Studio escucha en [localhost:5173](http://localhost:5173) y Swagger en [localhost:8000/docs](http://localhost:8000/docs). Los motores OCR reciben peticiones solo en la red interna de Compose. Para comprobar el entorno, usa `docker compose ps` y `docker compose exec -T api alejandria doctor`.

## Datos

El volumen `library` contiene base de datos, originales y productos. `docker compose down` conserva el volumen. Mantén copias de respaldo verificadas del volumen completo. Antes de copiar SQLite en bruto, detén los servicios. Para los pesos, Compose usa el volumen separado `models`.

Límites de tamaño y recursos en [.env.example](../.env.example). Crea `.env` solamente si necesitas ajustar valores.

## Pruebas

```sh
docker compose -p alejandria-test -f compose.yaml -f compose.test.yaml -f compose.test.isolated.yaml run --build --rm --no-deps tests
docker compose -p alejandria-test -f compose.yaml -f compose.test.yaml -f compose.test.isolated.yaml up -d --build --wait api frontend worker ocr-tesseract publisher
docker compose -p alejandria-test -f compose.yaml -f compose.test.yaml -f compose.test.isolated.yaml run --build --rm --no-deps browser-tests
```

El proyecto de prueba usa un volumen independiente y servicios sin puertos públicos. Los documentos sintéticos permanecen en ese volumen para volver a consultar resultados.
