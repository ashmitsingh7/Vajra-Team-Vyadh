#include <Arduino.h>
#include <ArduinoJson.h>
#include "vajra_config.h"

static const uint8_t M4_RPWM = 27;
static const uint8_t M4_LPWM = 14;
static const uint8_t M5_RPWM = 16;
static const uint8_t M5_LPWM = 17;
static const uint8_t M6_RPWM = 18;
static const uint8_t M6_LPWM = 19;
static const uint8_t M7_RPWM = 21;
static const uint8_t M7_LPWM = 22;

static const uint8_t PITCH_ENCA = 34;
static const uint8_t PITCH_ENCB = 35;
static const uint8_t DIFFA_ENCA = 36;
static const uint8_t DIFFA_ENCB = 39;
static const uint8_t DIFFB_ENCA = 13;
static const uint8_t DIFFB_ENCB = 23;
static const uint8_t ACS712_OUT = 33;

static const int LEDC_FREQ = 20000;
static const int LEDC_RESOLUTION = 8;

volatile long pitchCount = 0;
volatile long diffACount = 0;
volatile long diffBCount = 0;
volatile uint8_t pitchLastState = 0;
volatile uint8_t diffALastState = 0;
volatile uint8_t diffBLastState = 0;

unsigned long lastTelemetryMs = 0;
unsigned long lastCommandMs = 0;
String serialLine;

uint32_t crc32(const String &text) {
  uint32_t crc = 0xffffffff;
  for (unsigned int i = 0; i < text.length(); ++i) {
    crc ^= (uint8_t)text.charAt(i);
    for (int bit = 0; bit < 8; ++bit) {
      crc = (crc >> 1) ^ (0xedb88320 & -(crc & 1));
    }
  }
  return ~crc;
}

bool validCheckedPayload(const String &line, String &payload) {
  int comma = line.lastIndexOf(',');
  if (comma < 1) return false;
  payload = line.substring(0, comma);
  String supplied = line.substring(comma + 1);
  char *end = nullptr;
  unsigned long suppliedCrc = strtoul(supplied.c_str(), &end, 10);
  if (end == supplied.c_str()) return false;
  return suppliedCrc == crc32(payload);
}

void stopAll() {
  ledcWrite(M4_RPWM, 0);
  ledcWrite(M4_LPWM, 0);
  ledcWrite(M5_RPWM, 0);
  ledcWrite(M5_LPWM, 0);
  ledcWrite(M6_RPWM, 0);
  ledcWrite(M6_LPWM, 0);
  ledcWrite(M7_RPWM, 0);
  ledcWrite(M7_LPWM, 0);
}

void setBts7960(uint8_t rightPin, uint8_t leftPin,
                uint8_t direction, uint8_t pwm, bool invert) {
  if (invert) direction = !direction;
  ledcWrite(rightPin, direction ? pwm : 0);
  ledcWrite(leftPin, direction ? 0 : pwm);
}

void IRAM_ATTR pitchISR() {
  uint8_t a = digitalRead(PITCH_ENCA);
  uint8_t b = digitalRead(PITCH_ENCB);
  uint8_t state = (a << 1) | b;
  uint8_t transition = (pitchLastState << 2) | state;
  if (transition == 1 || transition == 7 ||
      transition == 14 || transition == 8) pitchCount++;
  if (transition == 2 || transition == 4 ||
      transition == 13 || transition == 11) pitchCount--;
  pitchLastState = state;
}

void IRAM_ATTR diffAISR() {
  uint8_t a = digitalRead(DIFFA_ENCA);
  uint8_t b = digitalRead(DIFFA_ENCB);
  uint8_t state = (a << 1) | b;
  uint8_t transition = (diffALastState << 2) | state;
  if (transition == 1 || transition == 7 ||
      transition == 14 || transition == 8) diffACount++;
  if (transition == 2 || transition == 4 ||
      transition == 13 || transition == 11) diffACount--;
  diffALastState = state;
}

void IRAM_ATTR diffBISR() {
  uint8_t a = digitalRead(DIFFB_ENCA);
  uint8_t b = digitalRead(DIFFB_ENCB);
  uint8_t state = (a << 1) | b;
  uint8_t transition = (diffBLastState << 2) | state;
  if (transition == 1 || transition == 7 ||
      transition == 14 || transition == 8) diffBCount++;
  if (transition == 2 || transition == 4 ||
      transition == 13 || transition == 11) diffBCount--;
  diffBLastState = state;
}

void processSerialLine(const String &line) {
  if (line == "IDENTIFY") {
    StaticJsonDocument<192> doc;
    doc["type"] = "identity";
    doc["id"] = UPPER_BOARD_ID;
    doc["protocol"] = 1;
    serializeJson(doc, Serial);
    Serial.println();
    return;
  }

  String payload;
  if (!validCheckedPayload(line, payload)) return;
  String parts[32];
  int partCount = 0;
  int start = 0;
  while (partCount < 32) {
    int comma = payload.indexOf(',', start);
    parts[partCount++] = (comma < 0)
      ? payload.substring(start)
      : payload.substring(start, comma);
    if (comma < 0) break;
    start = comma + 1;
  }
  if (partCount < 3) return;

  if (parts[0] == "S") {
    if (parts[1] == UPPER_BOARD_ID) stopAll();
    lastCommandMs = millis();
    return;
  }
  if (parts[0] != "M" || partCount < 12) return;
  if (parts[1] != UPPER_BOARD_ID) return;
  uint8_t count = (uint8_t)parts[3].toInt();
  if (count != 4) return;

  uint8_t directions[4];
  uint8_t pwms[4];
  for (int i = 0; i < 4; ++i) {
    directions[i] = (uint8_t)parts[4 + i * 2].toInt();
    pwms[i] = (uint8_t)constrain(
      parts[5 + i * 2].toInt(), 0, 255);
  }

  setBts7960(M4_RPWM, M4_LPWM, directions[0], pwms[0], INVERT_UPPER_M4);
  setBts7960(M5_RPWM, M5_LPWM, directions[1], pwms[1], INVERT_UPPER_M5);
  setBts7960(M6_RPWM, M6_LPWM, directions[2], pwms[2], INVERT_UPPER_M6);
  setBts7960(M7_RPWM, M7_LPWM, directions[3], pwms[3], INVERT_UPPER_M7);
  lastCommandMs = millis();
}

void setup() {
  Serial.begin(115200);

  ledcAttach(M4_RPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M4_LPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M5_RPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M5_LPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M6_RPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M6_LPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M7_RPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M7_LPWM, LEDC_FREQ, LEDC_RESOLUTION);

  stopAll();

  pinMode(PITCH_ENCA, INPUT);
  pinMode(PITCH_ENCB, INPUT);
  pinMode(DIFFA_ENCA, INPUT);
  pinMode(DIFFA_ENCB, INPUT);
  pinMode(DIFFB_ENCA, INPUT);
  pinMode(DIFFB_ENCB, INPUT);
  pitchLastState =
    (digitalRead(PITCH_ENCA) << 1) | digitalRead(PITCH_ENCB);
  diffALastState =
    (digitalRead(DIFFA_ENCA) << 1) | digitalRead(DIFFA_ENCB);
  diffBLastState =
    (digitalRead(DIFFB_ENCA) << 1) | digitalRead(DIFFB_ENCB);
  attachInterrupt(digitalPinToInterrupt(PITCH_ENCA), pitchISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PITCH_ENCB), pitchISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(DIFFA_ENCA), diffAISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(DIFFA_ENCB), diffAISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(DIFFB_ENCA), diffBISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(DIFFB_ENCB), diffBISR, CHANGE);

  analogReadResolution(12);
  serialLine.reserve(128);
  lastCommandMs = millis();
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      processSerialLine(serialLine);
      serialLine = "";
    } else if (c != '\r') {
      if (serialLine.length() < 256) serialLine += c;
      else serialLine = "";
    }
  }

  if (COMMUNICATION_TIMEOUT_MS > 0 &&
      millis() - lastCommandMs > COMMUNICATION_TIMEOUT_MS) {
    stopAll();
  }

  if (millis() - lastTelemetryMs >= 20) {
    noInterrupts();
    long pitch = pitchCount;
    long diffA = diffACount;
    long diffB = diffBCount;
    interrupts();

    StaticJsonDocument<192> doc;
    doc["type"] = "telemetry";
    doc["id"] = UPPER_BOARD_ID;
    JsonArray values = doc.createNestedArray("values");
    values.add((float)pitch);
    values.add((float)diffA);
    values.add((float)diffB);
    values.add((float)analogRead(ACS712_OUT));
    serializeJson(doc, Serial);
    Serial.println();
    lastTelemetryMs = millis();
  }
}
