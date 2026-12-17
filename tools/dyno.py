"""Dyno virtual: estima torque y HP al cigueñal desde un aceleron grabado.

No usa el avance (el avance no da potencia). Usa fisica de inercia:
si sabes el peso y que tan rapido acelera el carro, sacas la fuerza, y
potencia = fuerza x velocidad. Es lo mismo que hace "Virtual Dyno".

Uso:
    python3 tools/dyno.py pc/logs/xj_XXXX.csv
    python3 tools/dyno.py pc/logs/xj_XXXX.csv --inicio 12 --fin 20
    python3 tools/dyno.py pc/logs/xj_XXXX.csv --marcha 3    # si no hay velocidad, la calcula del RPM

Cómo hacer el acelerón (para que salga bien):
  - Carretera PLANA y recta, sin viento fuerte.
  - La MARCHA se elige por SEGURIDAD, no por fisica: el dyno da la misma curva
    en cualquier marcha (lee el RPM directo; potencia = fuerza x velocidad).
    3ra es el punto dulce (llegas al pico a ~145 km/h y el jalon dura lo
    suficiente); 2da si quieres quedarte por debajo de ~115 km/h (haz 2-3).
    En marcha corta acelera mas fuerte -> el calculo sale MAS preciso.
  - A FONDO (full) desde bajas (~2000) hasta altas (~5000) sin soltar.
  - Grabando con "8 JALON PARA DYNO" (registra RPM, velocidad, TPS, MAP, y
    ademas inyector y O2 para confirmar la mezcla bajo carga). En carretera el
    sensor de velocidad del output shaft da la MPH real sin importar la marcha.

El resultado es un ESTIMADO (±10-15%), no un dyno real. La pendiente de la
via, el viento y los supuestos de aerodinamica meten error.
"""

import argparse
import csv
import math
import sys

import numpy as np

# ---- Datos del Dodge Viper RT/10 1994 (confirmados en el manual de servicio). ----
# Manual de servicio '94: Weight 3,280 lb (1,488 kg). Default: + ~80 kg del conductor.
# Ajusta con --masa si vas con pasajero o tanque lleno (cada 3% de peso ~ 3% de potencia).
MASA_KG       = 1570.0   # 1488 kg (manual) + ~80 kg conductor
FACTOR_ROT    = 1.08     # masa efectiva extra por inercia rotante (ruedas, ejes)
CD            = 0.50     # coeficiente aerodinamico del roadster RT/10
AREA_M2       = 1.90     # area frontal aprox
RHO_AIRE      = 1.16     # densidad del aire en clima caliente (~30 C)
CRR           = 0.015    # resistencia a la rodadura
PERDIDA_TRANS = 0.15     # perdida de la transmision (manual RWD) -> cigueñal
# Manual de servicio '94: caja T56, Dana 44 final 3.07:1, goma trasera P335/35ZR17.
RELS_MARCHA   = {1: 2.66, 2: 1.78, 3: 1.30, 4: 1.00, 5: 0.74, 6: 0.50}
FINAL_DRIVE   = 3.07
CIRC_GOMA_M   = 2.093    # circunferencia de la goma trasera P335/35ZR17 (~0.333 m de radio)

G = 9.80665
MPH_A_MS = 0.44704
W_A_HP   = 1.0 / 745.6999
NM_A_LBFT = 0.7375621

COL_T   = "elapsed_s"
COL_RPM = "Engine speed (rpm)"
COL_MPH = "Vehicle speed (mph)"
COL_TPS = "Throttle position sensor (V)"
COL_O2  = "Upstream O2 sensor (V)"
COL_INY = "Fuel command (0x10) (raw)"


def leer(path):
    filas = list(csv.DictReader(open(path, encoding="utf-8")))
    if not filas:
        sys.exit("El archivo no tiene filas.")
    def num(r, k):
        try: return float(r.get(k, ""))
        except (TypeError, ValueError): return math.nan
    def col(nombre):
        return (np.array([num(r, nombre) for r in filas])
                if nombre in filas[0] else np.full(len(filas), math.nan))
    t   = np.array([num(r, COL_T) for r in filas])
    rpm = np.array([num(r, COL_RPM) for r in filas])
    return t, rpm, col(COL_MPH), col(COL_TPS), col(COL_O2), col(COL_INY)


def pendiente_local(t, y, i, ventana):
    """Ajuste lineal de y(t) en una ventana de +-ventana segundos alrededor de i.
    Devuelve (y_ajustado, pendiente) robusto al ruido y al muestreo lento."""
    m = (t >= t[i] - ventana) & (t <= t[i] + ventana) & np.isfinite(y)
    if m.sum() < 3:
        return y[i], math.nan
    tt, yy = t[m], y[m]
    a, b = np.polyfit(tt - t[i], yy, 1)  # y ~ a*(t-ti) + b
    return b, a  # valor ajustado en ti, y la pendiente (derivada)


def elegir_ventana(t, rpm, mph, tps, args):
    if args.inicio is not None or args.fin is not None:
        lo = args.inicio if args.inicio is not None else t[0]
        hi = args.fin if args.fin is not None else t[-1]
        return (t >= lo) & (t <= hi)
    # Auto: el tramo mas largo donde el RPM sube de forma sostenida (un aceleron).
    subiendo = np.zeros(len(t), bool)
    mejor_ini, mejor_len, ini = 0, 0, 0
    for i in range(1, len(t)):
        if np.isfinite(rpm[i]) and np.isfinite(rpm[i-1]) and rpm[i] >= rpm[i-1] - 50:
            if t[i] - t[ini] > mejor_len:
                mejor_len, mejor_ini = t[i] - t[ini], ini
        else:
            ini = i
    fin = mejor_ini
    for i in range(mejor_ini, len(t)):
        if np.isfinite(rpm[i]) and (i == mejor_ini or rpm[i] >= rpm[i-1] - 50):
            fin = i
        else:
            break
    sel = np.zeros(len(t), bool)
    sel[mejor_ini:fin+1] = True
    return sel


def main():
    p = argparse.ArgumentParser(description="Dyno virtual del Viper desde un log de aceleron")
    p.add_argument("log", help="CSV grabado (pc/logs/xj_XXXX.csv)")
    p.add_argument("--inicio", type=float, help="segundo donde empieza el aceleron")
    p.add_argument("--fin", type=float, help="segundo donde termina")
    p.add_argument("--vel-min", type=float, help="arrancar el analisis desde esta velocidad (mph), p.ej. 40 en 4ta")
    p.add_argument("--vel-max", type=float, help="terminar el analisis en esta velocidad (mph)")
    p.add_argument("--marcha", type=int, help="si NO hay velocidad: marcha usada (1-6) para sacarla del RPM")
    p.add_argument("--escala-vel", type=float, default=1.0, help="multiplica la MPH del log (0.5 si reporta media-milla)")
    p.add_argument("--masa", type=float, default=MASA_KG, help="masa total kg (carro+conductor+combustible)")
    p.add_argument("--pendiente", type=float, default=0.0, help="pendiente de la via en %% (+subida)")
    p.add_argument("--ventana", type=float, default=1.0, help="ventana de suavizado en segundos")
    p.add_argument("--salida", help="guardar la curva en este CSV")
    args = p.parse_args()

    t, rpm, mph, tps, o2, iny = leer(args.log)
    sel = elegir_ventana(t, rpm, mph, tps, args)
    # Acotar por velocidad si se pidio (p.ej. "en 4ta desde 40 mph").
    if args.vel_min is not None or args.vel_max is not None:
        vmph = mph * args.escala_vel
        if args.vel_min is not None:
            sel &= np.nan_to_num(vmph, nan=-1) >= args.vel_min
        if args.vel_max is not None:
            sel &= np.nan_to_num(vmph, nan=1e9) <= args.vel_max
    if sel.sum() < 4:
        sys.exit("No encontre un aceleron claro. Usa --inicio y --fin para marcarlo a mano.")
    idx = np.where(sel)[0]
    t0, t1 = t[idx[0]], t[idx[-1]]

    # Velocidad: preferir la medida (sensor en output shaft = real, sin importar marcha).
    usa_medida = np.isfinite(mph[sel]).sum() >= max(3, 0.5 * sel.sum()) and args.marcha is None
    if usa_medida:
        v = mph * args.escala_vel * MPH_A_MS
        fuente_v = f"velocidad medida (sensor output shaft, escala {args.escala_vel})"
    else:
        if args.marcha not in RELS_MARCHA:
            sys.exit("No hay velocidad en el log. Pasa --marcha 3 (o la que usaste) para calcularla del RPM.")
        rel = RELS_MARCHA[args.marcha] * FINAL_DRIVE
        v = (rpm / 60.0) * CIRC_GOMA_M / rel
        fuente_v = f"RPM en {args.marcha}ra (rel {RELS_MARCHA[args.marcha]} x final {FINAL_DRIVE}, goma {CIRC_GOMA_M} m)"

    masa_ef = args.masa * FACTOR_ROT
    sin_g = math.sin(math.atan(args.pendiente / 100.0))

    curva = []
    for i in idx:
        if not (np.isfinite(t[i]) and np.isfinite(rpm[i]) and np.isfinite(v[i])):
            continue
        v_s, a = pendiente_local(t, v, i, args.ventana)
        if not np.isfinite(a) or v_s <= 0:
            continue
        f_inercia = masa_ef * a
        f_aero    = 0.5 * RHO_AIRE * CD * AREA_M2 * v_s * v_s
        f_rod     = CRR * args.masa * G
        f_grade   = args.masa * G * sin_g
        f_total   = f_inercia + f_aero + f_rod + f_grade
        p_rueda   = f_total * v_s
        p_cig     = p_rueda / (1.0 - PERDIDA_TRANS)
        if p_cig <= 0:
            continue
        hp = p_cig * W_A_HP
        tq_nm = p_cig / (2 * math.pi * rpm[i] / 60.0)
        curva.append((rpm[i], v_s, hp, tq_nm * NM_A_LBFT))

    if len(curva) < 3:
        sys.exit("Muy pocos puntos utiles. Prueba una marcha mas larga o marca --inicio/--fin.")
    curva.sort()
    arr = np.array(curva)  # rpm, v, hp, tq

    # Promediar en bandas de 250 rpm para una curva limpia.
    bandas = {}
    for rpm_i, v_i, hp_i, tq_i in curva:
        b = int(round(rpm_i / 250.0) * 250)
        bandas.setdefault(b, []).append((hp_i, tq_i))
    filas_curva = []
    for b in sorted(bandas):
        hps = [x[0] for x in bandas[b]]
        tqs = [x[1] for x in bandas[b]]
        filas_curva.append((b, float(np.median(hps)), float(np.median(tqs))))

    i_hp = int(np.argmax(arr[:, 2]))
    i_tq = int(np.argmax(arr[:, 3]))

    print(f"\n=== Dyno virtual — {args.log}")
    print(f"Aceleron usado: {t0:.1f}s a {t1:.1f}s  ({sel.sum()} muestras)")
    print(f"Velocidad: {fuente_v}")
    print(f"Masa {args.masa:.0f} kg (ef. {masa_ef:.0f}), Cd {CD}, area {AREA_M2} m2, "
          f"rho {RHO_AIRE}, Crr {CRR}, perdida trans {PERDIDA_TRANS*100:.0f}%, pendiente {args.pendiente}%")
    print(f"\nPICO HP:     {arr[i_hp,2]:5.0f} hp  a {arr[i_hp,0]:.0f} rpm")
    print(f"PICO TORQUE: {arr[i_tq,3]:5.0f} lb-ft a {arr[i_tq,0]:.0f} rpm")
    print("De fabrica el RT/10 '94: ~400 hp y 450-465 lb-ft (referencia, no medido aqui).")

    print("\n  rpm    hp   lb-ft")
    for b, hp, tq in filas_curva:
        print(f"{b:5d} {hp:5.0f}  {tq:5.0f}")

    print("\nEsto es un ESTIMADO (±10-15%). Si sale muy por debajo de fabrica, la mezcla")
    print("pobre le esta quitando potencia. Repite 2-3 acelerones y compara.")

    # --- Mezcla durante el jalon (O2 e inyector), si estan en el log ---
    o2s  = o2[idx][np.isfinite(o2[idx])]
    inys = iny[idx][np.isfinite(iny[idx])]
    if o2s.size or inys.size:
        print("\n--- Mezcla durante el jalon (a fondo = carga alta) ---")
    if o2s.size:
        rico = 100.0 * np.mean(o2s > 0.45)
        print(f"O2 arriba: min {o2s.min():.2f} V, prom {o2s.mean():.2f} V, max {o2s.max():.2f} V "
              f"({rico:.0f}% del tiempo rico)")
        if o2s.mean() < 0.35:
            print("  -> A fondo el O2 se queda BAJO (pobre). Confirma que le falta combustible en carga.")
        elif rico > 70:
            print("  -> A fondo el O2 se mantiene alto (rico), que es lo normal a plena carga.")
        else:
            print("  -> El O2 oscila; a plena carga uno esperaria que se quede rico (alto).")
    if inys.size:
        print(f"Inyector (crudo 0x10): min {inys.min():.0f}, prom {inys.mean():.0f}, max {inys.max():.0f}")
        print("  (mas alto = mas combustible; a plena carga deberia subir y sostenerse)")

    if args.salida:
        with open(args.salida, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["rpm", "hp_cig", "torque_lbft"])
            for b, hp, tq in filas_curva:
                w.writerow([b, round(hp, 1), round(tq, 1)])
        print(f"\nCurva guardada en {args.salida}")


if __name__ == "__main__":
    main()
