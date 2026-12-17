@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === JALON PARA DYNO: graba RPM, velocidad, TPS y MAP ===
echo.
echo Como hacerlo:
echo   - Carretera PLANA y recta, sin viento fuerte, con cuidado.
echo   - 4ta marcha (1:1). Desde ~40 mph, acelera A FONDO hasta ~5000 rpm sin soltar.
echo   - Inicia la grabacion ANTES del jalon y detenla despues.
echo.
echo Cuando conecte, dale a Grabar, haz el jalon, y Detener.
echo El archivo queda en pc\logs\. Luego corre "9 CALCULAR DYNO".
echo.
.venv\Scripts\python pc\xj_tablero.py --auto --grabar --solo=11,41,07,0B
echo.
echo Listo. Puedes cerrar esta ventana.
pause
