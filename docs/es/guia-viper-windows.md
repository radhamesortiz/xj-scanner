# Guía en español: escáner del Viper '94 con una laptop Windows 10

Paso a paso para dejar la laptop lista, cargar el Nano, cablear el adaptador y hacer la primera lectura del Viper. Todo lo de leer es seguro. Lo que **no** es solo leer (borrar códigos, reiniciar el ajuste aprendido, pruebas de actuadores, fijar el ralentí) se hace solo después de hablarlo.

Notas del manual y del carro: [viper-1994-hallazgos.md](viper-1994-hallazgos.md).

---

## Parte 1: preparar la laptop (con internet, una sola vez)

### 1.1 Python
1. Baja **Python 3.12 para Windows (64-bit)** de python.org → Downloads.
2. Al instalar, **marca la casilla "Add python.exe to PATH"** en la primera pantalla, y después "Install Now".
3. Para comprobar: abre **PowerShell** (menú Inicio → escribe "PowerShell") y escribe `py --version`. Debe responder `Python 3.12.x`.

### 1.2 Arduino IDE
1. Baja **Arduino IDE 2** de arduino.cc/en/software → Windows.
2. Instálalo con las opciones por defecto. Si Windows pregunta por instalar controladores, di que sí.

### 1.3 Driver CH340 (para que Windows reconozca el Nano)
1. Conecta el Nano a la laptop con el cable USB. La luz del Nano debe encender.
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

## Parte 5: escuchar al AutoXray para saber qué número es cada valor

La idea: mientras el AutoXray le pide los valores a la computadora, el Nano **solo escucha** la línea y anota qué número pidió y qué le contestaron. Con las 30 pantallas del AutoXray al lado, cada número queda identificado.

**Se hace después de la Parte 3.1 (medir los cables).** Esa medición confirma que la línea que vamos a escuchar está en ≈0 V.

### 5.1 Cargar el programa de escucha al Nano
1. Arduino IDE → **File → Open** → `C:\xj-scanner\arduino\xj_escucha\xj_escucha.ino`.
2. Board **Arduino Nano**, Processor **ATmega328P** o **ATmega328P (Old Bootloader)**, el que funcione con tu Nano, y su puerto **COMx**.
3. **Upload** → "Done uploading". **Cierra el Arduino IDE.**
4. Al terminar las pruebas de escucha, vuelve a cargar `xj_bridge.ino` para usar el escáner normal.

### 5.2 Conectar (solo dos cables, y por detrás del conector)
El AutoXray ocupa el conector, así que el Nano se conecta **por detrás**, con las puntas back probe en los cables del carro:

| Cable del carro (conector negro) | Qué es | Va al Nano |
|---|---|---|
| **Rosado/negro (D16)** | transmisión del módulo, ≈0 V con llave ON (es el mismo que el **café** del adaptador) | **D10** |
| **Negro/tostado (Z12)** | tierra | **GND** |
| Verde claro/negro (D17) | recepción del módulo | **nada** |
| Azul oscuro (A21) | **12 V** | ⚠️ **NADA, NUNCA** |

1. **Llave OFF.** AutoXray conectado al conector negro, como siempre.
2. Punta back probe por detrás en el **rosado/negro** y otra en el **negro/tostado**, sin tocar el azul oscuro.
3. Antes de unirlas al Nano, **mide con el multímetro**: la del rosado/negro, ≈0 V con la llave ON y sin saltos al girar la llave; la del negro/tostado, continuidad con el negativo de la batería.
4. Llave OFF. Rosado/negro → fila de **D10**, negro/tostado → fila de **GND**. **D11 queda vacío.**

### 5.3 Escuchar
Llave ON (o motor encendido, según la prueba). En PowerShell:
```
cd C:/xj-scanner
.venv/Scripts/python tools/escucha.py
```
- Debe decir `XJESCUCHA` y `IDLE HIGH%` cerca de 0 ("Línea en bajo en reposo: se ve bien").
- Ahora usa el AutoXray: toma la instantánea y recorre las 30 pantallas. En la laptop van saliendo líneas como `pedido 14 0A -> C6 = 198`.
- Cuando termines, **Ctrl + C**: imprime el resumen y el nombre del archivo `pc/logs/escucha_<fecha>.txt`.
- Guarda ese archivo junto con las fotos de las pantallas del otro escáner de esa misma instantánea, para comparar.

Si no sale ningún byte con el AutoXray hablando: prueba `tools/escucha.py --pullup`, y si sigue sin salir nada, `--normal`.

---

## Para grabar en marcha
- **Energía:** tapa cerrada → "No hacer nada"; suspensión → "Nunca"; desactivar la "suspensión selectiva de USB"; pausar las actualizaciones de Windows.
- **Alimentación:** la laptop bien cargada, o con un cargador de carro de 12 V para recorridos largos.
- **Cables:** para manejar, alarga los 3 cables con cable de red (CAT5/CAT6), cada señal trenzada con un hilo de tierra, soldado y con termoencogible, pasando por un pasacables del firewall lejos del escape. El Nano va en la cabina. Los jumpers de la protoboard se sueltan con la vibración.
- **Ubicación:** parada contra el espaldar del asiento, sujeta con el cinturón, sin tapar las rejillas.
- **Primero una prueba de 10 minutos** y revisar que el CSV tenga datos de principio a fin.
- No leas la pantalla manejando: que maneje otro o revisa parado.

---

## Atajos de un clic (Windows)

En la carpeta [`windows/`](../../windows/) hay archivos `.bat` que corren cada comando sin escribir nada. Todos solo leen:

| Archivo | Qué hace | Nano |
|---|---|---|
| 1 ESCUCHA AutoXray | escucha a otro escáner y guarda todo (Parte 5) | ESCUCHA |
| 2 LEER CODIGOS | códigos y voltaje de batería | BRIDGE |
| 3 TABLERO | tablero en vivo con los números del Viper; conecta e inicia solo | BRIDGE |
| 4 GRABAR RECORRIDO | tablero que además graba a CSV; se termina cerrando el tablero | BRIDGE |
| 5 BARRIDO DE NUMEROS | pregunta todos los números (01–FF) y guarda las respuestas | BRIDGE |
| 6 ACELERONES | tablero rápido (RPM, O2, TPS, combustible, MAP) que graba | BRIDGE |
| 7 COPIAR PROGRAMA PCM | copia los 32 KB del programa del PCM a `data/` (~20 min, llave ON, motor apagado) | BRIDGE |

- No hagas clic dentro de la ventana negra mientras trabaja: Windows pausa el programa (el título dice "Seleccionar"). Esc lo reanuda.
- Para terminar uno que sigue corriendo: Ctrl + C y responde S.
- Con dos Nanos (uno con `xj_bridge` y otro con `xj_escucha`), conecta **uno a la vez**.


## Estimar torque y HP (dyno virtual)

No sale del avance (el avance no mide potencia). Sale de la fisica: con el peso del carro y
que tan rapido acelera, se calcula la fuerza, y potencia = fuerza x velocidad. Es un ESTIMADO
(+-10-15%). El sensor de velocidad del Viper esta en el output shaft, asi que la velocidad
grabada es la real de la via sin importar la marcha.

Datos de fabrica usados (RT/10 '94): peso en vacio ~1577 kg; caja T56 2.66/1.78/1.30/1.00/0.74/0.50;
diferencial 3.07; goma trasera P335/35ZR17; ~400 hp y ~450-465 lb-ft de fabrica.

El jalon (con cuidado): carretera plana y recta, 4ta (1:1), desde ~40 mph a fondo hasta ~5000 rpm.
Graba con "8 JALON PARA DYNO" (RPM + velocidad + TPS + MAP). Luego "9 CALCULAR DYNO" saca la curva.
A mano: `.venv\Scripts\python tools\dyno.py pc\logs\xj_<fecha>.csv --vel-min 40`
(sin columna de velocidad, usa `--marcha 4`). Si el motor esta sano, cerca de ~400 hp.
