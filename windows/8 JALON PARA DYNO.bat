@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === JALON PARA DYNO: graba RPM, velocidad, TPS, MAP, O2 e inyector ===
echo.
echo Como hacerlo:
echo   - Carretera PLANA y recta, sin viento fuerte, con cuidado.
echo   - La marcha la eliges por SEGURIDAD (el dyno da la misma curva en cualquiera):
echo       3ra -> llegas al pico a ~145 km/h (recomendada)
echo       2da -> no pasas de ~115 km/h (haz 2-3 jalones, son mas cortos)
echo   - A FONDO desde ~2000 rpm hasta ~5000 sin soltar.
echo   - Inicia la grabacion ANTES del jalon y detenla despues (Ctrl+C o Detener).
echo.
echo Graba O2 (a fondo deberia irse rico = alto) e inyector (0x10, pulso probable)
echo para ver la mezcla bajo carga. El archivo queda en pc\logs\. Luego "9 CALCULAR DYNO".
echo.
.venv\Scripts\python pc\xj_tablero.py --auto --grabar --solo=11,41,07,0B,02,10
echo.
echo Listo. Puedes cerrar esta ventana.
pause
