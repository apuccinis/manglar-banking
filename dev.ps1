# Levanta Manglar desde cero en Windows (sin make): dependencias, migraciones, datos demo,
# API (:8000) y frontend (:5173). Uso: .\dev.ps1   (Ctrl+C detiene ambos)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$usaUv = [bool](Get-Command uv -ErrorAction SilentlyContinue)
function Invoke-Uv {
    if ($usaUv) { & uv @args } else { & python -m uv @args }
    if ($LASTEXITCODE -ne 0) { throw "Falló: uv $args" }
}

Write-Host '==> Backend: dependencias, migraciones y datos demo'
Push-Location backend
Invoke-Uv sync
Invoke-Uv run alembic upgrade head
Invoke-Uv run python -m app.infraestructura.seed
Pop-Location

Write-Host '==> Frontend: dependencias'
Push-Location frontend
if (-not (Test-Path node_modules)) { npm install }
Pop-Location

Write-Host '==> API en http://localhost:8000/docs'
if ($usaUv) { $exe = 'uv'; $argumentos = 'run uvicorn app.infraestructura.main:app --reload --port 8000' }
else { $exe = 'python'; $argumentos = '-m uv run uvicorn app.infraestructura.main:app --reload --port 8000' }
$api = Start-Process -FilePath $exe -ArgumentList $argumentos -WorkingDirectory (Join-Path $PSScriptRoot 'backend') -NoNewWindow -PassThru

try {
    Write-Host '==> Interfaz en http://localhost:5173'
    Push-Location frontend
    npm run dev
}
finally {
    Pop-Location
    taskkill /PID $api.Id /T /F | Out-Null
}
