# Dodge Viper 1994: hallazgos del manual de servicio (sección 8W)

Fuente: manual de servicio Dodge Viper 1994 (PDF). Las páginas son las del PDF.
Lo que dicen los diagramas, más lo que el dueño verificó en el carro. Las mediciones con el escáner todavía están pendientes.

## Hay DOS conectores de diagnóstico

### 1. Conector "Data Link", NEGRO, de 6 cavidades (PDF p.349, SR 7 / 8W-38)
El manual dice "right toe box". **En el carro está en el compartimiento del motor, del lado del pasajero, por fuera del toe box.**

| Circuito | Color | Va a | Qué es |
|---|---|---|---|
| D17 | 20LG/BK | Viper Ignition Controller (ICM), cav 26 | DATA LINK RECEIVE (SCI) |
| D16 | 20PK/BK | ICM, cav 33 | DATA LINK TRANSMIT (SCI) |
| Z12 | 16BK/TN | Tierra de diagnóstico | Tierra |
| A21 | 14DB | Ignición START/RUN | **12 V con la llave en ON: PELIGRO** |

- D16 y D17 van trenzados (twisted pair).
- El manual **no numera** las cavidades de este conector.
- El dueño verificó en el carro que el conector y los colores coinciden exactamente con el manual.

### 2. Conector "Data Link", AZUL, en el lado izquierdo del panel de instrumentos (PDF p.353, SR 11 / 8W-42)
| Circuito | Color | Va a | Qué es |
|---|---|---|---|
| D1 | 20VT/BR | PCM cav 26 | BUS CCD (+) |
| D2 | 20WT/BK | PCM cav 46 | BUS CCD (−) |
| Z2 | 18BK/LG | Tierra | Tierra |
| F30 | 16RD | Alimentación (fusible) | **12 V: PELIGRO** |

## Diferencia importante con el Jeep XJ
- En el Jeep, la línea SCI del conector va **directo a la computadora SBEC**.
- En el Viper '94, la línea SCI del conector negro va al **Viper Ignition Controller (ICM)**, no al PCM. El ICM y el PCM se hablan por otro par:
  - D20 20LG: ICM cav 22, SERIAL COMM TRANSMIT
  - D21 20PK: ICM cav 31, SERIAL COMM RECEIVE; PCM cav 25
  - D37: ICM cav 15, SERIAL COMMON
- El PCM sí sale directo al conector azul, pero por **bus CCD**, que es otro protocolo.
- Según el manual, el conector de diagnóstico conecta la herramienta DRB con el PCM y con el ICM. No explica si el ICM retransmite los pedidos al PCM.
- Manual p.14-34: el ICM **no guarda códigos de falla**; solo el PCM.

**Pendiente:** confirmar si al hablarle por SCI al conector negro responde el PCM con los mismos comandos que el Jeep. La prueba es que el voltaje de batería salga bien en la primera lectura.

## Leer códigos sin escáner (manual p.14-34)
Girar la llave ON-OFF-ON-OFF-ON en menos de 5 segundos y contar los destellos del check engine. Una pausa corta separa los dos dígitos de un código y una pausa larga separa un código del siguiente. El 55 significa fin.

## Presión de gasolina (manual sección 14)
El regulador va dentro del tanque, en el módulo de la bomba. Presión regulada ≈379 kPa (55 psi). El riel tiene puerto de prueba.

## Pinout del ICM (PDF p.394, SR 52 / 8W-83), conector negro de 34 vías
- 5, 8: Z12 power ground
- 15: D37 serial common
- 22: D20 serial comm transmit
- 26: D17 data link receive
- 30: K7 salida de 8 V
- 31: D21 serial comm receive
- 32: A21 ignición START/RUN (12 V)
- 33: D16 data link transmit
- 34: Z11 signal ground

## Comparación con el conector del Jeep ([connector.md](../connector.md))
| Función | Jeep XJ '94 (medido) | Viper '94 (manual) | Nano |
|---|---|---|---|
| Recepción del módulo, ≈5 V con llave ON | cav 3, verde | D17, verde claro/negro | D11 |
| Transmisión del módulo, ≈0 V con llave ON | cav 4, rosado | D16, rosado/negro | D10 |
| Tierra | cav 2, negro/blanco | Z12, negro/tostado | GND |
| 12 V conmutado: NUNCA | cav 6, negro/blanco | A21, azul oscuro | nada |

## Adaptador MOTOKU, Chrysler 6 pines → OBD2 (cortado)

### Mapa medido con continuidad
Mirando el adaptador de frente, con las palas hacia uno y la pestaña arriba, encima del 1:

```
  [pestaña]
 1 negro    3 café    5 naranja
 2 (nada)   4 rojo    6 amarillo
```

El verde sobra: no está conectado a ninguna pala. Amarillo y naranja no están unidos entre sí.

### Equivalencia con la numeración del repo / video
El repo numera mirando el conector del carro (hembra), así que las filas quedan intercambiadas: nuestra posición 2 es su 1.

| Adaptador | Cable | # del repo | En el Jeep era | Se espera en el Viper |
|---|---|---|---|---|
| 1 | negro | 2 | tierra | tierra → GND |
| 2 | (sin cable) | 1 | vacía | — |
| 3 | café | 4 | transmisión del PCM, ≈0 V | → D10 |
| 4 | rojo | 3 | recepción del PCM, ≈5 V | → D11 |
| 5 | naranja | 6 | **12 V** | **nunca** |
| 6 | amarillo | 5 | vacía | — |

**Es lo que se espera, no lo medido.** Antes de conectar nada hay que confirmarlo con voltaje en el carro, con la llave en ON.

## Estado del carro (según el dueño)
- Con el motor caliente, el ralentí oscila entre 900 y 1200 RPM y hay olor a gasolina. En frío no pasa. Sin códigos de falla.
- PCM programado por Dan Cragin (DC Performance) para inyectores de GTS (Gen 2) de 270 cc y headers. Ninguno de los dos está instalado. No hay copia del programa original.
- Con los inyectores de 270 cc instalados, el carro quemó negro y mojó las bujías en unos 10 minutos. Se volvió a los originales. Lleva unas 1000 millas así.
- Presión de gasolina medida: 55 psi (dentro de lo que pide el manual).

### Primera lectura a hacer
Con los inyectores originales y el motor caliente: grabar 2–3 minutos en ralentí. Lo importante: RPM, pasos del IAC, TPS, temperatura del motor, MAP, los dos O2 y el ajuste de combustible (corto y largo). Después, una vuelta corta grabando, como referencia del "antes".
