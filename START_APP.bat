@echo off
chcp 65001 > nul
title FaceLive Studio Local
cd /d "%~dp0"

echo.
echo  ================================================
echo   FaceLive Studio Local - Iniciando app
echo  ================================================
echo.

:: Agregar Scoop al PATH
set "SCOOP=%USERPROFILE%\scoop"
set "PATH=%SCOOP%\shims;%SCOOP%\apps\python311\current;%SCOOP%\apps\python311\current\Scripts;%SCOOP%\apps\nodejs-lts\current;%SCOOP%\apps\git\current\cmd;%PATH%"

:: Verificar entorno virtual
if not exist "%~dp0backend\.venv\Scripts\activate.bat" (
    echo  [ERROR] No existe el entorno virtual Python.
    echo.
    echo  Ejecuta primero:
    echo    powershell -ExecutionPolicy Bypass -File installer\install_windows.ps1
    echo.
    pause
    exit /b 1
)

:: Verificar node_modules
if not exist "%~dp0frontend\node_modules" (
    echo  [AVISO] Ejecutando npm install...
    cd /d "%~dp0frontend"
    npm install
    if errorlevel 1 ( echo [ERROR] npm install fallo. & pause & exit /b 1 )
    cd /d "%~dp0"
)

echo  Backend:   http://localhost:8000
echo  Frontend:  http://localhost:5173
echo  API Docs:  http://localhost:8000/docs
echo.
echo  Cerrando esta ventana no detiene la app.
echo  Usa Ctrl+C en cada ventana para detener backend/frontend.
echo.

:: Iniciar backend
start "FaceLive Backend" cmd /k ""%~dp0_start_backend.bat""

:: Esperar 2 segundos
timeout /t 2 /nobreak > nul

:: Iniciar frontend
start "FaceLive Frontend" cmd /k ""%~dp0_start_frontend.bat""

:: Esperar 3 segundos
timeout /t 3 /nobreak > nul

:: Abrir navegador
start "" "http://localhost:5173"

echo  App iniciada. Revisa las ventanas abiertas.
echo.
pause > nul
