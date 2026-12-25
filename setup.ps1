# Windows setup. Run in PowerShell from the project folder:
#   powershell -ExecutionPolicy Bypass -File setup.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Install($command, $id) {
    if (Get-Command $command -ErrorAction SilentlyContinue) { Write-Host "$command already installed"; return }
    winget install --id $id -e --accept-source-agreements --accept-package-agreements
}

Install ffmpeg Gyan.FFmpeg
Install uv astral-sh.uv
Install yt-dlp yt-dlp.yt-dlp
# pick up the new PATH entries in this window
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

# FriBiDi (Tamil text in graphs) comes from MSYS2
if (-not (Test-Path tools\libfribidi-0.dll)) {
    if (-not (Test-Path C:\msys64\usr\bin\bash.exe)) {
        winget install --id MSYS2.MSYS2 -e --accept-source-agreements --accept-package-agreements
    }
    C:\msys64\usr\bin\bash.exe -lc "pacman -Sy --noconfirm --needed mingw-w64-x86_64-fribidi"
    New-Item -ItemType Directory -Force tools | Out-Null
    Copy-Item C:\msys64\mingw64\bin\libfribidi-0.dll tools\
}

uv sync

Write-Host "`nChecks:"
ffmpeg -v error -f lavfi -i color=s=640x360:d=0.2 -c:v h264_nvenc -f null -
if ($LASTEXITCODE -eq 0) { Write-Host "NVIDIA encoder: ok" } else { Write-Host "NVIDIA encoder: not working, renders will use the CPU" }
uv run python -c "import os; os.environ['PATH'] = os.path.abspath('tools') + os.pathsep + os.environ['PATH']; from PIL import features; print('Tamil shaping:', 'ok' if features.check('raqm') else 'MISSING')"
if (Get-Command agy -ErrorAction SilentlyContinue) { Write-Host "agy: found" } else { Write-Host "agy: NOT FOUND - install the Antigravity CLI and sign in" }
