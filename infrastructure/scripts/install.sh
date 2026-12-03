#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
docker compose version
docker compose up -d --build --wait
