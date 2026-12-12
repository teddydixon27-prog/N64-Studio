$ErrorActionPreference = "Stop"

Write-Host "Installing build dependencies..." -ForegroundColor Cyan
py -m pip install --upgrade pip
py -m pip install -r requirements.txt

Write-Host "Building N64 Studio..." -ForegroundColor Cyan
py -m PyInstaller --noconfirm --clean --windowed --name "N64 Studio" --collect-all PySide6 main.py

Write-Host ""
Write-Host "Build complete: dist\N64 Studio\N64 Studio.exe" -ForegroundColor Green
Write-Host "Mupen64Plus must be installed separately and selected in N64 Studio Settings."
