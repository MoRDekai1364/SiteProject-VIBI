@echo off
set "SCRIPT_DIR=%~dp0"
set "LOG_DIR=%SCRIPT_DIR%logs"

if "%1"=="running" goto :EXECUTE
cmd /c "%~f0" running
exit /b

:EXECUTE
if not exist "%TEMP%\django_env_vars.tmp" (
    echo [ERROR] Environment not initialized! Run system_check.bat first.
    exit /b 1
)

for /f "usebackq delims=" %%a in ("%TEMP%\django_env_vars.tmp") do set "%%a"

cd /d "%SCRIPT_DIR%"

echo Starting Django Development Server
"%VENV_PATH%\Scripts\python.exe" manage.py runserver 2> "%LOG_DIR%\crash_tape.log"

if errorlevel 1 (
    echo.
    echo ============================================
    echo [ERROR] Server crashed! 
    echo ============================================
    echo.
    
    REM Merge crash logs
    echo [%DATE% %TIME%] --- CRASH START --- >> "%LOG_DIR%\main_log.log"
    type "%LOG_DIR%\crash_tape.log" >> "%LOG_DIR%\main_log.log"
    echo [%DATE% %TIME%] --- CRASH END --- >> "%LOG_DIR%\main_log.log"
    
    REM Check for common issues and auto-fix
    findstr /C:"Pillow is not installed" "%LOG_DIR%\crash_tape.log" >nul
    if not errorlevel 1 (
        echo [AUTO-FIX] Pillow error detected. Installing now
        "%VENV_PATH%\Scripts\python.exe" -m pip install --force-reinstall Pillow >> "%LOG_DIR%\boot.log" 2>&1
        echo Pillow reinstalled. Please restart the server.
    )
    
    REM Show the error in notepad
    echo Opening error log
    start notepad "%LOG_DIR%\crash_tape.log"
    
    copy /y "%LOG_DIR%\main_log.log" + "%LOG_DIR%\boot.log" "%LOG_DIR%\boot.log" >nul
)

exit /b
