# ============================================================
#  Kent Fine Touch  -  مشغّل المشروع الوحيد
#  Backend (Django)  : http://127.0.0.1:8000
#  Frontend (React)  : http://localhost:5173
#
#  شغّلي الملف ده بس. بيقفل أي سيرفر قديم/تايه (نسخة D: كمان)
#  وبيشغّل نسخة واحدة نضيفة من G: بس.
#  طريقة التشغيل: كليك يمين على الملف -> Run with PowerShell
#  أو من الـ terminal:  ./start-project.ps1
# ============================================================

$ErrorActionPreference = "SilentlyContinue"
$ROOT     = "G:\kent_fine\fine_touch_kent"
$BACKEND  = Join-Path $ROOT "backend"
$FRONTEND = Join-Path $ROOT "frontend"
$VENV_PY  = Join-Path $BACKEND ".venv\Scripts\python.exe"

Write-Host ""
Write-Host "=== Kent Fine Touch : تنضيف وتشغيل ===" -ForegroundColor Cyan

# --- 1) اقفل أي سيرفر Django قديم (أي مكان، نسخة D: كمان) ---
Write-Host "-> بقفل أي Django runserver قديم..." -ForegroundColor Yellow
Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" |
  Where-Object { $_.CommandLine -match "manage\.py\s+runserver" } |
  ForEach-Object {
    Write-Host ("   x قفلت PID {0}" -f $_.ProcessId)
    Stop-Process -Id $_.ProcessId -Force
  }

# --- 2) اقفل أي Vite/React dev server قديم ---
Write-Host "-> بقفل أي Vite frontend قديم..." -ForegroundColor Yellow
Get-CimInstance Win32_Process -Filter "Name='node.exe'" |
  Where-Object { $_.CommandLine -match "vite" } |
  ForEach-Object {
    Write-Host ("   x قفلت PID {0}" -f $_.ProcessId)
    Stop-Process -Id $_.ProcessId -Force
  }

Start-Sleep -Seconds 1

# --- 3) شغّل الباك اند من G: على 8000 ---
Write-Host "-> بشغّل الباك اند (Django) على 8000 من G:..." -ForegroundColor Green
if (-not (Test-Path $VENV_PY)) {
  Write-Host "!! مش لاقي الـ venv: $VENV_PY" -ForegroundColor Red
  Write-Host "   اتأكدي إن .venv موجودة في backend." -ForegroundColor Red
} else {
  Start-Process -FilePath $VENV_PY `
    -ArgumentList "manage.py","runserver","127.0.0.1:8000" `
    -WorkingDirectory $BACKEND `
    -WindowStyle Normal
}

# --- 4) شغّل الفرونت اند من G: على 5173 ---
Write-Host "-> بشغّل الفرونت اند (React/Vite) على 5173 من G:..." -ForegroundColor Green
Start-Process -FilePath "cmd.exe" `
  -ArgumentList "/k","npm run dev" `
  -WorkingDirectory $FRONTEND `
  -WindowStyle Normal

Start-Sleep -Seconds 4

Write-Host ""
Write-Host "=== تم ===" -ForegroundColor Cyan
Write-Host "  Backend  : http://127.0.0.1:8000/admin/" -ForegroundColor White
Write-Host "  Frontend : http://localhost:5173/" -ForegroundColor White
Write-Host ""
Write-Host "افتحي الفرونت على:  http://localhost:5173" -ForegroundColor Magenta
Write-Host "(اتفتح نافذتين سوداء - دول السيرفرات. متقفليهمش وانتي شغّالة.)" -ForegroundColor DarkGray
Write-Host ""
