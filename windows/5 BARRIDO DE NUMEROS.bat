@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === BARRIDO: pregunta todos los numeros. Solo lee. Nano con xj_bridge ===
for /f %%i in ('.venv\Scripts\python -c "import datetime;print(datetime.datetime.now().strftime('%%Y%%m%%d_%%H%%M%%S'))"') do set TS=%%i
echo Parte 1 de 2 (01-5F)...
.venv\Scripts\python tools\pid_sweep.py > pc\logs\barrido_%TS%_1.txt
type pc\logs\barrido_%TS%_1.txt
echo Parte 2 de 2 (60-FF)...
.venv\Scripts\python tools\pid_sweep.py 60 FF > pc\logs\barrido_%TS%_2.txt
type pc\logs\barrido_%TS%_2.txt
echo Guardado en pc\logs\barrido_%TS%_1.txt y _2.txt
echo.
echo Listo. Puedes cerrar esta ventana.
pause
