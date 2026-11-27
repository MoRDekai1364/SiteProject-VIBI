@echo off
cd /d "%~dp0"
python "start_project.bat" 2>nul || java -jar "start_project.bat" 2>nul || call "start_project.bat"
if %errorlevel% neq 0 pause
