/*
  Protocolo recibido: QPxCxLxHxUxQ

  P = bandera de persona(s) sin casco (0 o 1), enviada por la aplicación.
  C = celulares, L = laptops, H = cascos, U = paraguas/sombreros.

  Pines:
  13: LED/relé de alerta por persona sin casco
  12: LED/relé celular
  11: LED/relé laptop
  10: LED/relé casco
   9: LED/relé paraguas/sombrero
   5: buzzer PWM

  La alerta de los pines 13 y 5 se libera solo después de recibir P=0
  durante 3 segundos continuos. El ciclo serial no usa delay(), así que
  siempre puede procesar nuevas tramas durante ese periodo.
*/

#include <stdlib.h>
#include <string.h>

const int PIN_PERSONA = 13;
const int PIN_CELULAR = 12;
const int PIN_LAPTOP = 11;
const int PIN_CASCO = 10;
const int PIN_PARAGUAS = 9;
const int PIN_BUZZER = 5;

const unsigned long TIEMPO_LIBERAR_ALERTA_MS = 3000;

int celulares = 0;
int laptops = 0;
int cascos = 0;
int paraguas = 0;
bool alertaSinCasco = false;
bool contandoSinInfraccion = false;
unsigned long inicioSinInfraccion = 0;

char bufferTrama[50];
size_t longitudTrama = 0;

void procesarTrama(char *trama);
bool parsearConteo(char *texto, long &valor);
void actualizarSalidas();
void leerSerial();

void setup() {
  Serial.begin(9600);

  pinMode(PIN_PERSONA, OUTPUT);
  pinMode(PIN_CELULAR, OUTPUT);
  pinMode(PIN_LAPTOP, OUTPUT);
  pinMode(PIN_CASCO, OUTPUT);
  pinMode(PIN_PARAGUAS, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  digitalWrite(PIN_PERSONA, LOW);
  digitalWrite(PIN_CELULAR, LOW);
  digitalWrite(PIN_LAPTOP, LOW);
  digitalWrite(PIN_CASCO, LOW);
  digitalWrite(PIN_PARAGUAS, LOW);
  noTone(PIN_BUZZER);

  Serial.println("Sistema inicializado. Esperando trama QPxCxLxHxUxQ.");
}

void loop() {
  leerSerial();

  if (alertaSinCasco && contandoSinInfraccion &&
      millis() - inicioSinInfraccion >= TIEMPO_LIBERAR_ALERTA_MS) {
    alertaSinCasco = false;
    contandoSinInfraccion = false;
    Serial.println("Alerta liberada: 3 segundos sin persona sin casco.");
  }

  actualizarSalidas();
}

void leerSerial() {
  while (Serial.available() > 0) {
    char caracter = (char)Serial.read();

    if (caracter == 'Q') {
      if (longitudTrama == 0) {
        bufferTrama[longitudTrama++] = caracter;
      } else {
        if (longitudTrama < sizeof(bufferTrama) - 1) {
          bufferTrama[longitudTrama++] = caracter;
          bufferTrama[longitudTrama] = '\0';
          procesarTrama(bufferTrama);
        }
        longitudTrama = 0;
      }
    } else if (longitudTrama > 0) {
      if (longitudTrama < sizeof(bufferTrama) - 1) {
        bufferTrama[longitudTrama++] = caracter;
      } else {
        // Descarta la trama dañada y espera un nuevo carácter de inicio Q.
        longitudTrama = 0;
      }
    }
  }
}

bool parsearConteo(char *texto, long &valor) {
  char *fin;
  long parseado = strtol(texto, &fin, 10);
  if (texto == fin || *fin != '\0') {
    return false;
  }
  valor = parseado < 0 ? 0 : parseado;
  return true;
}

void procesarTrama(char *trama) {
  if (trama[0] != 'Q') {
    return;
  }

  char *payload = trama + 1;
  char *cierre = strrchr(payload, 'Q');
  if (cierre == NULL || cierre[1] != '\0') {
    return;
  }
  *cierre = '\0';

  long valores[5];
  char *token = strtok(payload, "x");
  for (int indice = 0; indice < 5; indice++) {
    if (token == NULL || !parsearConteo(token, valores[indice])) {
      return;
    }
    token = strtok(NULL, "x");
  }
  if (token != NULL) {
    return;
  }

  bool hayPersonaSinCasco = valores[0] > 0;
  celulares = (int)valores[1];
  laptops = (int)valores[2];
  cascos = (int)valores[3];
  paraguas = (int)valores[4];

  if (hayPersonaSinCasco) {
    alertaSinCasco = true;
    contandoSinInfraccion = false;
    Serial.println("ALERTA: persona sin casco.");
  } else if (alertaSinCasco && !contandoSinInfraccion) {
    contandoSinInfraccion = true;
    inicioSinInfraccion = millis();
  }
}

void actualizarSalidas() {
  digitalWrite(PIN_PERSONA, alertaSinCasco ? HIGH : LOW);
  digitalWrite(PIN_CELULAR, celulares > 0 ? HIGH : LOW);
  digitalWrite(PIN_LAPTOP, laptops > 0 ? HIGH : LOW);
  digitalWrite(PIN_CASCO, cascos > 0 ? HIGH : LOW);
  digitalWrite(PIN_PARAGUAS, paraguas > 0 ? HIGH : LOW);

  if (alertaSinCasco) {
    tone(PIN_BUZZER, 550);
  } else {
    noTone(PIN_BUZZER);
  }
}
