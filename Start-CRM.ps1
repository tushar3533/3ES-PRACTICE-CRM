$ErrorActionPreference = "Continue"

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "  3ES Practice Intelligence CRM (Laravel 13 -> FastAPI)" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] Docker is not installed." -ForegroundColor Red; exit 1
}
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Docker Desktop is not running." -ForegroundColor Red; exit 1
}

function New-SecureToken {
    param([int]$Bytes = 24)
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $buf = New-Object byte[] $Bytes
    $rng.GetBytes($buf)
    return ([Convert]::ToBase64String($buf) -replace '[+/=]', '')
}

if (-not (Test-Path ".env")) {
    Write-Host "[INFO] Creating .env from .env.example with unique project & secure secrets..." -ForegroundColor Yellow
    $content = Get-Content ".env.example" -Raw
    $content = $content.Replace("REPLACE_WITH_SECURE_RANDOM_KEY", (New-SecureToken -Bytes 32))
    $content = $content.Replace("REPLACE_WITH_SECURE_DB_PASSWORD", (New-SecureToken -Bytes 18))
    $content = $content.Replace("REPLACE_WITH_SECURE_ROOT_PASSWORD", (New-SecureToken -Bytes 18))
    if (Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue) {
        $content = $content.Replace("DB_PORT=3306", "DB_PORT=3307")
    }
    Set-Content -Path ".env" -Value $content -Encoding UTF8
}

Write-Host "[INFO] Building Docker images..." -ForegroundColor Cyan
docker compose build
if ($LASTEXITCODE -ne 0) { Write-Host "[ERROR] Build failed." -ForegroundColor Red; exit 1 }

Write-Host "[INFO] Starting services..." -ForegroundColor Cyan
docker compose up -d
if ($LASTEXITCODE -ne 0) { Write-Host "[ERROR] Failed to start services (ensure ports 3000/8000 are free)." -ForegroundColor Red; exit 1 }

Write-Host "[INFO] Waiting for MySQL database health..." -ForegroundColor Cyan
$dbId = (docker compose ps -q db).Trim()
for ($i = 0; $i -lt 30; $i++) {
    if ($dbId -and (docker inspect --format="{{.State.Health.Status}}" $dbId 2>$null) -eq "healthy") { break }
    Start-Sleep -Seconds 2
}

Write-Host "[INFO] Waiting for backend startup & migrations..." -ForegroundColor Cyan
for ($i = 0; $i -lt 15; $i++) {
    try {
        $h = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -TimeoutSec 3
        if ($h.status -eq "ok") {
            Write-Host "[OK] Backend & MySQL healthy!" -ForegroundColor Green
            break
        }
    } catch { Start-Sleep -Seconds 2 }
}

Write-Host ""
Write-Host "  Frontend App : http://localhost:3000" -ForegroundColor Green
Write-Host "  API Docs     : http://localhost:8000/api/docs" -ForegroundColor Green
Write-Host "  Stop CRM     : powershell -ExecutionPolicy Bypass -File .\Stop-CRM.ps1" -ForegroundColor White
