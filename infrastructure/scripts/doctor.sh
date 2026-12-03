#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
docker version
docker compose ps
docker compose exec -T api alejandria doctor
