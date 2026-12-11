# CloudWatchdog Local Setup Script (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "==> Creating Python virtual environment (.venv)..." -ForegroundColor Cyan
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

Write-Host "==> Installing backend dependencies..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

Write-Host "==> Installing frontend dependencies..." -ForegroundColor Cyan
Push-Location frontend
npm install
Pop-Location

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "==> Created .env from .env.example" -ForegroundColor Green
}

Write-Host "==> Local setup complete!" -ForegroundColor Green
Write-Host "Run backend: .\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --port 8000"
Write-Host "Run frontend: cd frontend; npm run dev"
