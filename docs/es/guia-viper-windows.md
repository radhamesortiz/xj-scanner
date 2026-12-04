# Guía en español: escáner del Viper '94 con la Dell (Windows 10)

Paso a paso para dejar la Dell lista, cargar el Nano, cablear el adaptador y hacer la primera lectura del Viper. Todo lo de leer es seguro. Lo que **no** es solo leer (borrar códigos, reiniciar el ajuste aprendido, pruebas de actuadores, fijar el ralentí) se hace solo después de hablarlo.

Notas del manual y del carro: [viper-1994-hallazgos.md](viper-1994-hallazgos.md).

---

## Parte 1: preparar la Dell (con internet, una sola vez)

### 1.1 Python
1. Baja **Python 3.12 para Windows (64-bit)** de python.org → Downloads.
2. Al instalar, **marca la casilla "Add python.exe to PATH"** en la primera pantalla, y después "Install Now".
3. Para comprobar: abre **PowerShell** (menú Inicio → escribe "PowerShell") y escribe `py --version`. Debe responder `Python 3.12.x`.

### 1.2 Arduino IDE
1. Baja **Arduino IDE 2** de arduino.cc/en/software → Windows.
2. Instálalo con las opciones por defecto. Si Windows pregunta por instalar controladores, di que sí.

### 1.3 Driver CH340 (para que Windows reconozca el Nano)
1. Conecta el Nano a la Dell con el cable USB. La luz del Nano debe encender.
2. Abre el **Administrador de dispositivos** (clic derecho en el botón Inicio). En **"Puertos (COM y LPT)"** debe salir **"USB-SERIAL CH340 (COMx)"**. Anota el número COM.
3. Si no aparece, o sale con un signo de advertencia amarillo, instala el driver CH340 del fabricante (WCH, archivo "CH341SER.EXE") y vuelve a conectar el Nano.
4. Si no aparece nada de nada, prueba otro cable: algunos cables USB solo cargan y no pasan datos.

### 1.4 Bajar el programa del escáner
1. Entra a **github.com/radhamesortiz/xj-scanner** → botón verde **"Code"** → **"Download ZIP"**.
2. Descomprime el ZIP en una carpeta fácil, por ejemplo `C:\xj-scanner`. Dentro deben verse las carpetas `pc`, `arduino`, `docs` y `tools`.

### 1.5 Instalar lo que usa el programa
En PowerShell:
```
cd C:\xj-scanner
py -m venv .venv
.venv\Scripts\pip install -r pc\requirements.txt
```

### 1.6 Prueba DEMO (sin el Nano ni el carro)
```
.venv\Scripts\python pc\xj_scan.py --cli DEMO --seconds 5
```
Debe decir **"PCM is talking"**, mostrar dos códigos de falla inventados y filas de valores en vivo. Es un Jeep simulado. Si esto funciona, la laptop está lista. Si algo falla después, ya sabemos que no es la laptop.

Para ver la ventana gráfica en vez del texto: `.venv\Scripts\python pc\xj_scan.py`

---

## Parte 2: cargar el programa al Nano
1. Abre Arduino IDE → **File → Open** → `C:\xj-scanner\arduino\xj_bridge\xj_bridge.ino`.
2. **Tools → Board → Arduino AVR Boards → Arduino Nano**.
3. **Tools → Processor → ATmega328P (Old Bootloader)**.
4. **Tools → Port → COMx** (el número que anotaste).
5. Botón de **flecha →** (Upload). Debe terminar con "Done uploading".
   - Si da error **"not in sync"**, cambia el Processor a **ATmega328P** (sin "Old Bootloader") y vuelve a subir.
6. **Cierra el Arduino IDE** antes de usar el escáner, porque si no tiene el puerto ocupado.

Comprobación con el Nano conectado y **sin nada cableado**:
```
.venv\Scripts\python pc\xj_scan.py --cli auto --codes
```
Debe decir `Bridge found: XJBRIDGE 1.0`, reportar la línea en "HIGH" y terminar con un error de **"no echo"**. **Eso es correcto**: el Nano funciona y todavía no hay nada conectado.

---

## Parte 3: cableado con el adaptador MOTOKU

### Colores del adaptador (lo que se espera; HAY QUE CONFIRMARLO MIDIENDO)
| Cable del adaptador | Se espera que sea | Va al Nano |
|---|---|---|
| **Negro** | tierra (Z12) | **GND** |
| **Rojo** | recepción del módulo, ≈5 V con llave ON (D17) | **D11** |
| **Café** | transmisión del módulo, ≈0 V con llave ON (D16) | **D10** |
| **Naranja** | **12 V con llave ON (A21)** | ⚠️ **NADA, NUNCA** |
| Amarillo | vacío | nada |
| Verde | sobrante, sin conexión | nada |

**Sin resistencias.** Es la configuración que funcionó en el Jeep. El Nano se alimenta solo por el USB de la laptop, nunca del carro.

### 3.1 Medir antes de conectar (el paso que protege el Nano)
1. Puntas del adaptador separadas, cada una tapada con cinta.
2. **Llave OFF.** Conecta el adaptador al conector negro de diagnóstico del Viper.
3. Multímetro en **continuidad**: punta negra al **negativo de la batería**, la roja en cada cable. Anota cuál pita.
4. Multímetro en **voltaje DC (20 V)**, punta negra al negativo de la batería. **Llave ON, sin arrancar.** Mide cada cable y anota.
5. En los cables que den ≈0 V, apaga la llave, deja la punta puesta y **vuelve a poner ON mirando el multímetro**: anota si salta a 12 V por un instante.

| Cable | Pita a tierra (OFF) | Voltaje (ON) | ¿Saltó al girar la llave? |
|---|---|---|---|
| Negro | | | |
| Rojo | | | |
| Café | | | |
| Naranja | | | |
| Amarillo | | | |

**Lo esperado:** negro 0 V y pita; rojo ≈5 V; café ≈0 V, no pita y no salta; naranja 12 V; amarillo nada.
**Si no coincide, PARA y lo revisamos antes de conectar nada.**

### 3.2 Conectar
1. **Llave OFF.**
2. En la protoboard: Nano montado, un jumper de **GND**, uno de **D11** y uno de **D10** a filas libres.
3. Conecta primero el **negro → fila de GND**, después el **rojo → fila de D11**, al final el **café → fila de D10**.
4. El **naranja queda aislado**, fuera de la protoboard.
5. Llave **ON, motor apagado.**

---

## Parte 4: primera lectura
```
.venv\Scripts\python pc\xj_scan.py --cli auto --codes
```
**Bien:** `line idles LOW: looks right...`, después `PCM is talking. Battery 12.xx V`, y los códigos (o ninguno).

**Si el voltaje de batería sale bien (≈12–14 V), la computadora del Viper está respondiendo a través del módulo de ignición.** Es la prueba clave.

Si hay eco pero los valores no tienen sentido: agrega `--byte-order swap`.
Si no responde: guarda lo que salió en pantalla y sigue la guía de diagnóstico ([troubleshooting.md](../troubleshooting.md)).

### Lectura de referencia (el "antes")
Motor **caliente**, en neutro, sin aire acondicionado:
```
.venv\Scripts\python pc\xj_scan.py --cli auto --seconds 180
```
Graba 3 minutos en ralentí. El archivo queda en `C:\xj-scanner\pc\logs\xj_<fecha>.csv`.

Para grabar un recorrido, el mismo comando sin `--seconds`. Se detiene con **Ctrl + C**.

---

## Para grabar en marcha
- **Energía:** tapa cerrada → "No hacer nada"; suspensión → "Nunca"; desactivar la "suspensión selectiva de USB"; pausar las actualizaciones de Windows.
- **Alimentación:** la batería de la Dell está dañada, así que necesita el cargador de carro de 12 V.
- **Ubicación:** parada contra el espaldar del asiento, sujeta con el cinturón, sin tapar las rejillas.
- **Primero una prueba de 10 minutos** y revisar que el CSV tenga datos de principio a fin.
- No leas la pantalla manejando: que maneje otro o revisa parado.

---

## Tablero en español con gráficos
```
.venv\Scripts\python pc\xj_tablero.py
```
Cada parámetro va en una fila, con el valor actual en grande y un gráfico en vivo. El tiempo corre hacia la derecha y "ahora" queda en el borde derecho. Arriba se elige cuánto tiempo mostrar (30 s a 10 min), y con **Parámetros…** se eligen las filas. **● Grabar** guarda el mismo CSV en `pc\logs`. Para probarlo sin carro, elige **DEMO** como puerto.
