@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === CALCULAR DYNO: estima torque y HP del ultimo jalon grabado ===
echo.
rem Busca el CSV mas reciente en pc\logs
set "ULTIMO="
for /f "delims=" %%F in ('dir /b /a-d /o-d "pc\logs\xj_*.csv" 2^>nul') do (
    if not defined ULTIMO set "ULTIMO=pc\logs\%%F"
)
if not defined ULTIMO (
    echo No encontre ningun log en pc\logs. Graba primero con "8 JALON PARA DYNO".
    pause
    exit /b
)
echo Usando el log mas reciente: %ULTIMO%
echo.
.venv\Scripts\python tools\dyno.py "%ULTIMO%" --vel-min 40
echo.
echo Si el aceleron no se detecto bien, abre el CSV, mira entre que segundos fue,
echo y corre:  .venv\Scripts\python tools\dyno.py "%ULTIMO%" --inicio X --fin Y
echo.
pause
