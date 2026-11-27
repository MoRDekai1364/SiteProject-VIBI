@echo off
title Django eBookShop - Starting
color 0A

set "SCRIPT_DIR=%~dp0"
set "LOG_DIR=%SCRIPT_DIR%logs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

echo.
echo ============================================
echo    Django eBookShop Auto-Start
echo ============================================
echo.

echo [1/4] Validating Environment Paths
call "%SCRIPT_DIR%system_check.bat"
if errorlevel 1 (
    color 0C
    echo.
    echo [ERROR] Environment setup failed!
    echo Check %LOG_DIR%\boot.log for details.
    echo.
    start notepad "%LOG_DIR%\boot.log"
    exit /b 1
)

for /f "usebackq delims=" %%a in ("%TEMP%\django_env_vars.tmp") do set "%%a"

set "MODELS_PATH=%SCRIPT_DIR%main\models.py"
set "SETTINGS_PATH=%SCRIPT_DIR%eBookShop\settings.py"

set "RUN_MIGRATE=N"
set "RUN_STATIC=N"

if "%~1"=="/safe" (
    set "RUN_MIGRATE=Y"
    set "RUN_STATIC=Y"
)

REM Check if migrations needed
if not exist "%LOG_DIR%\models_checksum.txt" set "RUN_MIGRATE=Y"
if exist "%MODELS_PATH%" if "%RUN_MIGRATE%"=="N" (
    for /f "skip=1 delims=" %%h in ('certutil -hashfile "%MODELS_PATH%" SHA256') do (
        set "CURR_M_HASH=%%h"
        goto :CHECK_M
    )
)
:CHECK_M
if exist "%MODELS_PATH%" if "%RUN_MIGRATE%"=="N" (
    set /p LAST_M_HASH=<"%LOG_DIR%\models_checksum.txt" 2>nul
    if not "%CURR_M_HASH%"=="%LAST_M_HASH%" set "RUN_MIGRATE=Y"
)

REM Check if static files collection needed
if not exist "%LOG_DIR%\settings_checksum.txt" set "RUN_STATIC=Y"
if exist "%SETTINGS_PATH%" if "%RUN_STATIC%"=="N" (
    for /f "skip=1 delims=" %%h in ('certutil -hashfile "%SETTINGS_PATH%" SHA256') do (
        set "CURR_S_HASH=%%h"
        goto :CHECK_S
    )
)
:CHECK_S
if exist "%SETTINGS_PATH%" if "%RUN_STATIC%"=="N" (
    set /p LAST_S_HASH=<"%LOG_DIR%\settings_checksum.txt" 2>nul
    if not "%CURR_S_HASH%"=="%LAST_S_HASH%" set "RUN_STATIC=Y"
)

if "%RUN_MIGRATE%"=="Y" (
    echo [2/4] Processing Migrations
    call "%SCRIPT_DIR%Migrations.bat"
    if errorlevel 1 (
        color 0E
        echo [WARNING] Migrations had issues - check logs
    ) else (
        if defined CURR_M_HASH echo %CURR_M_HASH% > "%LOG_DIR%\models_checksum.txt"
    )
) else (
    echo [2/4] Migrations [SKIPPED - No changes detected]
)

if "%RUN_STATIC%"=="Y" (
    echo [3/4] Processing Static Files
    call "%SCRIPT_DIR%collectstatic.bat"
    if errorlevel 1 (
        color 0E
        echo [WARNING] Static files collection had issues - check logs
    ) else (
        if defined CURR_S_HASH echo %CURR_S_HASH% > "%LOG_DIR%\settings_checksum.txt"
    )
) else (
    echo [3/4] Static Files [SKIPPED - No changes detected]
)

echo [4/4] Launching Project
echo.
echo ============================================
echo  Server starting at: http://127.0.0.1:8000
echo  Browser will open automatically
echo  Press Ctrl+C to stop the server
echo ============================================
echo.

REM Open browser immediately
start http://127.0.0.1:8000

REM Start the server (this will block until server stops)
call "%SCRIPT_DIR%runserver.bat"

REM Cleanup on successful exit
if not errorlevel 1 (
    if exist "%LOG_DIR%\crash_tape.log" del /f /q "%LOG_DIR%\crash_tape.log"
    echo.
    echo Server stopped successfully.
)

REM Exit cleanly without any user interaction
exit
