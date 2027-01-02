@echo off
REM Запуск бэкенда CRM системы

cd /d "%~dp0"

echo Starting backend on port 10000...

start /b .\venv\Scripts\python run_server.py >> backend.log 2>&1

REM Ожидаем готовность сервера (до ~30 секунд)
set /a attempts=0
:wait_loop
.\venv\Scripts\python -c "import socket;s=socket.socket();s.settimeout(1);s.connect(('127.0.0.1',10000));s.close()" >nul 2>&1
if not errorlevel 1 goto started
set /a attempts+=1
if %attempts% geq 30 (
    echo.
    echo Backend failed to start in 30 seconds, check backend.log
    pause
    exit /b 1
)
timeout /t 1 >nul
goto wait_loop

:started
echo.
echo Backend started on http://127.0.0.1:10000 (logs: backend.log)
pause
