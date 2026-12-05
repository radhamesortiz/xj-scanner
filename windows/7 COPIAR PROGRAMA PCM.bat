@echo off
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
echo === COPIAR EL PROGRAMA DE LA COMPUTADORA: solo lee, no escribe nada en el PCM ===
echo Llave en ON, motor APAGADO. Tarda unos 20 minutos. No toques nada mientras trabaja.
echo Si se corta, vuelve a darle doble clic: sigue donde quedo.
echo Las lineas DIFFERENT del principio son normales: comparan con el programa del Jeep.
.venv\Scripts\python tools\romcheck.py --dump
echo.
echo El archivo queda en la carpeta data. Haz copias de ese archivo en otro lado.
echo.
echo Listo. Puedes cerrar esta ventana.
pause
