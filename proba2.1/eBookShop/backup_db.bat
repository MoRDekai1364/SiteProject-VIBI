@echo off
set "SCRIPT_DIR=%~dp0"
set "LOG_DIR=%SCRIPT_DIR%logs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

for /f "tokens=2-4 delims=/ " %%a in ('date /t') do set "ds=%%c-%%a-%%b"
for /f "tokens=1-2 delims=: " %%a in ('time /t') do set "ts=%%a%%b"

if exist "%SCRIPT_DIR%db.sqlite3" (
    copy /y "%SCRIPT_DIR%db.sqlite3" "%LOG_DIR%\db_backup_%ds%_%ts%.sqlite3" >nul
    echo [DEBUG] Database backup created. >> "%LOG_DIR%\boot.log"
)