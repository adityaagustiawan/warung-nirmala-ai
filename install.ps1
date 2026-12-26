# Global Windows PowerShell installer for Warung Nirmala AI ("warung" command)
# One-liner in PowerShell:
#   irm https://raw.githubusercontent.com/adityaagustiawan/warung-nirmala-ai/main/install.ps1 | iex

$ErrorActionPreference = "Stop"

$RepoUrl = "https://github.com/adityaagustiawan/warung-nirmala-ai.git"
$ZipUrl = "https://github.com/adityaagustiawan/warung-nirmala-ai/archive/refs/heads/main.zip"
$InstallDir = Join-Path $env:USERPROFILE ".warung-nirmala"
$BinDir = Join-Path $InstallDir "bin"

Write-Host "`n[1/4] Downloading Warung Nirmala AI to $InstallDir..." -ForegroundColor Cyan
if (Get-Command git -ErrorAction SilentlyContinue) {
    if (Test-Path (Join-Path $InstallDir ".git")) {
        git -C $InstallDir pull --ff-only
    } else {
        if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
        git clone --depth 1 $RepoUrl $InstallDir
    }
} else {
    $tmpZip = Join-Path $env:TEMP "warung-nirmala-main.zip"
    $tmpDir = Join-Path $env:TEMP "warung-nirmala-extract"
    Invoke-WebRequest -Uri $ZipUrl -OutFile $tmpZip
    if (Test-Path $tmpDir) { Remove-Item -Recurse -Force $tmpDir }
    Expand-Archive -Path $tmpZip -DestinationPath $tmpDir -Force
    if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
    Move-Item (Join-Path $tmpDir "warung-nirmala-ai-main") $InstallDir
    Remove-Item -Force $tmpZip -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force $tmpDir -ErrorAction SilentlyContinue
}

Write-Host "`n[2/4] Setting up Python 3.13 environment via uv..." -ForegroundColor Cyan
$env:PATH = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\.cargo\bin;$env:PATH"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    irm https://astral.sh/uv/install.ps1 | iex
    $env:PATH = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\.cargo\bin;$env:PATH"
}

$venvPy = Join-Path $InstallDir ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    uv venv --python 3.13 (Join-Path $InstallDir ".venv")
}
uv pip install --python $venvPy -r (Join-Path $InstallDir "requirements.txt")

Write-Host "`n[3/4] Installing global 'warung' command..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

$warungCmd = @"
@echo off
setlocal
chcp 65001 >nul 2>&1
"$venvPy" "$InstallDir\run_warung.py" %*
"@
Set-Content -Path (Join-Path $BinDir "warung.cmd") -Value $warungCmd -Encoding ASCII

$curPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @()
if ($curPath) { $parts = $curPath -split ";" | Where-Object { $_ -ne "" } }
if ($parts -notcontains $BinDir) {
    [Environment]::SetEnvironmentVariable("Path", (($parts + $BinDir) -join ";"), "User")
    Write-Host "Added $BinDir to Windows User PATH." -ForegroundColor Green
}
$env:PATH = "$BinDir;$env:PATH"

Write-Host "`n[4/4] Verifying 'warung --check'..." -ForegroundColor Cyan
& $venvPy (Join-Path $InstallDir "run_warung.py") --check

Write-Host "`nWarung Nirmala AI installed! Open a new terminal (or run here): warung" -ForegroundColor Green
