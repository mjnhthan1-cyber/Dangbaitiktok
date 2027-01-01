# One-time setup script for running Bấm Bừa Mà Hay (@bambuamahay) locally on Windows Desktop
# Usage in Windows PowerShell inside repo root:
#   powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1

$ErrorActionPreference = "Stop"

function Resolve-Python312 {
    # Prefer Python 3.12 (guaranteed prebuilt Windows wheels for av, faster-whisper, onnxruntime, ctranslate2)
    $py312 = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
    if ($LASTEXITCODE -eq 0 -and $py312) {
        return $py312.Trim()
    }
    $localPy312 = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
    if (Test-Path $localPy312) {
        return $localPy312
    }
    $defaultPy = Get-Command python -ErrorAction SilentlyContinue
    if ($defaultPy) {
        $ver = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
        if ($ver -eq "3.12" -or $ver -eq "3.11") {
            return $defaultPy.Source
        }
        Write-Host "Phat hien Python $ver (de bi loi build 'av'). Dang tu dong cai Python 3.12 qua winget..." -ForegroundColor Yellow
    } else {
        Write-Host "Chua co Python 3.12. Dang tu dong cai Python 3.12 qua winget..." -ForegroundColor Yellow
    }
    winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
    if (Test-Path $localPy312) {
        return $localPy312
    }
    $py312After = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
    if ($LASTEXITCODE -eq 0 -and $py312After) {
        return $py312After.Trim()
    }
    Write-Error "Da cai Python 3.12. Hay tat PowerShell roi mo lai va chay lai setup_windows.ps1."
}

Write-Host "=== 1. Kiem tra Python 3.12 & FFmpeg ===" -ForegroundColor Cyan
$pythonExe = Resolve-Python312
Write-Host "Su dung Python: $pythonExe" -ForegroundColor Green

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "Dang cai FFmpeg qua winget..." -ForegroundColor Yellow
    winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
}

Write-Host "=== 2. Tao moi truong ao (.venv) voi Python 3.12 ===" -ForegroundColor Cyan
if (Test-Path ".venv") {
    $venvVer = & .\.venv\Scripts\python.exe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
    if ($venvVer -ne "3.12" -and $venvVer -ne "3.11") {
        Write-Host "Xoa .venv cu (Python $venvVer) de tao lai bang Python 3.12..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force ".venv"
    }
}
if (-not (Test-Path ".venv")) {
    & $pythonExe -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Tao .venv that bai." }
}

$venvPy = ".\.venv\Scripts\python.exe"
& $venvPy -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Cap nhat pip that bai." }

Write-Host "=== 3. Cai dat cac thu vien chinh ===" -ForegroundColor Cyan
& $venvPy -m pip install -e .
if ($LASTEXITCODE -ne 0) { throw "pip install -e . that bai." }

& $venvPy -m pip install --prefer-binary "yt-dlp[default,curl-cffi]" edge-tts "notebooklm-py[headless]" playwright pillow requests httpx python-dotenv pytest
if ($LASTEXITCODE -ne 0) { throw "Cai thu vien chinh that bai." }

Write-Host "=== 4. Cai faster-whisper (ban nhi phan, khong bien dich C++) ===" -ForegroundColor Cyan
& $venvPy -m pip install --only-binary=:all: av
& $venvPy -m pip install --prefer-binary faster-whisper
if ($LASTEXITCODE -ne 0) { throw "Cai faster-whisper that bai." }

Write-Host "=== 5. Cai trinh duyet Chromium cho Phone UI Simulator ===" -ForegroundColor Cyan
& $venvPy -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw "Cai Chromium that bai." }

Write-Host "=== 6. Chay kiem tra he thong (pytest) ===" -ForegroundColor Cyan
& $venvPy -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Kiem tra pytest co loi." }

Write-Host "=== 7. Kiem tra dang nhap NotebookLM ===" -ForegroundColor Cyan
& .\.venv\Scripts\notebooklm.exe auth check --test --passive 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Chua dang nhap NotebookLM tren may nay. Hay chay 1 lan duy nhat:" -ForegroundColor Yellow
    Write-Host "  .\.venv\Scripts\notebooklm.exe login" -ForegroundColor Green
} else {
    Write-Host "NotebookLM da san sang!" -ForegroundColor Green
}

Write-Host ""
Write-Host "HOAN TAT! Bay gio hay mo thu muc nay trong Antigravity Desktop va dan link TikTok bat ky." -ForegroundColor Green
