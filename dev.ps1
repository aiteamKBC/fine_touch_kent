# Run the whole site locally with one command:  .\dev.ps1
#   1. Postgres (docker-compose.dev.yml, port 5433)
#   2. Django   http://127.0.0.1:8000  (admin: /admin/)
#   3. Vite     http://localhost:5173  (the site; proxies /api and /media to Django)
# Both servers print into this window. Ctrl+C stops both.
# Needs Docker Desktop running, backend\.venv and frontend\node_modules installed (see README).

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root 'backend\.venv\Scripts\python.exe'

if (-not (Test-Path $python)) { throw "backend\.venv is missing. Create it first (README: Backend setup)." }
if (-not (Test-Path (Join-Path $root 'frontend\node_modules'))) { throw "frontend\node_modules is missing. Run 'npm install' in frontend first." }

Write-Host '[db] starting Postgres...' -ForegroundColor DarkYellow
docker compose -f (Join-Path $root 'docker-compose.dev.yml') up -d --wait db
if ($LASTEXITCODE -ne 0) { throw 'Postgres did not start. Is Docker Desktop running?' }

Write-Host '[api] applying migrations...' -ForegroundColor DarkYellow
& $python (Join-Path $root 'backend\manage.py') migrate --noinput | Out-Null

$env:PYTHONUNBUFFERED = '1'
$backend = Start-Process -FilePath $python -ArgumentList 'manage.py', 'runserver', '127.0.0.1:8000' `
    -WorkingDirectory (Join-Path $root 'backend') -NoNewWindow -PassThru

Write-Host ''
Write-Host '  Site:  http://localhost:5173/ar' -ForegroundColor Green
Write-Host '  Admin: http://127.0.0.1:8000/admin/' -ForegroundColor Green
Write-Host '  Ctrl+C stops both servers.' -ForegroundColor Green
Write-Host ''

try {
    Push-Location (Join-Path $root 'frontend')
    npm run dev
}
finally {
    Pop-Location
    if ($backend -and -not $backend.HasExited) {
        # runserver starts a child process for autoreload: stop the whole tree.
        taskkill /PID $backend.Id /T /F | Out-Null
    }
    Write-Host 'Stopped the frontend and the backend.' -ForegroundColor DarkYellow
}
