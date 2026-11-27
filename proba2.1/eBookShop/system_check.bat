@echo off
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
set "LOG_DIR=%SCRIPT_DIR%logs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

if exist "%TEMP%\django_env_vars.tmp" del /f /q "%TEMP%\django_env_vars.tmp"

REM Locate virtual environment
set "VENV_PATH="
if exist "%SCRIPT_DIR%venv\Scripts\python.exe" set "VENV_PATH=%SCRIPT_DIR%venv"
if exist "%SCRIPT_DIR%..\venv\Scripts\python.exe" set "VENV_PATH=%SCRIPT_DIR%..\venv"

if "%VENV_PATH%"=="" (
    echo [%DATE% %TIME%] [ERROR] Virtual environment not found! >> "%LOG_DIR%\boot.log"
    exit /b 1
)

if not exist "%SCRIPT_DIR%manage.py" (
    echo [%DATE% %TIME%] [ERROR] manage.py not found! >> "%LOG_DIR%\boot.log"
    exit /b 1
)

echo [1/4] Synchronizing Environment

REM Upgrade pip (silent, only if needed)
"%VENV_PATH%\Scripts\python.exe" -m pip install --upgrade pip --quiet >> "%LOG_DIR%\boot.log" 2>&1

REM Install/check Django
"%VENV_PATH%\Scripts\python.exe" -c "import django" >nul 2>&1
if errorlevel 1 (
    echo [%DATE% %TIME%] [INSTALL] django >> "%LOG_DIR%\boot.log"
    "%VENV_PATH%\Scripts\python.exe" -m pip install django --quiet >> "%LOG_DIR%\boot.log" 2>&1
)

REM Install/check django-crispy-forms (import as crispy_forms)
"%VENV_PATH%\Scripts\python.exe" -c "import crispy_forms" >nul 2>&1
if errorlevel 1 (
    echo [%DATE% %TIME%] [INSTALL] django-crispy-forms >> "%LOG_DIR%\boot.log"
    "%VENV_PATH%\Scripts\python.exe" -m pip install django-crispy-forms --quiet >> "%LOG_DIR%\boot.log" 2>&1
)

REM Install/check crispy-bootstrap4 (import as crispy_bootstrap4)
"%VENV_PATH%\Scripts\python.exe" -c "import crispy_bootstrap4" >nul 2>&1
if errorlevel 1 (
    echo [%DATE% %TIME%] [INSTALL] crispy-bootstrap4 >> "%LOG_DIR%\boot.log"
    "%VENV_PATH%\Scripts\python.exe" -m pip install crispy-bootstrap4 --quiet >> "%LOG_DIR%\boot.log" 2>&1
)

REM Install/check Pillow (import as PIL) - ONLY IF NOT WORKING
"%VENV_PATH%\Scripts\python.exe" -c "import PIL; from PIL import Image" >nul 2>&1
if errorlevel 1 (
    echo [%DATE% %TIME%] [INSTALL] Pillow (not found or broken) >> "%LOG_DIR%\boot.log"
    "%VENV_PATH%\Scripts\python.exe" -m pip install Pillow --quiet >> "%LOG_DIR%\boot.log" 2>&1
    
    REM Verify it worked
    "%VENV_PATH%\Scripts\python.exe" -c "import PIL; from PIL import Image" >nul 2>&1
    if errorlevel 1 (
        echo [%DATE% %TIME%] [ERROR] Pillow installation failed, trying force reinstall >> "%LOG_DIR%\boot.log"
        "%VENV_PATH%\Scripts\python.exe" -m pip install --force-reinstall --no-cache-dir Pillow >> "%LOG_DIR%\boot.log" 2>&1
    ) else (
        echo [%DATE% %TIME%] [SUCCESS] Pillow installed and verified >> "%LOG_DIR%\boot.log"
    )
)

REM Write environment variables
(echo VENV_PATH=%VENV_PATH%)> "%TEMP%\django_env_vars.tmp"
(echo PROJECT_APP_DIR=%SCRIPT_DIR%)>> "%TEMP%\django_env_vars.tmp"

echo [%DATE% %TIME%] Environment check completed >> "%LOG_DIR%\boot.log"
exit /b 0
