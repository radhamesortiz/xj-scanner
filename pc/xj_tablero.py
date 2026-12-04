"""Tablero en español: cada parámetro en una fila, con su valor actual en grande y un gráfico
en vivo donde el tiempo corre hacia la derecha (lo más nuevo queda a la derecha).

    python pc/xj_tablero.py

Usa la misma conexión que xj_scan.py (el Nano por USB, o DEMO para probar sin carro) y graba
el mismo CSV en pc/logs/. Aquí solo hay lectura: borrar códigos y pruebas de actuadores no
están en este tablero a propósito.
"""

import collections
import queue
import time

from xj_protocol import PARAMS, PARAMS_BY_PID
from xj_scan import Worker

# Nombre en español y unidad para mostrar. Si un parámetro no está aquí se usa el nombre en inglés.
NOMBRES = {
    0x11: ("RPM del motor", "rpm"),
    0x05: ("Temperatura del motor", "°F"),
    0x1B: ("Temperatura aire de admisión", "°F"),
    0x07: ("Sensor del acelerador (TPS)", "V"),
    0x0B: ("Presión del múltiple (MAP)", "psi"),
    0x02: ("Sensor de oxígeno (O2)", "V"),
    0x0A: ("Voltaje de batería", "V"),
    0x15: ("Avance de encendido", "°"),
    0x0C: ("Motor de ralentí IAC (objetivo)", "pasos"),
    0x41: ("Velocidad (revisar escala)", "mph"),
    0x3B: ("Sistema de combustible", ""),
    0x0E: ("Ajuste combustible aprendido", "cuentas"),
    0x08: ("TPS mínimo aprendido", "V"),
    0x06: ("Voltaje sensor temp. motor", "V"),
    0x1C: ("Voltaje sensor temp. aire", "V"),
    0x40: ("Voltaje sensor MAP", "V"),
    0x0F: ("Presión barométrica", "psi"),
    0x24: ("Voltaje de carga objetivo", "V"),
    0x42: ("Estado del O2", ""),
    0x12: ("Sincronía cigüeñal/árbol", ""),
    0x09: ("Voltaje sensor de detonación", "V"),
    0x2D: ("Temperatura ambiente/batería", "°F"),
    0x45: ("Vacío del múltiple", "psi"),
}

# Notas cortas que salen debajo del nombre, para no leer mal un número.
NOTAS = {
    0x0E: "0 = sin corrección · negativo = quita gasolina",
    0x41: "en el carro de prueba leía el doble",
    0x02: "sube y baja = lazo cerrado",
}

VENTANAS = {"30 s": 30, "1 min": 60, "2 min": 120, "5 min": 300, "10 min": 600}
COLOR_LINEA = "#1f6fb5"
COLOR_REJILLA = "#e3e3e3"
COLOR_TEXTO_SUAVE = "#888888"


def nombre_de(pid):
    p = PARAMS_BY_PID[pid]
    nombre, unidad = NOMBRES.get(pid, (p.name, p.unit))
    return nombre, unidad


class Fila:
    """Una fila del tablero: nombre, valor grande y gráfico."""

    ALTO = 62

    def __init__(self, parent, tk, pid):
        self.pid = pid
        self.datos = collections.deque(maxlen=20000)  # (instante, valor numérico)
        self.ultimo = None
        nombre, unidad = nombre_de(pid)
        self.unidad = unidad

        self.frame = tk.Frame(parent, bg="white", highlightthickness=1, highlightbackground="#dddddd")
        izq = tk.Frame(self.frame, bg="white", width=250, height=self.ALTO)
        izq.pack(side="left", fill="y")
        izq.pack_propagate(False)
        tk.Label(izq, text=nombre, bg="white", font=("Segoe UI", 11, "bold"), anchor="w",
                 wraplength=240, justify="left").pack(fill="x", padx=6, pady=(4, 0))
        if pid in NOTAS:
            tk.Label(izq, text=NOTAS[pid], bg="white", fg=COLOR_TEXTO_SUAVE, font=("Segoe UI", 8),
                     anchor="w", wraplength=240, justify="left").pack(fill="x", padx=6)

        self.valor = tk.Label(self.frame, text="–", bg="white", font=("Segoe UI", 20, "bold"),
                              width=8, anchor="e")
        self.valor.pack(side="left", padx=(0, 4))
        tk.Label(self.frame, text=unidad, bg="white", fg=COLOR_TEXTO_SUAVE, font=("Segoe UI", 10),
                 width=7, anchor="w").pack(side="left")

        self.canvas = tk.Canvas(self.frame, height=self.ALTO, bg="white", highlightthickness=0)
        self.canvas.pack(side="left", fill="x", expand=True, padx=(4, 6), pady=2)

    def agregar(self, instante, valor):
        self.ultimo = valor
        if isinstance(valor, (int, float)):
            self.datos.append((instante, float(valor)))
            texto = f"{valor:.2f}" if isinstance(valor, float) and abs(valor) < 100 else f"{valor:.0f}"
        else:
            texto = str(valor)
        self.valor.config(text=texto, font=("Segoe UI", 20 if len(texto) <= 9 else 11, "bold"))

    def dibujar(self, ahora, segundos):
        c = self.canvas
        c.delete("all")
        ancho = max(c.winfo_width(), 50)
        alto = self.ALTO
        izq_txt = 46  # espacio para los números de mín/máx
        x0, x1, y0, y1 = izq_txt, ancho - 4, 6, alto - 14

        # rejilla de tiempo: 4 divisiones, con la marca de segundos abajo
        for i in range(5):
            x = x0 + (x1 - x0) * i / 4
            c.create_line(x, y0, x, y1, fill=COLOR_REJILLA)
            seg = segundos * (4 - i) / 4
            etiqueta = "ahora" if i == 4 else (f"-{seg:.0f}s" if seg < 120 else f"-{seg / 60:.0f}min")
            c.create_text(x, alto - 6, text=etiqueta, fill=COLOR_TEXTO_SUAVE, font=("Segoe UI", 7))

        puntos = [(t, v) for t, v in self.datos if t >= ahora - segundos]
        if not puntos:
            if self.ultimo is not None and not isinstance(self.ultimo, (int, float)):
                c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="(texto, sin gráfico)",
                              fill=COLOR_TEXTO_SUAVE, font=("Segoe UI", 9))
            return
        vmin = min(v for _, v in puntos)
        vmax = max(v for _, v in puntos)
        margen = (vmax - vmin) * 0.1 or max(abs(vmax) * 0.05, 0.5)
        lo, hi = vmin - margen, vmax + margen

        def fmt(v):
            return f"{v:.2f}" if abs(v) < 100 else f"{v:.0f}"

        c.create_text(x0 - 4, y0 + 4, text=fmt(vmax), anchor="e", fill=COLOR_TEXTO_SUAVE, font=("Segoe UI", 8))
        c.create_text(x0 - 4, y1 - 4, text=fmt(vmin), anchor="e", fill=COLOR_TEXTO_SUAVE, font=("Segoe UI", 8))

        coords = []
        for t, v in puntos:
            x = x1 - (ahora - t) / segundos * (x1 - x0)
            y = y1 - (v - lo) / (hi - lo) * (y1 - y0)
            coords += [x, y]
        if len(coords) >= 4:
            c.create_line(*coords, fill=COLOR_LINEA, width=2)
        c.create_oval(coords[-2] - 3, coords[-1] - 3, coords[-2] + 3, coords[-1] + 3,
                      fill=COLOR_LINEA, outline="")


def run():
    import tkinter as tk
    from tkinter import ttk

    try:
        from serial.tools import list_ports
    except ImportError:
        list_ports = None

    root = tk.Tk()
    root.title("Viper '94 · Tablero en vivo")
    root.geometry("1300x720")
    try:
        root.state("zoomed")  # pantalla completa en Windows
    except tk.TclError:
        pass

    events = queue.Queue()
    worker = Worker(events)
    worker.start()
    estado = {"conectado": False, "vivo": False, "grabando": False}

    # --- barra de arriba ---
    arriba = ttk.Frame(root, padding=6)
    arriba.pack(fill="x")
    ttk.Label(arriba, text="Puerto").pack(side="left")
    puerto_var = tk.StringVar()
    puerto_box = ttk.Combobox(arriba, textvariable=puerto_var, width=26, state="readonly")
    puerto_box.pack(side="left", padx=4)

    def refrescar_puertos():
        puertos = [f"{p.device} - {p.description}" for p in list_ports.comports()] if list_ports else []
        puerto_box["values"] = puertos + ["DEMO - Jeep simulado"]
        if not puerto_var.get() or puerto_var.get() not in puerto_box["values"]:
            puerto_var.set(puerto_box["values"][0])

    ttk.Button(arriba, text="↻", width=3, command=refrescar_puertos).pack(side="left")
    refrescar_puertos()

    btn_conectar = ttk.Button(arriba, text="Conectar")
    btn_conectar.pack(side="left", padx=(10, 4))
    btn_vivo = ttk.Button(arriba, text="▶ Iniciar datos", state="disabled")
    btn_vivo.pack(side="left", padx=4)
    btn_grabar = ttk.Button(arriba, text="● Grabar", state="disabled")
    btn_grabar.pack(side="left", padx=4)
    btn_codigos = ttk.Button(arriba, text="Leer códigos", state="disabled",
                             command=lambda: worker.commands.put(("codes", None)))
    btn_codigos.pack(side="left", padx=4)
    btn_params = ttk.Button(arriba, text="Parámetros…")
    btn_params.pack(side="left", padx=4)

    ttk.Label(arriba, text="   Ventana").pack(side="left")
    ventana_var = tk.StringVar(value="1 min")
    ttk.Combobox(arriba, textvariable=ventana_var, values=list(VENTANAS), width=7,
                 state="readonly").pack(side="left", padx=4)

    estado_var = tk.StringVar(value="Sin conexión")
    ttk.Label(arriba, textvariable=estado_var, font=("Segoe UI", 10, "bold")).pack(side="right")

    # --- centro: lista de parámetros (oculta) + filas con gráficos ---
    centro = ttk.Frame(root)
    centro.pack(fill="both", expand=True)

    panel = ttk.LabelFrame(centro, text="Parámetros", padding=6)
    marcas = {}
    for p in PARAMS:
        v = tk.BooleanVar(value=p.default_on)
        marcas[p.pid] = v
        ttk.Checkbutton(panel, text=nombre_de(p.pid)[0], variable=v,
                        command=lambda: armar_filas()).pack(anchor="w")

    def mostrar_panel():
        if panel.winfo_ismapped():
            panel.pack_forget()
        else:
            panel.pack(side="left", fill="y", padx=6, before=marco)

    btn_params["command"] = mostrar_panel

    marco = ttk.Frame(centro)
    marco.pack(side="left", fill="both", expand=True)
    lienzo = tk.Canvas(marco, bg="#f4f4f4", highlightthickness=0)
    barra = ttk.Scrollbar(marco, orient="vertical", command=lienzo.yview)
    lienzo.configure(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")
    lienzo.pack(side="left", fill="both", expand=True)
    interior = tk.Frame(lienzo, bg="#f4f4f4")
    ventana_id = lienzo.create_window((0, 0), window=interior, anchor="nw")
    interior.bind("<Configure>", lambda e: lienzo.configure(scrollregion=lienzo.bbox("all")))
    lienzo.bind("<Configure>", lambda e: lienzo.itemconfigure(ventana_id, width=e.width))
    lienzo.bind_all("<MouseWheel>", lambda e: lienzo.yview_scroll(int(-e.delta / 120), "units"))

    filas = {}

    def armar_filas():
        elegidos = [p.pid for p in PARAMS if marcas[p.pid].get()]
        for pid in list(filas):
            if pid not in elegidos:
                filas.pop(pid).frame.destroy()
        for pid in elegidos:
            if pid not in filas:
                filas[pid] = Fila(interior, tk, pid)
        for pid in elegidos:  # mismo orden que la lista
            filas[pid].frame.pack_forget()
            filas[pid].frame.pack(fill="x", padx=6, pady=2)
        worker.commands.put(("pids", elegidos))

    # --- consola abajo ---
    consola = tk.Text(root, height=5, font=("Consolas", 9))
    consola.pack(fill="x", padx=6, pady=(0, 6))

    def decir(texto):
        consola.insert("end", texto + "\n")
        consola.see("end")

    # --- botones ---
    def on_conectar():
        if estado["conectado"]:
            worker.commands.put(("disconnect", None))
            return
        puerto = puerto_var.get().split(" - ")[0]
        decir(f"Conectando a {puerto}...")
        worker.commands.put(("connect", (puerto, True, "auto")))

    def on_vivo():
        worker.commands.put(("live", not estado["vivo"]))

    def on_grabar():
        worker.commands.put(("log", not estado["grabando"]))

    btn_conectar["command"] = on_conectar
    btn_vivo["command"] = on_vivo
    btn_grabar["command"] = on_grabar
    armar_filas()

    ultimo_error = [0.0]
    velocidad = [0.0]

    def bombear():
        while True:
            try:
                tipo, dato = events.get_nowait()
            except queue.Empty:
                break
            if tipo == "info":
                decir(dato)
            elif tipo == "connected":
                estado["conectado"] = dato
                btn_conectar["text"] = "Desconectar" if dato else "Conectar"
                for b in (btn_vivo, btn_grabar, btn_codigos):
                    b["state"] = "normal" if dato else "disabled"
                estado_var.set("Conectado" if dato else "Sin conexión")
            elif tipo == "live":
                estado["vivo"] = dato
                btn_vivo["text"] = "■ Detener datos" if dato else "▶ Iniciar datos"
            elif tipo == "logging":
                estado["grabando"] = dato
                btn_grabar["text"] = "■ Detener grabación" if dato else "● Grabar"
                for hijo in panel.winfo_children():
                    hijo["state"] = "disabled" if dato else "normal"
            elif tipo == "values":
                valores, velocidad[0], errores = dato
                ahora = time.monotonic()
                for pid, v in valores.items():
                    if pid in filas:
                        filas[pid].agregar(ahora, v)
                if errores and ahora - ultimo_error[0] > 5:
                    ultimo_error[0] = ahora
                    decir("No responden: " + "; ".join(errores))
        root.after(50, bombear)

    def redibujar():
        ahora = time.monotonic()
        segundos = VENTANAS.get(ventana_var.get(), 60)
        for f in filas.values():
            f.dibujar(ahora, segundos)
        if estado["vivo"]:
            grab = "   ● GRABANDO" if estado["grabando"] else ""
            estado_var.set(f"{velocidad[0]:.1f} lecturas/s{grab}")
        root.after(250, redibujar)

    def al_cerrar():
        worker.commands.put(("disconnect", None))
        root.after(300, root.destroy)

    root.protocol("WM_DELETE_WINDOW", al_cerrar)
    decir("1) Elige el puerto (o DEMO)  2) Conectar  3) Iniciar datos  4) Grabar si quieres guardar.")
    bombear()
    redibujar()
    root.mainloop()


if __name__ == "__main__":
    run()
