@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === COMPARAR LOS DOS ULTIMOS JALONES (p.ej. 3ra vs 4ta) ===
echo.
echo Primero graba los DOS jalones con "8 JALON PARA DYNO" (uno en 3ra y otro
echo en 4ta), y despues corre esto. Toma los dos CSV mas recientes y los compara.
echo Si las curvas se parecen, el dyno es confiable (la marcha no cambia la potencia).
echo.
rem Los dos CSV mas recientes en pc\logs
set "ULTIMO="
set "PENULTIMO="
for /f "delims=" %%F in ('dir /b /a-d /o-d "pc\logs\xj_*.csv" 2^>nul') do (
    if not defined ULTIMO (
        set "ULTIMO=pc\logs\%%F"
    ) else if not defined PENULTIMO (
        set "PENULTIMO=pc\logs\%%F"
    )
)
if not defined PENULTIMO (
    echo Necesito al menos DOS logs en pc\logs. Graba otro jalon con "8 JALON PARA DYNO".
    pause
    exit /b
)
echo Mas reciente (A): %ULTIMO%
echo Anterior   (B): %PENULTIMO%
echo.
.venv\Scripts\python tools\dyno.py "%ULTIMO%" --vs "%PENULTIMO%"
echo.
echo Si un jalon no se detecto bien, puedes correr cada uno aparte con "9 CALCULAR DYNO"
echo o a mano con  --inicio X --fin Y
echo.
pause
