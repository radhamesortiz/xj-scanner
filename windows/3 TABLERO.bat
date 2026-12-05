@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === TABLERO EN VIVO: busca el Nano BRIDGE, conecta e inicia los datos solo ===
.venv\Scripts\python pc\xj_tablero.py --auto
echo.
echo Listo. Puedes cerrar esta ventana.
pause
