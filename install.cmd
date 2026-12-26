@echo off
setlocal enabledelayedexpansion

REM Global Windows CMD installer for Warung Nirmala AI ("warung" command)
REM One-liner in Windows CMD:
REM   curl -fsSL https://raw.githubusercontent.com/adityaagustiawan/warung-nirmala-ai/main/install.cmd -o "%TEMP%\warung-install.cmd" && "%TEMP%\warung-install.cmd"

set "REPO_URL=https://github.com/adityaagustiawan/warung-nirmala-ai.git"
set "ZIP_URL=https://github.com/adityaagustiawan/warung-nirmala-ai/archive/refs/heads/main.zip"
set "INSTALL_DIR=%USERPROFILE%\.warung-nirmala"
set "BIN_DIR=%INSTALL_DIR%\bin"

echo.
echo [1/4] Downloading Warung Nirmala AI to %INSTALL_DIR%...
where git >nul 2>&1
if %ERRORLEVEL%==0 (
    if exist "%INSTALL_DIR%\.git" (
        git -C "%INSTALL_DIR%" pull --ff-only
    ) else (
        if exist "%INSTALL_DIR%" rmdir /s /q "%INSTALL_DIR%"
        git clone --depth 1 "%REPO_URL%" "%INSTALL_DIR%"
    )
) else (
    echo git not found, downloading ZIP archive...
    set "TMP_ZIP=%TEMP%\warung-nirmala-main.zip"
    set "TMP_EXTRACT=%TEMP%\warung-nirmala-extract"
    curl -fsSL "%ZIP_URL%" -o "!TMP_ZIP!" || (echo Download failed. & exit /b 1)
    if exist "!TMP_EXTRACT!" rmdir /s /q "!TMP_EXTRACT!"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Path '!TMP_ZIP!' -DestinationPath '!TMP_EXTRACT!' -Force" || (echo Extract failed. & exit /b 1)
    if exist "%INSTALL_DIR%" rmdir /s /q "%INSTALL_DIR%"
    move "!TMP_EXTRACT!\warung-nirmala-ai-main" "%INSTALL_DIR%" >nul
    del /f /q "!TMP_ZIP!" 2>nul
    rmdir /s /q "!TMP_EXTRACT!" 2>nul
)

echo.
echo [2/4] Setting up Python 3.13 environment via uv...
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
where uv >nul 2>&1
if not %ERRORLEVEL%==0 (
    echo Installing uv...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" || (echo Failed to install uv. & exit /b 1)
    set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
)

cd /d "%INSTALL_DIR%"
if not exist "%INSTALL_DIR%\.venv\Scripts\python.exe" (
    uv venv --python 3.13 "%INSTALL_DIR%\.venv" || uv venv --python ">=3.11,<3.14" "%INSTALL_DIR%\.venv" || (echo Failed to create venv. & exit /b 1)
)
uv pip install --python "%INSTALL_DIR%\.venv\Scripts\python.exe" -r "%INSTALL_DIR%\requirements.txt" || (echo Failed to install packages. & exit /b 1)

echo.
echo [3/4] Creating global 'warung' command in %BIN_DIR%...
if not exist "%BIN_DIR%" mkdir "%BIN_DIR%"
(
    echo @echo off
    echo setlocal
    echo chcp 65001 ^>nul 2^>^&1
    echo "%INSTALL_DIR%\.venv\Scripts\python.exe" "%INSTALL_DIR%\run_warung.py" %%*
) > "%BIN_DIR%\warung.cmd"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$bin = '%BIN_DIR%'; $cur = [Environment]::GetEnvironmentVariable('Path', 'User'); if (-not $cur) { $cur = '' }; $parts = $cur -split ';' | Where-Object { $_ -ne '' }; if ($parts -notcontains $bin) { [Environment]::SetEnvironmentVariable('Path', (($parts + $bin) -join ';'), 'User'); Write-Host 'Added to Windows User PATH:' $bin } else { Write-Host 'Already in Windows User PATH:' $bin }"

set "PATH=%BIN_DIR%;%PATH%"

echo.
echo [4/4] Verifying 'warung --check'...
call "%BIN_DIR%\warung.cmd" --check || (echo Verification failed. & exit /b 1)

echo.
echo ====================================================================
echo   Warung Nirmala AI installed globally!
echo   Open a new CMD window (or right here) and type:  warung
echo ====================================================================
endlocal
