$ErrorActionPreference = "Continue"
Write-Host "Stopping 3ES Practice Intelligence CRM (preserving MySQL volumes)..." -ForegroundColor Cyan
docker compose stop
Write-Host "[OK] Stopped safely." -ForegroundColor Green
