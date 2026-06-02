@echo off
chcp 65001 > nul
title FaceLive Backend
cd /d "%~dp0"

set "SCOOP=%USERPROFILE%\scoop"
set "PATH=%SCOOP%\shims;%SCOOP%\apps\python311\current;%SCOOP%\apps\python311\current\Scripts;%PATH%"

cd /d "%~dp0backend"
call ".venv\Scripts\activate.bat"

echo.
echo  [Backend] Iniciando FastAPI en http://localhost:8000
echo  [Backend] Presiona Ctrl+C para detener
echo.

uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
