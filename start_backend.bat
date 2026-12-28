@echo off
REM Запуск бэкенда CRM системы

cd /d "%~dp0"

echo Starting backend on port 10000...

call .\venv\Scripts\python run_server.py

pause
