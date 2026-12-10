# Dodge Viper RT/10 1994: leer la computadora con este escáner

Lo que se aprendió conectando este escáner (hecho para el Jeep XJ) a un **Dodge Viper RT/10 de 1994**, en orden: el manual, el conector, la primera conexión, qué números contesta la computadora y qué se vio en el motor.

**Resultado principal: funciona.** La computadora del Viper contesta por el conector de diagnóstico negro del motor, a través del módulo de ignición (ICM), con los mismos comandos que el Jeep.

Todo lo medido viene de **un solo carro**. Mide el tuyo antes de conectar nada.

Versión en inglés: [docs/viper.md](../viper.md).

---

## 1. Lo que dice el manual (94 Dodge Viper Service Manual, sección 8W)

### Hay dos conectores de diagnóstico

**Conector NEGRO de 6 cavidades** (8W-38). El manual dice "right toe box"; en el carro de prueba está **en el compartimiento del motor, lado del pasajero**. La carcasa exterior puede verse azul; la cara es negra.

| Circuito | Color | Va a | Qué es |
|---|---|---|---|
| D17 | 20LG/BK (verde claro/negro) | ICM cav 26 | DATA LINK RECEIVE (SCI) |
| D16 | 20PK/BK (rosado/negro) | ICM cav 33 | DATA LINK TRANSMIT (SCI) |
| Z12 | 16BK/TN (negro/tostado) | tierra | tierra |
| A21 | 14DB (azul oscuro) | ignición START/RUN | **12 V con la llave en ON: PELIGRO** |

- D16 y D17 van trenzados. A la cavidad de 12 V llegan **dos** cables azules.
- El manual no numera las cavidades. Guíate por los colores, no por números.

**Conector AZUL** en el lado izquierdo del panel (8W-42): bus CCD (D1/D2) directo al PCM, tierra y 12 V (F30). Es otro protocolo; este escáner no lo usa.

### Diferencia con el Jeep
- En el Jeep la línea SCI va directo a la computadora. **En el Viper va al ICM**, y el ICM habla con el PCM por otro par (D20/D21/D37).
- En la práctica, **el PCM contesta igual** por el conector negro (ver la sección 3).
- El ICM no guarda códigos; los guarda el PCM, y los borra solo después de 51 arranques sin que se repita la falla (14-34).

### Otros datos útiles del manual
- **Códigos con la llave:** ON-OFF-ON-OFF-ON en menos de 5 s y contar los destellos del check engine; 55 = fin.
- **Presión de gasolina:** regulador dentro del tanque; ≈55 psi (379 kPa) regulada.
- **Lazo cerrado en ralentí** (sección 14): con el acelerador cerrado, después de **134 s** del arranque y con más de **140 °F**, la computadora alterna **14 s en lazo cerrado y 11 s en abierto**, una y otra vez.
- **Sensores de temperatura:** el de la computadora va en la cruceta de agua detrás del múltiple de admisión y también controla los abanicos; el "sending unit" del tablero (cable violeta/amarillo) solo mueve la aguja.
- **O2:** uno por múltiple, con calentador. Señal izquierda K41 (18BK/DG) a la cavidad **41** del PCM; derecha K241 (18LG/RD) a la cavidad **23**. Los dos cables blancos son el calentador (5–7 Ω).
- **Lista de la DRB "State Display Sensors"** (14-36): MAP Volts, Baro, MAP, TPS, Min TPS, Add Adap-L+/R+, Mult Adap-L+/R+ (L/R = Lean/Rich, no izquierdo/derecho), O2L, O2R, Inj Width, Cool, Intake, Volt Sense, IAC, RPM, Target RPM, Total Advance, Car Speed, Theft.
- **Códigos que aparecieron en el carro de prueba:** 22 = sensor de temperatura con voltaje alto/bajo; 35 = circuitos del relé del abanico; 51/52 = O2 pegado en pobre/rico, ajuste aditivo en el límite.

---

## 2. Adaptador y medición antes de conectar

Se usó un adaptador comercial **Chrysler 6 pines → OBD2**, cortado del lado OBD2. Con el adaptador puesto y la **llave en OFF**, continuidad de cada cable del adaptador al cable del carro, con puntas back probe por detrás del conector:

| Cable del adaptador | Cable del carro | Va al Nano |
|---|---|---|
| Negro | negro/tostado (Z12, tierra) | **GND** |
| Rojo | verde claro/negro (D17) | **D11** |
| Café | rosado/negro (D16) | **D10** |
| **Naranja** | **azul (A21, 12 V)** | ⚠️ **nada, tapado** |
| Amarillo | ninguno | nada |

Los colores del adaptador dependen de la marca: **mide el tuyo**.

**Voltajes por detrás del conector, llave ON, motor apagado:** azul 11.9 V; rosado 0 V (sin saltar al girar la llave); negro 0 V; verde 5 V. Igual que el Jeep. Sin resistencias.

---

## 3. Primera conexión

Con `xj_bridge` en el Nano y "2 LEER CODIGOS" (o `xj_scan.py --cli auto --codes`):

```
PCM transmit line idle check: IDLE HIGH% 0  ->  line idles LOW: looks right for OBD1 with the key ON
PCM is talking. Battery 12.25 V, byte order: normal
Fault codes: 10 5D 5C 1F FE E6  checksum OK
```

- Lógica invertida (OBD1), orden de bytes normal.
- El código `1F` (temperatura del motor, voltaje alto) era porque el sensor estaba desconectado en ese momento; desapareció al conectarlo.

---

## 4. Qué números contesta la computadora del Viper

Barrido de todos los números (`tools/pid_sweep.py`, llave ON): **contestan 31, todos entre 01 y 5F**; del 60 al FF no contesta ninguno.

Para nombrarlos se comparó con un escáner comercial (AutoXray EZLink) en el mismo carro. **El AutoXray muestra sus 30 pantallas en el orden ascendente de los números SCI**, así que el orden basta para identificarlos:

| AutoXray | Pantalla | Número SCI | Seguridad |
|---|---|---|---|
| 01 | O2 Bank1 | `02` | confirmado |
| 02 / 03 | Coolant Temp / Sensor | `05` / `06` | confirmado |
| 04 / 05 | Throttle / Min Throttle | `07` / `08` | confirmado |
| 06 | Battery | `0A` | confirmado (multímetro) |
| 07 | MAP | `0B` | confirmado |
| 08 | AIS (IAC) | `0C` | confirmado |
| 09 | Adapt Fuel #1 | `0D` | por el orden |
| 10 | Adapt Factor #1 | `0E` | por el orden |
| 11 | Baro | `0F` | confirmado |
| 12 | Engine Speed | `11` | confirmado |
| 13–15 | F1/F2/F3 Start Count | `13`, `1E`, `1F` | por el orden |
| 16 | Module Advance | `15` | confirmado |
| 17 / 18 | Charge Temp / Sensor | `1B` / `1C` | confirmado |
| 19 | O2 Bank2 | `2F` | confirmado (se mueve como O2, responde al acelerar) |
| 20 | Adapt Factor #2 | `31` | por el orden |
| 21 | Adapt Fuel #2 | `36` | por el orden |
| 22 / 23 | MAP Sensor V / Vehicle Speed | `40` / `41` | confirmado |
| 24 | O2 Bank1 estado | `42` | confirmado |
| 25 | Vacuum | `45` | confirmado |
| 26 | Throttle Open % | `46` | por el orden |
| 27 | Total Advance | `47` | por el orden |
| 28 | O2 Bank2 estado | `48` | confirmado (mismo comportamiento que `42`) |
| 29 | Injector PW #1 (ms) | `10` | confirmado como pulso del inyector (sube al acelerar); falta la escala crudo → ms |
| 30 | Fuel Sensor (V) | `22` | por el orden; 0 en el AutoXray y en el escáner; escala sin confirmar |
| — | no sale en el AutoXray | `27` | en el Jeep, antirrobo; solo leído con motor apagado (0), falta verlo con el motor encendido |

- Las escalas del Jeep sirven para O2, temperaturas, TPS, MAP, baro, batería, RPM e IAC.
- **Faltan las escalas** de `0D`, `0E`, `31`, `36`, `10` (a ms), `22` y `46`: se muestran en crudo hasta confirmarlas en carretera. Para sacarlas hace falta el AutoXray y el escáner **en el mismo momento**.
- Los nombres del tablero salen de [`pc/viper_params.py`](../../pc/viper_params.py): para cambiar un nombre, se edita solo ese archivo.

### La lectura del O2 está comprobada
Con el multímetro por detrás del conector del PCM (cavidad 41, O2 izquierdo):

| Situación | Escáner | Multímetro |
|---|---|---|
| Llave ON, motor apagado | 0.55 V | ≈0.55 V |
| Ralentí caliente | 0.04 V | 0.064 V |

Truco: para saber que una punta back probe hace contacto, el valor debe **cambiar al girar la llave**. Si no cambia, no está tocando el metal.

---

## 5. Lo que se vio en el motor (carro de prueba)

El carro de prueba tiene una **calibración modificada del PCM**, hecha para inyectores más grandes, con los **inyectores originales** puestos. Los datos de abajo son de ese carro y no son lo normal de un Viper.

**Calentamiento en ralentí** (100 → 189 °F, 13 min):
- RPM 704–800 estable; IAC entre 0 y 2 pasos todo el tiempo; MAP 5.6 → 6.6 psi.
- **Los dos O2 entre 0.00 y 0.14 V (LEAN) todo el tiempo.**
- Cantidad de combustible (`10`) entre 22 y 25, sin reaccionar a los O2; `0D`, `0E`, `31`, `36` en 0.

**Acelerones** (2.2 lecturas/s): en cada uno, `10` salta de ~23 a 92–139 y **los dos O2 suben** (banco 1 hasta 0.96 V, banco 2 hasta 0.88 V); al soltar vuelven a ~0.04 V. **Los O2 funcionan; la mezcla en ralentí caliente es pobre de verdad** y la computadora no la corrige.

Pendiente: buscar fugas de vacío, ver si los ajustes aprendidos cambian después de manejar, y copiar el programa del PCM (`tools/romcheck.py --dump`, comando 15, solo lectura; sin probar todavía a través del ICM).

---

## 5b. Fotos del AutoXray EZLink: seis capturas completas

El AutoXray toma una foto de los 30 valores en un mismo instante y luego los muestra uno por uno en pantallas numeradas. Todas las fotos son del 2026-07-17, entre las 6:01 pm (foto del tacómetro, antes de C1) y las 6:24 pm (foto del tablero, antes de C6): casi cinco meses antes de cambiar el termostato, los dos sensores de temperatura y los O2. La batería se cambió en mayo, antes de estas fotos, y no se ha vuelto a cambiar. Se fotografiaron las 30 pantallas en seis momentos distintos, poniendo una foto del motor o del tablero entre una captura y otra como corte. Para revisar que cada captura sea de un solo instante se usa esta suma: **MAP + vacío = barómetro**. Cuadró en todas, menos en la parte final de la 6.

| # | Pantalla | C1 frío | C2 | C3 | C4 | C5 | C6 (01–08) | C6 (10–30) |
|---|---|---|---|---|---|---|---|---|
| 01 | O2 Bank 1 (V) | 0.09 | 0.62 | 0.17 | 0.05 | 0.07 | 0.03 | — |
| 02 | Coolant (°F) | 91.4 | 188.6 | 176.0 | 176.0 | 179.6 | 186.8 | — |
| 03 | Coolant Sensor (V) | 2.0 | 2.6 | 2.8 | 2.8 | 2.7 | 2.6 | — |
| 04 | TPS (V) | 0.8 | 0.8 | 0.8 | 0.8 | 0.9 | 1.0 | — |
| 05 | Min TPS (V) | 0.8 | 0.8 | 0.8 | 0.8 | 0.9 | 0.9 | — |
| 06 | Batería (V) | 14.2 | 14.9 | 14.4 | 14.5 | 14.3 | 14.2 | — |
| 07 | MAP (inHg) | 11.8 | 8.7 | 8.5 | 8.7 | 5.6 | 6.1 | — |
| 08 | AIS (pasos) | 2 | 0 | 2 | 0 | 9 | 25 | — |
| 09 | Adapt Fuel #1 (µs) | 0 | 0 | 0 | 0 | 0 | — | 0 |
| 10 | Adapt Factor #1 (%) | 0.0 | 5.8 | 6.4 | 6.4 | 2.8 | — | 2.4 |
| 11 | Barómetro (inHg) | 29.8 | 29.8 | 29.8 | 29.8 | 29.8 | — | 29.8 |
| 12 | RPM | 864 | 1248 | 1312 | 1280 | 2592 | — | ~3360 (1.er dígito tapado) |
| 13–15 | Arranques desde falla F1/F2/F3 | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | 0/—/0 | — | 0/0/0 |
| 16 | Module Advance (°) | 12.5 | 24.0 | 25.5 | 24.5 | 48.0 | — | 45.5 |
| 17 | Charge Temp (°F) | 91.4 | 89.6 | 96.8 | 98.6 | 100.4 | — | 100.4 |
| 18 | Charge Temp Sens (V) | 2.1 | 2.1 | 1.9 | 1.8 | 1.7 | — | 1.8 |
| 19 | O2 Bank 2 (V) | 0.09 | 0.13 | 0.29 | 0.05 | 0.70 | — | 0.03 |
| 20 | Adapt Factor #2 (%) | 0.0 | 4.0 | 4.2 | 4.2 | 3.5 | — | 2.5 |
| 21 | Adapt Fuel #2 (µs) | 0 | 0 | 0 | 0 | 0 | — | 0 |
| 22 | MAP Sensor (V) | 1.8 | 1.3 | 1.3 | 1.3 | 0.9 | — | 0.7 o 1.7 (tapado) |
| 23 | Velocidad (MPH) | 0 | 0 | 0 | 0 | 0 | — | 0 |
| 24 | O2 Bank 1 | Lean | Lean | Rich | Lean | Lean | — | Lean |
| 25 | Vacío (inHg) | 17.9 | 21.1 | 21.5 | 21.2 | 24.2 | — | 25.0 |
| 26 | Throttle Open (% WOT) | 0 | 0 | 0 | 0 | 1 | — | 3 |
| 27 | Total Advance (°) | 10.0 | 24.5 | 26.0 | 26.0 | 48.0 | — | 46.5 |
| 28 | O2 Bank 2 | Lean | Lean | Rich | Lean | Lean | — | Lean |
| 29 | Injector PW #1 (ms) | 2.6 | 1.9 | 1.8 | 1.9 | 1.6 | — | 1.6 |
| 30 | Fuel Sensor (V) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | — | 0.00 |

Comprobación MAP + vacío: C1 29.7, C2 29.8, C3 30.0, C4 29.9, C5 29.8. En C6 da 6.1 + 25.0 = 31.1, así que lo más probable es que las pantallas 01–08 y 10–30 de ese corte vengan de dos capturas seguidas (la pantalla 09 dio 0 µs, como en todas). Por eso no se mezclan.

Horas: C1 (91 °F) a las 6:02 pm y C2 (188.6 °F) a las 6:12 pm, así que **la temperatura subió unos 97 °F en 10 min**. El 2026-12-05, con el termostato nuevo, subió de 100 a 189 °F en 14 min de ralentí. Un termostato abierto normalmente alarga el calentamiento, así que esto no cuadra del todo; según el dueño se explica por el calor y el sol de julio (parqueo techado pero al aire libre, frente al taller bajo techo del 2026-12-05). Las bajadas de 188.6 a 176 °F y la vuelta a 187 °F son el abanico, que según el dueño entra justo en ~190 °F.

### Lo que muestran (observado, sin confirmar)

1. **Las pantallas 24 y 28 (Rich/Lean) no siguen el voltaje del O2.** En C2 el banco 1 marcaba 0.62 V y la pantalla decía Lean. En C3 el banco 1 marcaba 0.17 V y decía Rich. En C5 el banco 2 marcaba 0.70 V y decía Lean. Parece un estado interno del PCM, quizás hacia dónde corrige. Los PIDs 42 y 48 siguen como "estado" en el tablero, sin interpretarlos.
2. **Cuando se tomaron estas fotos, el PCM sí corregía la mezcla.** Adapt Factor #1 iba de 2.4 a 6.4 % y el #2 de 2.5 a 4.2 %, y bajan a RPM altas. En nuestras grabaciones del 2026-12-05 los candidatos 0E y 31 marcaron 0 todo el tiempo. La batería no explica la diferencia (se cambió en mayo, antes de las fotos). Lo que sí se ve en las fotos: en C1 (frío, 6:02 pm) los dos marcaban 0.0 % y diez minutos después, ya caliente (C2), +5.8 / +4.0 %. Un valor aprendido y guardado no pasa de 0 a 5.8 % en diez minutos; esto se porta como la **corrección activa del lazo cerrado**, que vale 0 mientras la computadora está en lazo abierto (motor frío). Si 0E y 31 son esas pantallas, que el 2026-12-05 se quedaran en 0 durante todo el ralentí caliente indicaría que ese día la computadora **no entró en lazo cerrado**. La otra posibilidad es que 0E y 31 no sean esas pantallas (se asignaron solo por el orden). Se comprobará grabando.
3. **El ralentí caliente de estas fotos era de 1248–1312 rpm**, frente a 704–800 en nuestra grabación después de cambiar termostato y sensores.
4. **Pulso del inyector (pantalla 29) contra nuestro PID 10, solo como estimado.** AutoXray: 1.8–1.9 ms en ralentí caliente. Nuestro crudo en ralentí caliente: 22–25. Eso da unos **0.08 ms por unidad**, y con esa escala los 92–139 de los acelerones serían 7–11 ms. Las condiciones no son idénticas (otra fecha, otros sensores y otras RPM), así que **el tablero sigue mostrando el número crudo** hasta confirmarlo en la prueba de carretera.
5. **Comparación con la grabación del 2026-12-05 (ralentí caliente, ≥160 °F, 446 lecturas):** 742 rpm de promedio, IAC 1 paso, MAP 6.46 psi (≈13.2 inHg absolutos, unos 16.6 de vacío), avance 9° de promedio, pulso crudo 22–26. En julio, en ralentí caliente: 1248–1312 rpm, IAC 0, MAP ≈8.6 inHg (21 de vacío), avance 24–25.5°. En diciembre, el pulso no muestra el patrón de 14 s en lazo cerrado y 11 s en abierto que describe el manual, y 0E y 31 se quedan en 0. En las dos fechas el IAC está en su mínimo en ralentí caliente.
6. **C5 (2592 rpm) y C6 (~3360 rpm): el dueño aceleró a propósito y mantuvo las RPM fijas, con el carro parado.** Sin carga, el motor necesita poco aire para sostener esas RPM: el acelerador marca solo 1–3 %, el vacío es alto (24–25 inHg), el avance sube a 45–48° y el pulso es de 1.6 ms. Es lo esperable sin carga; no sirve para ver la mezcla con el acelerador abierto.
7. Fuel Sensor (pantalla 30) siempre marcó 0.00 V, Adapt Fuel #1 y #2 siempre 0 µs, y la velocidad siempre 0 (el carro estaba parado).

## 6. Herramientas agregadas para el Viper

| Qué | Para qué |
|---|---|
| [`pc/viper_params.py`](../../pc/viper_params.py) | Los 31 números del Viper con nombre en español |
| [`pc/xj_tablero.py`](../../pc/xj_tablero.py) | Tablero en vivo con gráficos. `--auto` conecta e inicia solo; `--grabar` graba; `--solo=11,02,2F` muestra solo esos números (más lecturas por segundo) |
| [`arduino/xj_escucha`](../../arduino/xj_escucha/xj_escucha.ino) + [`tools/escucha.py`](../../tools/escucha.py) | Un segundo Nano que **solo escucha** la línea mientras otro escáner (AutoXray, DRB) habla con la computadora, para ver qué números pide y qué le contestan |
| [`windows/`](../../windows/) | Archivos de un clic para Windows (leer códigos, tablero, grabar, barrido, acelerones, copiar el programa). Solo leen |

Guía paso a paso para Windows: [guia-viper-windows.md](guia-viper-windows.md).
