@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === GRABAR RECORRIDO: tablero del Viper que conecta, inicia y GRABA solo ===
echo Para terminar la grabacion, cierra la ventana del tablero.
.venv\Scripts\python pc\xj_tablero.py --auto --grabar
echo.
echo Listo. Puedes cerrar esta ventana.
pause
