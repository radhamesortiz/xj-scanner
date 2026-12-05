@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === ACELERONES: RPM, los dos O2, TPS, pulso y MAP. Conecta, inicia y GRABA solo ===
.venv\Scripts\python pc\xj_tablero.py --auto --grabar --solo=11,02,2F,07,10,0B
echo.
echo Listo. Puedes cerrar esta ventana.
pause
