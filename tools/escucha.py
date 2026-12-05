"""Escuchar la conversación entre otro escáner (por ejemplo un AutoXray) y la computadora del carro.

Necesita el Nano con arduino/xj_escucha cargado, D10 en la línea de transmisión del módulo y GND a
tierra. El Nano no transmite nada: solo oye.

    .venv/Scripts/python tools/escucha.py                 # busca el Nano solo; Ctrl+C para terminar
    .venv/Scripts/python tools/escucha.py COM3            # puerto a mano
    .venv/Scripts/python tools/escucha.py --normal        # lógica normal en vez de invertida
    .venv/Scripts/python tools/escucha.py --pullup        # activa el pull-up interno de D10
    .venv/Scripts/python tools/escucha.py --archivo pc/logs/escucha_XXXX.txt   # volver a leer una grabación

Guarda todo, byte por byte, en pc/logs/escucha_<fecha>.txt. En pantalla muestra cada pedido de
parámetro (comando 14) con su número y el valor que contestó la computadora. Al terminar imprime un
resumen: cada número visto, cuántas veces, y el último valor, el mínimo y el máximo.
"""

import argparse
import datetime
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pc"))

from xj_protocol import PARAMS_BY_PID, LinkError, find_bridge_port  # noqa: E402

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pc", "logs")
NEW_REQUEST_GAP_US = 2500  # la computadora repite el valor cada ~1.3 ms; un hueco mayor es un pedido nuevo


class Decoder:
    """Arma pedidos '14 <número> <valor> <valor>…' a partir de los bytes que pasan por la línea."""

    def __init__(self, on_frame, on_other):
        self.on_frame = on_frame
        self.on_other = on_other
        self.state = "idle"
        self.pid = None
        self.values = []
        self.other = []
        self.stats = {}

    def _end_other(self):
        if self.other:
            self.on_other(self.other)
            self.other = []

    def _end_frame(self):
        if self.state == "val" and self.values:
            v = self.values[0]
            s = self.stats.setdefault(self.pid, {"n": 0, "min": v, "max": v, "last": v})
            s["n"] += 1
            s["min"] = min(s["min"], v)
            s["max"] = max(s["max"], v)
            s["last"] = v
            self.on_frame(self.pid, v, len(self.values))
        elif self.state == "val":
            self.on_other([0x14, self.pid])
        elif self.state == "id":
            self.on_other([0x14])
        self.state = "idle"
        self.pid = None
        self.values = []

    def feed(self, gap_us, b):
        if self.state == "idle":
            if b == 0x14:
                self._end_other()
                self.state = "id"
            else:
                if self.other and gap_us > 50000:
                    self._end_other()
                self.other.append(b)
            return
        if self.state == "id":
            self.pid = b
            self.state = "val"
            return
        # state "val"
        if not self.values:
            self.values.append(b)
            return
        if b == self.values[0] and gap_us <= NEW_REQUEST_GAP_US:
            self.values.append(b)
            return
        self._end_frame()
        if b == 0x00:
            return  # el 00 con que el escáner pide parar
        self.feed(gap_us, b)

    def finish(self):
        self._end_frame()
        self._end_other()


def describe(pid, raw):
    p = PARAMS_BY_PID.get(pid)
    if not p:
        return ""
    try:
        return f"   (en el Jeep: {p.name} = {p.decode(raw)} {p.unit})"
    except Exception:
        return f"   (en el Jeep: {p.name})"


def print_frame(pid, raw, repeats):
    print(f"pedido 14 {pid:02X}  ->  {raw:02X} = {raw:3d}{describe(pid, raw)}")


def print_other(data):
    txt = " ".join(f"{b:02X}" for b in data)
    note = ""
    if data and data[0] == 0x12:
        note = "   <- 12 puede ser el modo de alta velocidad: si después sale basura, avísame"
    elif data and data[0] == 0x10:
        note = "   <- 10 es la lectura de códigos de falla"
    print(f"otros bytes: {txt}{note}")


def print_summary(dec):
    if not dec.stats:
        print("\nNo se vio ningún pedido 14 <número>.")
        return
    print("\nResumen (números pedidos por el otro escáner):")
    print(" núm   veces  último  mín  máx   en el Jeep")
    for pid in sorted(dec.stats):
        s = dec.stats[pid]
        p = PARAMS_BY_PID.get(pid)
        name = p.name if p else ""
        print(f"  {pid:02X}  {s['n']:6d}  {s['last']:6d} {s['min']:4d} {s['max']:4d}   {name}")


def replay(path):
    dec = Decoder(print_frame, print_other)
    for line in open(path, encoding="utf-8"):
        parts = line.split()
        if len(parts) == 3 and parts[0][0].isdigit():
            try:
                dec.feed(int(parts[1]), int(parts[2], 16))
            except ValueError:
                pass
    dec.finish()
    print_summary(dec)


def wait_for(ser, marker, timeout):
    deadline = time.monotonic() + timeout
    buf = b""
    while time.monotonic() < deadline:
        buf += ser.read(256)
        i = buf.find(marker.encode())
        if i >= 0 and b"\n" in buf[i:]:  # esperar la línea completa, con el número
            return buf.decode(errors="replace")
    return buf.decode(errors="replace")


def listen(args):
    import serial

    port = args.port or find_bridge_port()
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, f"escucha_{datetime.datetime.now():%Y%m%d_%H%M%S}.txt")
    ser = serial.Serial(port, 115200, timeout=0.05)
    print(f"Puerto {port}. Esperando al Nano…")
    hello = wait_for(ser, "XJESCUCHA", 4)
    if "XJESCUCHA" not in hello:
        ser.close()
        if "XJBRIDGE" in hello:
            sys.exit("El Nano tiene cargado xj_bridge. Carga arduino/xj_escucha/xj_escucha.ino primero.")
        sys.exit("El Nano no respondió como XJESCUCHA. ¿Está cargado arduino/xj_escucha? ¿Está cerrado el Arduino IDE?")
    time.sleep(0.2)
    ser.reset_input_buffer()

    def cmd(text, marker):
        ser.write((text + "\n").encode())
        return wait_for(ser, marker, 2).strip()

    if args.normal:
        print(cmd("N", "OK NORMAL"))
    if args.pullup:
        print(cmd("U1", "OK PULLUP"))
    probe = cmd("PROBE", "IDLE HIGH%")
    print(probe)
    try:
        high = int(probe.split()[-1])
        if high > 90:
            print("  La línea está en alto: D10 parece SIN CONECTAR (o la llave está en OFF).")
            print("  Revisa que D10 esté en la línea de TRANSMISIÓN del módulo (rosado/negro) y la tierra conectada.")
        elif high < 10:
            print("  Línea en bajo en reposo: se ve bien para OBD1 con la llave en ON.")
    except ValueError:
        pass
    ser.reset_input_buffer()

    print(f"Escuchando. Guardando en {os.path.relpath(path)}")
    print("Ahora usa el otro escáner. Ctrl+C para terminar.\n")
    dec = Decoder(print_frame, print_other)
    start = time.monotonic()
    pending = b""
    with open(path, "w", encoding="utf-8") as log:
        log.write("# segundos_pc microsegundos_desde_el_anterior byte_hex\n")
        try:
            while True:
                pending += ser.read(512)
                *lines, pending = pending.split(b"\n")
                for raw in lines:
                    parts = raw.decode(errors="replace").split()
                    if len(parts) != 2 or not parts[0].isdigit():
                        if parts:
                            log.write(f"# {' '.join(parts)}\n")
                        continue
                    gap, byte = int(parts[0]), int(parts[1], 16)
                    log.write(f"{time.monotonic() - start:.3f} {gap} {byte:02X}\n")
                    dec.feed(gap, byte)
        except KeyboardInterrupt:
            pass
        finally:
            dec.finish()
            ser.close()
    print_summary(dec)
    print(f"\nArchivo: {os.path.relpath(path)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port", nargs="?", help="puerto del Nano (por ejemplo COM3); si no, lo busca")
    ap.add_argument("--normal", action="store_true", help="lógica normal en vez de invertida")
    ap.add_argument("--pullup", action="store_true", help="activar el pull-up interno de D10")
    ap.add_argument("--archivo", help="volver a decodificar una grabación en vez de escuchar")
    args = ap.parse_args()
    if args.archivo:
        replay(args.archivo)
        return
    try:
        listen(args)
    except LinkError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
