// XJ escucha: oye la línea SCI mientras OTRO escáner (por ejemplo un AutoXray) habla con la
// computadora, y pasa a la laptop cada byte que ve. Solo escucha: este programa nunca transmite
// nada hacia el carro.
//
// Conexión (solo dos cables):
//   D10 (entrada) <--- línea de TRANSMISIÓN del módulo/PCM (≈0 V con llave ON; en el Viper, el café)
//   GND           <--- tierra del conector de diagnóstico (en el Viper, el negro)
//   D11 queda SIN conectar. Nada más va al Nano. El Nano se alimenta del USB de la laptop.
//
// Por qué basta un cable: la computadora repite (eco) cada byte que le manda el escáner antes de
// contestar, así que por su línea de transmisión pasan el pedido y la respuesta.
//
// USB a 115200. Al arrancar imprime "XJESCUCHA 1.0" y empieza a escuchar en lógica invertida (OBD1).
// Después imprime una línea por byte visto:   <microsegundos desde el byte anterior> <byte en hex>
// Comandos (una línea cada uno):
//   PROBE  -> "IDLE HIGH% n"  sin conectar da 100; conectado con llave ON, cerca de 0
//   I      -> "OK INVERTED"   lógica invertida (OBD1, la normal para 1991-95)
//   N      -> "OK NORMAL"     lógica normal
//   U1     -> "OK PULLUP 1"   activa el pull-up interno de D10 (por defecto apagado: escucha pura)
//   U0     -> "OK PULLUP 0"

#include <SoftwareSerial.h>

const uint8_t RX_PIN = 10;      // la única entrada que se usa
const uint8_t DUMMY_TX = 12;    // SoftwareSerial exige un pin TX; se deja como entrada y nunca se usa
const uint8_t BRIDGE_TX = 11;   // el pin que usa xj_bridge para transmitir: aquí queda como entrada
const long USB_BAUD = 115200;
const long SCI_BAUD = 7812;     // 7812.5 baud nominal

SoftwareSerial *sci = nullptr;
bool inverted = true;
bool pullup = false;
unsigned long lastMicros = 0;

void quietPins() {
  pinMode(BRIDGE_TX, INPUT);
  pinMode(DUMMY_TX, INPUT);
  pinMode(RX_PIN, pullup ? INPUT_PULLUP : INPUT);
}

void startListening() {
  if (sci) {
    sci->end();
    delete sci;
  }
  sci = new SoftwareSerial(RX_PIN, DUMMY_TX, inverted);
  sci->begin(SCI_BAUD);
  quietPins();  // SoftwareSerial pone DUMMY_TX como salida: lo devolvemos a entrada
  lastMicros = micros();
}

// Igual que el PROBE de xj_bridge: con el pull-up interno puesto (solo durante esta prueba),
// sin conectar da 100 y conectado a la línea con llave ON da cerca de 0.
uint8_t probeIdle() {
  pinMode(RX_PIN, INPUT_PULLUP);
  delay(5);
  uint16_t high = 0;
  for (uint16_t i = 0; i < 2000; i++) {
    if (digitalRead(RX_PIN)) high++;
    delayMicroseconds(100);
  }
  quietPins();  // vuelve a escucha pura (sin pull-up, salvo que se haya pedido U1)
  return high / 20;
}

void handleCommand(const char *cmd) {
  if (!strcmp(cmd, "PROBE")) {
    Serial.print(F("IDLE HIGH% "));
    Serial.println(probeIdle());
  } else if (!strcmp(cmd, "I") || !strcmp(cmd, "N")) {
    inverted = cmd[0] == 'I';
    startListening();
    Serial.println(inverted ? F("OK INVERTED") : F("OK NORMAL"));
  } else if (!strcmp(cmd, "U1") || !strcmp(cmd, "U0")) {
    pullup = cmd[1] == '1';
    quietPins();
    Serial.print(F("OK PULLUP "));
    Serial.println(pullup ? 1 : 0);
  } else {
    Serial.println(F("ERR"));
  }
}

void readCommands() {
  static char line[12];
  static uint8_t len = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') {
      if (len < sizeof(line) - 1) line[len++] = c;
      continue;
    }
    line[len] = 0;
    len = 0;
    if (line[0]) handleCommand(line);
  }
}

void setup() {
  quietPins();
  Serial.begin(USB_BAUD);
  Serial.println(F("XJESCUCHA 1.0"));
  startListening();
  Serial.println(F("OK INVERTED"));
}

void loop() {
  readCommands();
  while (sci->available()) {
    uint8_t b = sci->read();
    unsigned long now = micros();
    unsigned long gap = now - lastMicros;
    lastMicros = now;
    Serial.print(gap);
    Serial.print(' ');
    if (b < 0x10) Serial.print('0');
    Serial.println(b, HEX);
  }
}
