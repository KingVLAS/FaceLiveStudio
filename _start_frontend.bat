@echo off
chcp 65001 > nul
title FaceLive Frontend
cd /d "%~dp0"

set "SCOOP=%USERPROFILE%\scoop"
set "PATH=%SCOOP%\shims;%SCOOP%\apps\nodejs-lts\current;%PATH%"

cd /d "%~dp0frontend"

echo.
echo  [Frontend] Iniciando Vite en http://localhost:5173
echo  [Frontend] Presiona Ctrl+C para detener
echo.

npm run dev
