$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
docker version
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
docker compose ps
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
docker compose exec -T api alejandria doctor
exit $LASTEXITCODE
