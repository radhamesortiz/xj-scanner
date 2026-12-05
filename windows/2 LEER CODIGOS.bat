@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === LEER CODIGOS: Nano con xj_bridge ===
.venv\Scripts\python pc\xj_scan.py --cli auto --codes
echo.
echo Listo. Puedes cerrar esta ventana.
pause
