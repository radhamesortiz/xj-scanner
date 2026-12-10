# Dodge Viper RT/10 1994: reading the engine computer

What we learned hooking this scanner (built for the Jeep XJ) to a **1994 Dodge Viper RT/10**. Everything here was measured on **one car**: measure yours before connecting anything.

Spanish version with more detail: [docs/es/viper-1994-hallazgos.md](es/viper-1994-hallazgos.md).

## It works

The Viper's PCM answers on the **black 6-cavity diagnostic plug in the engine bay (passenger side)**, through the ignition control module (ICM), with **the same SCI commands as the Jeep**: inverted (OBD1) logic, normal byte order, no resistors.

```
PCM transmit line idle check: IDLE HIGH% 0  ->  line idles LOW: looks right for OBD1 with the key ON
PCM is talking. Battery 12.25 V, byte order: normal
```

## The plug (service manual 8W-38, confirmed on the car)

| Circuit | Wire color | What | Nano |
|---|---|---|---|
| Z12 | 16BK/TN (black/tan) | ground | **GND** |
| D17 | 20LG/BK (light green/black) | data link receive, ≈5 V key on | **D11** |
| D16 | 20PK/BK (pink/black) | data link transmit, ≈0 V key on | **D10** |
| A21 | 14DB (dark blue, two wires) | **12 V key on** | ⚠️ **never** |

- The manual does not number the cavities: go by wire color and a meter, not by pin numbers.
- Measured key on, engine off: A21 11.9 V; D16 0 V (no jump when the key turns); Z12 0 V; D17 5 V.
- In the Viper the SCI pair goes to the ICM, not the PCM. The PCM still answers.
- The blue connector under the left side of the dash is the CCD bus (a different protocol); not used here.

## What the PCM answers

A full sweep (`tools/pid_sweep.py`) gets answers from **31 IDs, all between 0x01 and 0x5F**; nothing above 0x5F.

A commercial AutoXray EZLink on the same car shows its 30 screens **in ascending SCI ID order**, which names them:

| AutoXray | Screen | SCI ID | |
|---|---|---|---|
| 01 | O2 Bank1 | `02` | confirmed |
| 02 / 03 | Coolant temp / sensor V | `05` / `06` | confirmed |
| 04 / 05 | TPS / min TPS | `07` / `08` | confirmed |
| 06 | Battery | `0A` | confirmed with a meter |
| 07 | MAP | `0B` | confirmed |
| 08 | AIS (IAC) | `0C` | confirmed |
| 09 / 10 | Adapt Fuel #1 / Adapt Factor #1 | `0D` / `0E` | by order |
| 11 | Baro | `0F` | confirmed |
| 12 | Engine speed | `11` | confirmed |
| 13–15 | F1/F2/F3 start count | `13`, `1E`, `1F` | by order |
| 16 | Module advance | `15` | confirmed |
| 17 / 18 | Charge (intake) temp / sensor V | `1B` / `1C` | confirmed |
| 19 | O2 Bank2 | `2F` | confirmed (switches like an O2, rises on throttle) |
| 20 / 21 | Adapt Factor #2 / Adapt Fuel #2 | `31` / `36` | by order |
| 22 / 23 | MAP sensor V / vehicle speed | `40` / `41` | confirmed |
| 24 | O2 Bank1 state | `42` | confirmed |
| 25 | Vacuum | `45` | confirmed |
| 26 / 27 | Throttle open % / total advance | `46` / `47` | by order |
| 28 | O2 Bank2 state | `48` | confirmed |
| 29 | Injector PW #1 (ms) | `10` | injector pulse (jumps on throttle); raw → ms scale unknown |
| 30 | Fuel sensor (V) | `22` | by order; 0 on both tools; scale unconfirmed |
| — | not shown by AutoXray | `27` | theft (Jeep); only read engine off (0) |

The Jeep scalings fit O2, temperatures, TPS, MAP, baro, battery, RPM and IAC. Still unknown: the scales of `0D`, `0E`, `31`, `36`, `10`, `46`.

O2 reading verified with a meter back-probing PCM cavity 41 (left O2, K41): 0.55 V key on (scanner 0.55 V), 0.064 V hot idle (scanner 0.04 V).

## Viper tools in this repo

- `pc/viper_params.py`: the 31 Viper IDs with names (edit names here).
- `pc/xj_tablero.py`: live dashboard with graphs (Spanish UI). `--auto` connects and starts; `--grabar` logs to CSV; `--solo=11,02,2F` shows only those IDs for faster updates.
- `arduino/xj_escucha` + `tools/escucha.py`: a second Nano that only **listens** to the SCI line while another scan tool talks to the PCM, to capture which IDs it requests.
- `windows/`: one-click `.bat` files for Windows. All read-only.

## Notes from the test car

The test car runs a **modified PCM calibration** (for larger injectors) with stock injectors, so these readings are that car's, not a normal Viper's: at hot idle both O2 sensors sit at 0.0–0.14 V (lean) and the fuel quantity does not react to them; on throttle blips both O2s rise to 0.88–0.96 V, so the sensors work.

Service manual: at closed-throttle idle the PCM goes to closed loop after 134 s and above 140 °F, then alternates 14 s closed / 11 s open loop.
