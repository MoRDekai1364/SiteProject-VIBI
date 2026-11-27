@echo off
cd /d "%~dp0"
python "start_mapper.bat" 2>nul || java -jar "start_mapper.bat" 2>nul || call "start_mapper.bat"
if %errorlevel% neq 0 pause
