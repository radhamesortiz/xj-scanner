@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === ESCUCHA: Nano con xj_escucha. Ctrl+C para terminar (si pregunta, responde S) ===
.venv\Scripts\python tools\escucha.py
echo.
echo Listo. Puedes cerrar esta ventana.
pause
