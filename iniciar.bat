@echo off
cd /d "%~dp0"
title FM27 Assistant - Launcher
color 0A

echo ========================================================
echo          FM27 ASSISTANT - TACTICAL & TRAINING AI
echo ========================================================
echo.
echo Diretorio atual: %CD%
echo.
echo [1/2] Iniciando Nucleo Python (Monitor de Memoria fm.exe)...
start "FM27-Core" /b python core/server.py

echo [2/2] Abrindo no Navegador e iniciando Vite...
timeout /t 2 /nobreak > nul
start http://localhost:5173
call npx.cmd vite --port 5173 --host

pause
