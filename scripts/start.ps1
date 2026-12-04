$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

docker compose --project-directory $projectRoot -f (Join-Path $projectRoot "compose.yaml") up -d --build
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
Write-Host "Kanban Studio is available at http://localhost:8000"
