# One-time setup script for running Bấm Bừa Mà Hay (@bambuamahay) locally on Windows Desktop
# Usage in Windows PowerShell inside repo root:
#   powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1

$ErrorActionPreference = "Stop"

Write-Host "=== 1. Kiem tra Python 3 & FFmpeg ===" -ForegroundColor Cyan
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Chua tim thay Python. Cai Python 3.11+ tu https://www.python.org/downloads/ (nho tich 'Add Python to PATH')."
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "Dang cai FFmpeg qua winget..." -ForegroundColor Yellow
    winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
}

Write-Host "=== 2. Tao moi truong ao (.venv) va cai thu vien ===" -ForegroundColor Cyan
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m pip install "yt-dlp[default,curl-cffi]" edge-tts faster-whisper "notebooklm-py[headless]" playwright pillow requests httpx python-dotenv pytest

Write-Host "=== 3. Cai trinh duyet Chromium cho Phone UI Simulator ===" -ForegroundColor Cyan
.\.venv\Scripts\playwright.exe install chromium

Write-Host "=== 4. Chay kiem tra he thong (pytest) ===" -ForegroundColor Cyan
.\.venv\Scripts\pytest.exe -q

Write-Host "=== 5. Kiem tra dang nhap NotebookLM ===" -ForegroundColor Cyan
$authCheck = .\.venv\Scripts\notebooklm.exe auth check --test --passive 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Chua dang nhap NotebookLM tren may nay. Hay chay 1 lan duy nhat:" -ForegroundColor Yellow
    Write-Host "  .\.venv\Scripts\notebooklm.exe login" -ForegroundColor Green
} else {
    Write-Host "NotebookLM da san sang!" -ForegroundColor Green
}

Write-Host ""
Write-Host "HOAN TAT! Bay gio hay mo thu muc nay trong Antigravity Desktop va dan link TikTok bat ky." -ForegroundColor Green
