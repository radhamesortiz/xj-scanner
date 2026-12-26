@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === VER RECORRIDO: reproduce el ultimo recorrido como si miraras el tablero ===
echo.
rem Busca el CSV mas reciente en pc\logs
set "ULTIMO="
for /f "delims=" %%F in ('dir /b /a-d /o-d "pc\logs\xj_*.csv" 2^>nul') do (
    if not defined ULTIMO set "ULTIMO=pc\logs\%%F"
)
if not defined ULTIMO (
    echo No encontre ningun log en pc\logs. Graba primero con "4 GRABAR RECORRIDO".
    pause
    exit /b
)
echo Abriendo: %ULTIMO%
.venv\Scripts\python tools\ver_recorrido.py "%ULTIMO%"
echo.
echo Se abrio en el navegador. Play/pausa, velocidad, la barra para moverte,
echo y "jalon" para saltar a los acelerones.
echo.
echo Para ver otro log: arrastra su .csv sobre este comando, o corre:
echo   .venv\Scripts\python tools\ver_recorrido.py pc\logs\xj_FECHA.csv
echo.
pause
