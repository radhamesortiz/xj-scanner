"""Lo que contesta la computadora del Viper '94 (barrido del 2026-12-05, llave ON, motor apagado).

Contestan 31 números, todos entre 01 y 5F. Los que ya sabemos qué son llevan su nombre; los que
todavía no, salen como "Código XX" con su valor crudo hasta identificarlos con el motor encendido y
el AutoXray. Para cambiar un nombre, se edita solo la lista VIPER de abajo.
"""

from xj_protocol import PARAMS, PARAMS_BY_PID, Param, o2_state, volts


def _crudo(r):
    return r


# Números que no están en la tabla del Jeep, o cuyo significado en el Viper todavía no sabemos:
# se leen crudos (0-255) para no aplicarles una escala equivocada.
_POR_IDENTIFICAR = [
    Param(0x2F, "PID 2F", "V", volts, False),          # 0.47 V con motor apagado: ¿O2 del otro banco?
    Param(0x48, "PID 48", "", o2_state, False),        # 255 igual que 42: ¿estado de ese O2?
    Param(0x31, "PID 31", "raw", _crudo, False),
    Param(0x36, "PID 36", "raw", _crudo, False),
    Param(0x0E, "PID 0E", "raw", _crudo, False),       # en el Jeep es el ajuste aprendido; aquí da 0
    Param(0x0D, "PID 0D", "raw", _crudo, False),
    Param(0x10, "PID 10", "raw", _crudo, False),
    Param(0x22, "PID 22", "V", volts, False),          # AutoXray 30 "Fuel Sensor", en voltios, siempre 0
    Param(0x46, "PID 46", "raw", _crudo, False),
]
for _p in _POR_IDENTIFICAR:
    PARAMS_BY_PID[_p.pid] = _p
    if _p not in PARAMS:
        PARAMS.append(_p)

# (número, nombre en el tablero, unidad, encendido al abrir, nota corta)
VIPER = [
    (0x11, "RPM del motor", "rpm", True, ""),
    (0x0C, "Motor de ralentí IAC", "pasos", True, "0 = todo cerrado"),
    (0x05, "Temperatura del motor", "°F", True, ""),
    (0x02, "O2 banco 1 (02)", "V", True, "sube y baja = lazo cerrado"),
    (0x2F, "O2 banco 2 (2F)", "V", True, "AutoXray 19; se mueve con el motor encendido"),
    (0x42, "Estado O2 banco 1 (42)", "", True, ""),
    (0x48, "Estado O2 banco 2 (48)", "", True, "AutoXray 28"),
    (0x0B, "Presión del múltiple (MAP)", "psi", True, ""),
    (0x07, "Sensor del acelerador (TPS)", "V", True, ""),
    (0x15, "Avance del módulo (15)", "°", True, "AutoXray 16: Module Advance"),
    (0x0A, "Voltaje de batería", "V", True, ""),
    (0x1B, "Temperatura aire de admisión", "°F", True, ""),
    (0x0D, "Adapt Fuel #1? (0D)", "crudo", True, "AutoXray 09, por el orden; falta escala"),
    (0x0E, "Adapt Factor #1? (0E)", "crudo", True, "AutoXray 10, por el orden; falta escala (AutoXray daba +5.8 %)"),
    (0x10, "Pulso inyector 1 (10)", "crudo", True, "AutoXray 29, en ms; falta la escala crudo -> ms"),
    (0x22, "Fuel Sensor (22)", "V", True, "AutoXray 30, en voltios; siempre 0 en este carro"),
    (0x31, "Adapt Factor #2? (31)", "crudo", True, "AutoXray 20, por el orden; falta escala (AutoXray daba +4.0 %)"),
    (0x36, "Adapt Fuel #2? (36)", "crudo", True, "AutoXray 21, por el orden; falta escala"),
    (0x08, "TPS mínimo aprendido", "V", False, ""),
    (0x06, "Voltaje sensor temp. motor", "V", False, ""),
    (0x1C, "Voltaje sensor temp. aire", "V", False, ""),
    (0x40, "Voltaje sensor MAP", "V", False, ""),
    (0x0F, "Presión barométrica", "psi", False, ""),
    (0x45, "Vacío del múltiple", "psi", False, ""),
    (0x46, "Acelerador abierto? (46)", "crudo", False, "AutoXray 26: % de apertura"),
    (0x47, "Avance total (47)", "°", False, "AutoXray 27"),
    (0x41, "Velocidad (revisar escala)", "mph", False, "en el Jeep leía el doble"),
    (0x13, "Arranques desde falla 1 (13)", "", False, "AutoXray F1 Start Count"),
    (0x1E, "Arranques desde falla 2 (1E)", "", False, "AutoXray F2 Start Count"),
    (0x1F, "Arranques desde falla 3 (1F)", "", False, "AutoXray F3 Start Count"),
    (0x27, "Código 27 (Jeep: antirrobo)", "crudo", False, "no sale en el AutoXray; solo leído con motor apagado (0)"),
]
