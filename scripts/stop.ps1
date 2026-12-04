$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

docker compose --project-directory $projectRoot -f (Join-Path $projectRoot "compose.yaml") down
exit $LASTEXITCODE
