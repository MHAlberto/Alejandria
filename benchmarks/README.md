# Benchmark OCR

`datasets/archivo-sintetico.txt` es la referencia del escaneo que genera el programa de comprobación. Los resultados miden el texto, tiempo completo de petición, CPU visible, motor y parámetros. Una primera ejecución puede incluir descarga e inicialización. Ejecuta una segunda para medir el reconocimiento con pesos ya cargados.

```sh
docker compose exec -T publisher python - tesseract < benchmarks/scripts/smoke.py
```

En PowerShell:

```powershell
Get-Content -Raw benchmarks/scripts/smoke.py | docker compose exec -T publisher python - tesseract
```

Activa el perfil específico antes de medir `paddle` o `docling`. Para medir un libro en la biblioteca, `alejandria benchmark LIBRO EJECUCIÓN PÁGINA /data/inbox/referencia.txt` registra CER, WER y cobertura de caracteres en su workspace.
