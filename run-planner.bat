@echo off
cd /d "%~dp0"

set /p ASSEMBLY_DAY="Assembly start (days from today, e.g. 90 or 30): "
if "%ASSEMBLY_DAY%"=="" set ASSEMBLY_DAY=90

echo.
python main.py %ASSEMBLY_DAY%
echo.
pause
