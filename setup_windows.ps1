# One-time setup script for running Bấm Bừa Mà Hay (@bambuamahay) locally on Windows Desktop
# Compatible with Windows PowerShell 5.1 and PowerShell 7+
# Usage in Windows PowerShell inside repo root:
#   powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1

# Keep Continue so native tools writing warnings to stderr do not abort PowerShell 5.1;
# we check $LASTEXITCODE explicitly after every required step.
$ErrorActionPreference = "Continue"

function Find-ExistingPython312 {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"),
        "C:\Program Files\Python312\python.exe",
        "C:\Python312\python.exe"
    )
    foreach ($p in $candidates) {
        if (Test-Path $p) {
            return $p
        }
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $py312 = cmd /c "py -3.12 -c ""import sys; print(sys.executable)"" 2>nul"
        if ($LASTEXITCODE -eq 0 -and $py312) {
            $trimmed = ($py312 | Select-Object -First 1).Trim()
            if (Test-Path $trimmed) { return $trimmed }
        }
    }
    $defaultPy = Get-Command python -ErrorAction SilentlyContinue
    if ($defaultPy) {
        $ver = cmd /c "python -c ""import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"" 2>nul"
        $vStr = ($ver | Select-Object -First 1)
        if ($vStr) { $vStr = $vStr.Trim() }
        if ($vStr -eq "3.12" -or $vStr -eq "3.11") {
            return $defaultPy.Source
        }
    }
    return $null
}

function Resolve-Python312 {
    $found = Find-ExistingPython312
    if ($found) { return $found }

    Write-Host "May chua co Python 3.12. Dang tu dong cai Python 3.12 qua winget..." -ForegroundColor Yellow
    & winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
    Start-Sleep -Seconds 2

    $foundAfter = Find-ExistingPython312
    if ($foundAfter) { return $foundAfter }

    Write-Host "Khong tim thay Python 3.12 sau khi cai. Hay tat PowerShell, mo lai va chay lai setup_windows.ps1." -ForegroundColor Red
    exit 1
}

Write-Host "=== 1. Kiem tra Python 3.12 & FFmpeg ===" -ForegroundColor Cyan
$pythonExe = Resolve-Python312
Write-Host "Su dung Python: $pythonExe" -ForegroundColor Green

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "Dang cai FFmpeg qua winget..." -ForegroundColor Yellow
    & winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
}

Write-Host "=== 2. Tao moi truong ao (.venv) voi Python 3.12 ===" -ForegroundColor Cyan
if (Test-Path ".venv") {
    $venvVer = cmd /c ".\.venv\Scripts\python.exe -c ""import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"" 2>nul"
    $vStr = ($venvVer | Select-Object -First 1)
    if ($vStr) { $vStr = $vStr.Trim() }
    if ($vStr -ne "3.12" -and $vStr -ne "3.11") {
        Write-Host "Xoa .venv cu (Python $vStr) de tao lai bang Python 3.12..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force ".venv"
    }
}
if (-not (Test-Path ".venv")) {
    & $pythonExe -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host "Tao .venv that bai." -ForegroundColor Red; exit 1 }
}

$venvPy = ".\.venv\Scripts\python.exe"
& $venvPy -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { Write-Host "Cap nhat pip that bai." -ForegroundColor Red; exit 1 }

Write-Host "=== 3. Cai dat cac thu vien chinh ===" -ForegroundColor Cyan
& $venvPy -m pip install -e .
if ($LASTEXITCODE -ne 0) { Write-Host "pip install -e . that bai." -ForegroundColor Red; exit 1 }

& $venvPy -m pip install --prefer-binary "yt-dlp[default,curl-cffi]" edge-tts "notebooklm-py[headless]" playwright pillow requests httpx python-dotenv pytest
if ($LASTEXITCODE -ne 0) { Write-Host "Cai thu vien chinh that bai." -ForegroundColor Red; exit 1 }

Write-Host "=== 4. Cai faster-whisper (ban nhi phan, khong bien dich C++) ===" -ForegroundColor Cyan
& $venvPy -m pip install --only-binary=:all: av
if ($LASTEXITCODE -ne 0) { Write-Host "Cai av (binary wheel) that bai." -ForegroundColor Red; exit 1 }

& $venvPy -m pip install --prefer-binary faster-whisper
if ($LASTEXITCODE -ne 0) { Write-Host "Cai faster-whisper that bai." -ForegroundColor Red; exit 1 }

Write-Host "=== 5. Cai trinh duyet Chromium cho Phone UI Simulator ===" -ForegroundColor Cyan
& $venvPy -m playwright install chromium
if ($LASTEXITCODE -ne 0) { Write-Host "Cai Chromium that bai." -ForegroundColor Red; exit 1 }

Write-Host "=== 6. Chay kiem tra he thong (pytest) ===" -ForegroundColor Cyan
& $venvPy -m pytest -q
if ($LASTEXITCODE -ne 0) { Write-Host "Kiem tra pytest co loi." -ForegroundColor Red; exit 1 }

Write-Host "=== 7. Kiem tra dang nhap NotebookLM ===" -ForegroundColor Cyan
cmd /c ".\.venv\Scripts\notebooklm.exe auth check --test --passive >nul 2>nul"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Chua dang nhap NotebookLM tren may nay. Hay chay 1 lan duy nhat:" -ForegroundColor Yellow
    Write-Host "  .\.venv\Scripts\notebooklm.exe login" -ForegroundColor Green
} else {
    Write-Host "NotebookLM da san sang!" -ForegroundColor Green
}

Write-Host ""
Write-Host "HOAN TAT! Bay gio hay mo thu muc nay trong Antigravity Desktop va dan link TikTok bat ky." -ForegroundColor Green
