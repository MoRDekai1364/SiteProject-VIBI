@echo off
set "SCRIPT_DIR=%~dp0"
set "LOG_DIR=%SCRIPT_DIR%logs"

if "%1"=="running" goto :EXECUTE
cmd /c "%~f0" running
exit /b

:EXECUTE
if not exist "%TEMP%\django_env_vars.tmp" exit /b 1
for /f "usebackq delims=" %%a in ("%TEMP%\django_env_vars.tmp") do set "%%a"

cd /d "%SCRIPT_DIR%"

if exist "%VENV_PATH%\Scripts\python.exe" (
    echo Collecting static files
    "%VENV_PATH%\Scripts\python.exe" manage.py collectstatic --noinput 2> "%LOG_DIR%\crash_tape.log"
    
    if errorlevel 1 (
        echo [WARNING] Static file collection had errors
        copy /y "%LOG_DIR%\crash_tape.log" "%LOG_DIR%\static_error.log" >nul
    ) else (
        echo Static files collected successfully
    )
) else (
    echo [ERROR] Python not found in %VENV_PATH% >> "%LOG_DIR%\crash_tape.log"
    exit /b 1
)

exit /b
