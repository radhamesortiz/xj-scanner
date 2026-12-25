"""Dyno virtual: estima torque y HP al cigueñal desde un aceleron grabado.

No usa el avance (el avance no da potencia). Usa fisica de inercia:
si sabes el peso y que tan rapido acelera el carro, sacas la fuerza, y
potencia = fuerza x velocidad. Es lo mismo que hace "Virtual Dyno".

Solo usa lo que trae Python (sin numpy): corre tal cual en la Dell.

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
  - Grabando con "8 JALON PARA DYNO" (RPM, velocidad, TPS, MAP, O2 e inyector;
    el O2 y el inyector confirman la mezcla bajo carga). En carretera el sensor
    de velocidad del output shaft da la MPH real sin importar la marcha.

El resultado es un ESTIMADO (±10-15%), no un dyno real. La pendiente de la
via, el viento y los supuestos de aerodinamica meten error.
"""

import argparse
import csv
import math
import sys

NAN = float("nan")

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


def mediana(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return NAN
    m = n // 2
    return s[m] if n % 2 else (s[m - 1] + s[m]) / 2.0


def leer(path):
    filas = list(csv.DictReader(open(path, encoding="utf-8")))
    if not filas:
        sys.exit("El archivo no tiene filas.")
    def num(r, k):
        try: return float(r.get(k, ""))
        except (TypeError, ValueError): return NAN
    def col(nombre):
        if nombre in filas[0]:
            return [num(r, nombre) for r in filas]
        return [NAN] * len(filas)
    t   = [num(r, COL_T) for r in filas]
    rpm = [num(r, COL_RPM) for r in filas]
    return t, rpm, col(COL_MPH), col(COL_TPS), col(COL_O2), col(COL_INY)


def pendiente_local(t, y, i, ventana):
    """Ajuste lineal de y(t) en una ventana de +-ventana segundos alrededor de i.
    Devuelve (y_ajustado_en_i, pendiente). Robusto al ruido y al muestreo lento."""
    xs, ys = [], []
    ti = t[i]
    for j in range(len(t)):
        if math.isfinite(t[j]) and math.isfinite(y[j]) and abs(t[j] - ti) <= ventana:
            xs.append(t[j] - ti)
            ys.append(y[j])
    n = len(xs)
    if n < 3:
        return y[i], NAN
    sx = sum(xs); sy = sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * yy for x, yy in zip(xs, ys))
    denom = n * sxx - sx * sx
    if denom == 0:
        return y[i], NAN
    a = (n * sxy - sx * sy) / denom      # pendiente (derivada)
    b = (sy - a * sx) / n                # valor ajustado en t=ti
    return b, a


def elegir_ventana(t, rpm, args):
    """Devuelve la lista de indices del aceleron a usar."""
    n = len(t)
    if args.inicio is not None or args.fin is not None:
        lo = args.inicio if args.inicio is not None else t[0]
        hi = args.fin if args.fin is not None else t[-1]
        return [i for i in range(n) if math.isfinite(t[i]) and lo <= t[i] <= hi]
    # Auto: el tramo mas largo donde el RPM sube de forma sostenida (un aceleron).
    mejor_ini, mejor_len, ini = 0, 0.0, 0
    for i in range(1, n):
        if math.isfinite(rpm[i]) and math.isfinite(rpm[i - 1]) and rpm[i] >= rpm[i - 1] - 50:
            if t[i] - t[ini] > mejor_len:
                mejor_len, mejor_ini = t[i] - t[ini], ini
        else:
            ini = i
    fin = mejor_ini
    for i in range(mejor_ini, n):
        if math.isfinite(rpm[i]) and (i == mejor_ini or rpm[i] >= rpm[i - 1] - 50):
            fin = i
        else:
            break
    return list(range(mejor_ini, fin + 1))


def analizar(path, args):
    """Procesa un log de aceleron y devuelve la curva y el resumen de mezcla."""
    t, rpm, mph, tps, o2, iny = leer(path)
    idx = elegir_ventana(t, rpm, args)
    # Acotar por velocidad si se pidio (p.ej. "desde 40 mph").
    if args.vel_min is not None or args.vel_max is not None:
        def vok(i):
            vmph = mph[i] * args.escala_vel
            if not math.isfinite(vmph):
                return False
            if args.vel_min is not None and vmph < args.vel_min:
                return False
            if args.vel_max is not None and vmph > args.vel_max:
                return False
            return True
        idx = [i for i in idx if vok(i)]
    if len(idx) < 4:
        sys.exit(f"{path}: no encontre un aceleron claro. Usa --inicio y --fin para marcarlo a mano.")
    t0, t1 = t[idx[0]], t[idx[-1]]

    # Velocidad: preferir la medida (sensor en output shaft = real, sin importar marcha).
    n_vel = sum(1 for i in idx if math.isfinite(mph[i]))
    usa_medida = n_vel >= max(3, 0.5 * len(idx)) and args.marcha is None
    if usa_medida:
        v = [mph[i] * args.escala_vel * MPH_A_MS if math.isfinite(mph[i]) else NAN for i in range(len(t))]
        fuente_v = f"velocidad medida (output shaft, escala {args.escala_vel})"
    else:
        if args.marcha not in RELS_MARCHA:
            sys.exit(f"{path}: no hay velocidad. Pasa --marcha 3 (o la que usaste) para sacarla del RPM.")
        rel = RELS_MARCHA[args.marcha] * FINAL_DRIVE
        v = [(rpm[i] / 60.0) * CIRC_GOMA_M / rel if math.isfinite(rpm[i]) else NAN for i in range(len(t))]
        fuente_v = f"RPM en {args.marcha}ra (rel {RELS_MARCHA[args.marcha]} x final {FINAL_DRIVE})"

    masa_ef = args.masa * FACTOR_ROT
    sin_g = math.sin(math.atan(args.pendiente / 100.0))

    curva = []
    for i in idx:
        if not (math.isfinite(t[i]) and math.isfinite(rpm[i]) and math.isfinite(v[i])):
            continue
        v_s, a = pendiente_local(t, v, i, args.ventana)
        if not math.isfinite(a) or v_s <= 0:
            continue
        f_total = (masa_ef * a + 0.5 * RHO_AIRE * CD * AREA_M2 * v_s * v_s
                   + CRR * args.masa * G + args.masa * G * sin_g)
        p_cig = (f_total * v_s) / (1.0 - PERDIDA_TRANS)
        if p_cig <= 0:
            continue
        hp = p_cig * W_A_HP
        tq_nm = p_cig / (2 * math.pi * rpm[i] / 60.0)
        curva.append((rpm[i], v_s, hp, tq_nm * NM_A_LBFT))

    if len(curva) < 3:
        sys.exit(f"{path}: muy pocos puntos utiles. Prueba una marcha mas larga o marca --inicio/--fin.")
    curva.sort()

    # Promediar en bandas de 250 rpm para una curva limpia.
    bandas = {}
    for rpm_i, v_i, hp_i, tq_i in curva:
        b = int(round(rpm_i / 250.0) * 250)
        bandas.setdefault(b, []).append((hp_i, tq_i))
    filas_curva = [(b, mediana([x[0] for x in bandas[b]]), mediana([x[1] for x in bandas[b]]))
                   for b in sorted(bandas)]

    mejor_hp = max(curva, key=lambda c: c[2])   # (rpm, v, hp, tq)
    mejor_tq = max(curva, key=lambda c: c[3])
    return {
        "path": path, "t0": t0, "t1": t1, "n": len(idx), "fuente_v": fuente_v,
        "masa_ef": masa_ef, "filas": filas_curva,
        "pico_hp": (mejor_hp[2], mejor_hp[0]), "pico_tq": (mejor_tq[3], mejor_tq[0]),
        "o2":  [o2[i] for i in idx if math.isfinite(o2[i])],
        "iny": [iny[i] for i in idx if math.isfinite(iny[i])],
    }


def imprimir_mezcla(r):
    # Senales de mezcla en este carro: el O2 (0x02) y, probablemente, el pulso del
    # inyector (0x10). OJO: en el Jeep de prueba 0x10 es rpm/32 (docs/parameters.md),
    # pero en el Viper los datos muestran que NO es rpm/32 (diverge al subir las RPM)
    # y se comporta como ancho de pulso del inyector (docs/viper-1994-hallazgos-manual.md).
    # El fuel trim 0E/0D no contesta en el PCM del Viper (lee 0).
    o2s, inys = r["o2"], r["iny"]
    if not (o2s or inys):
        return
    print("--- Mezcla durante el jalon (a fondo = carga alta) ---")
    if o2s:
        prom = sum(o2s) / len(o2s)
        rico = 100.0 * sum(1 for x in o2s if x > 0.45) / len(o2s)
        print(f"O2 arriba: min {min(o2s):.2f} V, prom {prom:.2f} V, max {max(o2s):.2f} V "
              f"({rico:.0f}% del tiempo rico)")
        if prom < 0.35:
            print("  -> A fondo el O2 se queda BAJO (pobre). Senal de que le falta combustible en carga.")
        elif rico > 70:
            print("  -> A fondo el O2 se mantiene alto (rico), lo normal a plena carga.")
        else:
            print("  -> El O2 oscila; a plena carga uno esperaria que se quede rico (alto).")
    if inys:
        prom = sum(inys) / len(inys)
        print(f"Inyector (0x10, crudo, pulso probable): min {min(inys):.0f}, prom {prom:.0f}, max {max(inys):.0f}")
        print("  (sube con carga/RPM; a plena carga deberia subir y sostenerse. Escala sin confirmar.)")


def svg_dyno(series, xr, yr, titulo, ytitulo, archivo):
    """Dibuja un grafico de lineas en SVG puro (sin matplotlib) y lo guarda como HTML."""
    W, H, L, R, T, B = 940, 560, 95, 30, 70, 82
    (x0, x1), (y0, y1) = xr, yr
    def X(v): return L + (v - x0) / (x1 - x0) * (W - L - R)
    def Y(v): return H - B - (v - y0) / (y1 - y0) * (H - T - B)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Arial,sans-serif">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="{W//2}" y="36" font-size="25" font-weight="bold" text-anchor="middle">{titulo}</text>']
    for k in range(6):
        val = y0 + (y1 - y0) * k / 5; yy = Y(val)
        s.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e2e2"/>')
        s.append(f'<text x="{L-10}" y="{yy+5:.1f}" font-size="17" text-anchor="end">{round(val)}</text>')
    xv = int(math.ceil(x0 / 500.0) * 500)
    while xv <= x1:
        xx = X(xv)
        s.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#e2e2e2"/>')
        s.append(f'<text x="{xx:.1f}" y="{H-B+26}" font-size="17" text-anchor="middle">{xv}</text>')
        xv += 500
    s.append(f'<text x="{W//2}" y="{H-14}" font-size="19" text-anchor="middle">RPM</text>')
    s.append(f'<text x="26" y="{H//2}" font-size="19" text-anchor="middle" transform="rotate(-90 26 {H//2})">{ytitulo}</text>')
    lx, ly = L + 14, T + 8
    for i, (label, color, pts) in enumerate(series):
        pts = sorted((r, v) for r, v in pts if v == v)
        if not pts: continue
        d = " ".join(("M" if j == 0 else "L") + f"{X(r):.1f} {Y(v):.1f}" for j, (r, v) in enumerate(pts))
        s.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3.5"/>')
        for r, v in pts:
            s.append(f'<circle cx="{X(r):.1f}" cy="{Y(v):.1f}" r="4" fill="{color}"/>')
        yy = ly + i * 26
        s.append(f'<rect x="{lx}" y="{yy}" width="26" height="12" fill="{color}"/>')
        s.append(f'<text x="{lx+34}" y="{yy+11}" font-size="17">{label}</text>')
    s.append('</svg>')
    html = (f'<!doctype html><meta charset="utf-8"><title>{titulo}</title>'
            f'<body style="margin:0;background:#fff;text-align:center">{"".join(s)}</body>')
    open(archivo, "w", encoding="utf-8").write(html)
    return archivo


def abrir_en_navegador(path):
    try:
        import os
        if sys.platform.startswith("win"):
            os.startfile(path)  # abre en el navegador por defecto en Windows
    except Exception:
        pass


def ruta_grafico(log):
    base = log[:-4] if log.lower().endswith(".csv") else log
    return base + "_dyno.html"


def main():
    p = argparse.ArgumentParser(description="Dyno virtual del Viper desde un log de aceleron")
    p.add_argument("log", help="CSV grabado (pc/logs/xj_XXXX.csv)")
    p.add_argument("--vs", nargs="+", default=[], help="otro(s) CSV para comparar (p.ej. el jalon en 4ta)")
    p.add_argument("--inicio", type=float, help="segundo donde empieza el aceleron")
    p.add_argument("--fin", type=float, help="segundo donde termina")
    p.add_argument("--vel-min", type=float, help="arrancar el analisis desde esta velocidad (mph)")
    p.add_argument("--vel-max", type=float, help="terminar el analisis en esta velocidad (mph)")
    p.add_argument("--marcha", type=int, help="si NO hay velocidad: marcha usada (1-6) para sacarla del RPM")
    p.add_argument("--escala-vel", type=float, default=1.0, help="multiplica la MPH del log (0.5 si reporta media-milla)")
    p.add_argument("--masa", type=float, default=MASA_KG, help="masa total kg (carro+conductor+combustible)")
    p.add_argument("--pendiente", type=float, default=0.0, help="pendiente de la via en %% (+subida)")
    p.add_argument("--ventana", type=float, default=1.0, help="ventana de suavizado en segundos")
    p.add_argument("--salida", help="guardar la curva en este CSV")
    p.add_argument("--grafico", help="guardar la grafica (HTML) en esta ruta; por defecto al lado del log")
    p.add_argument("--sin-grafico", action="store_true", help="no generar ni abrir la grafica")
    args = p.parse_args()

    print(f"Masa {args.masa:.0f} kg (ef. {args.masa*FACTOR_ROT:.0f}), Cd {CD}, area {AREA_M2} m2, "
          f"rho {RHO_AIRE}, Crr {CRR}, perdida trans {PERDIDA_TRANS*100:.0f}%, pendiente {args.pendiente}%")
    print("De fabrica el RT/10 '94: ~400 hp y 450-465 lb-ft (referencia, no medido aqui).")

    if args.vs:
        # --- Modo comparacion: dos o mas jalones lado a lado ---
        rs = [analizar(pth, args) for pth in [args.log] + args.vs]
        etiquetas = [chr(ord("A") + i) for i in range(len(rs))]
        print("\n=== Comparacion de jalones ===")
        for et, r in zip(etiquetas, rs):
            print(f"  {et}: {r['path']}  ({r['t0']:.1f}-{r['t1']:.1f}s, {r['n']} muestras, {r['fuente_v']})")
            print(f"     pico {r['pico_hp'][0]:.0f} hp a {r['pico_hp'][1]:.0f} rpm, "
                  f"{r['pico_tq'][0]:.0f} lb-ft a {r['pico_tq'][1]:.0f} rpm")
        # Tabla combinada de HP por banda de rpm.
        todas = sorted({b for r in rs for b, _, _ in r["filas"]})
        hp_de = [{b: hp for b, hp, _ in r["filas"]} for r in rs]
        print("\n  rpm " + " ".join(f"hp({et})" for et in etiquetas))
        for b in todas:
            celdas = " ".join(f"{hp_de[i][b]:6.0f}" if b in hp_de[i] else "     ." for i in range(len(rs)))
            print(f"{b:5d} {celdas}")
        print("\nSi las curvas de A y B se parecen, el metodo es confiable (la marcha no")
        print("deberia cambiar la potencia). Si una sale mas baja, mira su mezcla abajo.")
        for et, r in zip(etiquetas, rs):
            print(f"\n[{et}] {r['path']}")
            imprimir_mezcla(r)
        if not args.sin_grafico:
            colores = ["#e8700a", "#1f6fb4", "#2a9d3a", "#9b1fb4"]
            serie_hp = [(f"HP {et}", colores[i % 4], [(b, hp) for b, hp, _ in rs[i]["filas"]])
                        for i, et in enumerate(etiquetas)]
            ymax = max(hp for r in rs for _, hp, _ in r["filas"]) * 1.1
            out = args.grafico or ruta_grafico(args.log).replace("_dyno.html", "_comparacion.html")
            svg_dyno(serie_hp, (2000, 5250), (0, ymax), "Dyno: comparacion de jalones (HP vs RPM)", "HP al cigueñal", out)
            print(f"\nGrafica: {out}")
            abrir_en_navegador(out)
        return

    # --- Modo normal: un solo jalon ---
    r = analizar(args.log, args)
    print(f"\n=== Dyno virtual — {r['path']}")
    print(f"Aceleron usado: {r['t0']:.1f}s a {r['t1']:.1f}s  ({r['n']} muestras)")
    print(f"Velocidad: {r['fuente_v']}")
    print(f"\nPICO HP:     {r['pico_hp'][0]:5.0f} hp  a {r['pico_hp'][1]:.0f} rpm")
    print(f"PICO TORQUE: {r['pico_tq'][0]:5.0f} lb-ft a {r['pico_tq'][1]:.0f} rpm")
    print("\n  rpm    hp   lb-ft")
    for b, hp, tq in r["filas"]:
        print(f"{b:5d} {hp:5.0f}  {tq:5.0f}")
    print("\nEsto es un ESTIMADO (±10-15%). Si sale muy por debajo de fabrica, la mezcla")
    print("pobre le esta quitando potencia. Repite 2-3 acelerones y compara.\n")
    imprimir_mezcla(r)

    if not args.sin_grafico:
        ymax = max(max(hp for _, hp, _ in r["filas"]), max(tq for _, _, tq in r["filas"])) * 1.1
        series = [("HP", "#e8700a", [(b, hp) for b, hp, _ in r["filas"]]),
                  ("Torque (lb-ft)", "#1f6fb4", [(b, tq) for b, _, tq in r["filas"]])]
        out = args.grafico or ruta_grafico(args.log)
        svg_dyno(series, (2000, 5250), (0, ymax), "Dyno virtual — HP y Torque vs RPM", "HP / Torque (lb-ft)", out)
        print(f"Grafica: {out}")
        abrir_en_navegador(out)

    if args.salida:
        with open(args.salida, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["rpm", "hp_cig", "torque_lbft"])
            for b, hp, tq in r["filas"]:
                w.writerow([b, round(hp, 1), round(tq, 1)])
        print(f"\nCurva guardada en {args.salida}")


if __name__ == "__main__":
    main()
