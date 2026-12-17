#include <Arduino.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include "vajra_config.h"

static const uint8_t M1_DIR = 25;
static const uint8_t M1_PWM = 26;
static const uint8_t M2_RPWM = 27;
static const uint8_t M2_LPWM = 14;
static const uint8_t M3_RPWM = 17;
static const uint8_t M3_LPWM = 16;

static const uint8_t TURN_ENCA = 34;
static const uint8_t TURN_ENCB = 35;
static const uint8_t AS5600_SHOULDER_SDA = 21;
static const uint8_t AS5600_SHOULDER_SCL = 22;
static const uint8_t AS5600_ELBOW_SDA = 18;
static const uint8_t AS5600_ELBOW_SCL = 19;

static const int LEDC_FREQ = 20000;
static const int LEDC_RESOLUTION = 8;

TwoWire shoulderI2c(0);
TwoWire elbowI2c(1);

volatile long turntableCount = 0;
volatile uint8_t turntableLastState = 0;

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

void ledcWriteOutput(uint8_t pin, uint8_t pwm) {
  ledcWrite(pin, pwm);
}

void stopAll() {
  digitalWrite(M1_DIR, LOW);
  ledcWriteOutput(M1_PWM, 0);
  ledcWriteOutput(M2_RPWM, 0);
  ledcWriteOutput(M2_LPWM, 0);
  ledcWriteOutput(M3_RPWM, 0);
  ledcWriteOutput(M3_LPWM, 0);
}

void setTurntable(uint8_t direction, uint8_t pwm) {
  if (INVERT_LOWER_M1) direction = !direction;
  digitalWrite(M1_DIR, direction ? HIGH : LOW);
  ledcWriteOutput(M1_PWM, pwm);
}

void setBts7960(uint8_t rightPin, uint8_t leftPin,
                uint8_t direction, uint8_t pwm,
                bool invert) {
  if (invert) direction = !direction;
  ledcWriteOutput(rightPin, direction ? pwm : 0);
  ledcWriteOutput(leftPin, direction ? 0 : pwm);
}

void IRAM_ATTR turntableISR() {
  uint8_t a = digitalRead(TURN_ENCA);
  uint8_t b = digitalRead(TURN_ENCB);
  uint8_t state = (a << 1) | b;
  uint8_t transition = (turntableLastState << 2) | state;
  switch (transition) {
    case 0b0001:
    case 0b0111:
    case 0b1110:
    case 0b1000:
      turntableCount++;
      break;
    case 0b0010:
    case 0b0100:
    case 0b1101:
    case 0b1011:
      turntableCount--;
      break;
  }
  turntableLastState = state;
}

uint16_t readAS5600(TwoWire &bus) {
  bus.beginTransmission(0x36);
  bus.write(0x0e);
  if (bus.endTransmission(false) != 0) return 0;
  if (bus.requestFrom(0x36, (uint8_t)2) != 2) return 0;
  uint8_t high = bus.read();
  uint8_t low = bus.read();
  return ((uint16_t)(high & 0x0f) << 8) | low;
}

void processSerialLine(const String &line) {
  if (line == "IDENTIFY") {
    StaticJsonDocument<192> doc;
    doc["type"] = "identity";
    doc["id"] = LOWER_BOARD_ID;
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

  String type = parts[0];
  if (type == "S") {
    if (parts[1] == LOWER_BOARD_ID) stopAll();
    lastCommandMs = millis();
    return;
  }
  if (type != "M") return;
  if (partCount < 10) return;
  if (parts[1] != LOWER_BOARD_ID) return;
  uint8_t count = (uint8_t)parts[3].toInt();
  uint8_t directions[3] = {0, 0, 0};
  uint8_t pwms[3] = {0, 0, 0};
  for (int i = 0; i < count && i < 3; ++i) {
    directions[i] = (uint8_t)parts[4 + i * 2].toInt();
    pwms[i] = (uint8_t)constrain(
      parts[5 + i * 2].toInt(), 0, 255);
  }
  if (count != 3) return;

  setTurntable(directions[0], pwms[0]);
  setBts7960(M2_RPWM, M2_LPWM,
             directions[1], pwms[1], INVERT_LOWER_M2);
  setBts7960(M3_RPWM, M3_LPWM,
             directions[2], pwms[2], INVERT_LOWER_M3);
  lastCommandMs = millis();
}

void setup() {
  Serial.begin(115200);

  pinMode(M1_DIR, OUTPUT);
  digitalWrite(M1_DIR, LOW);
  ledcAttach(M1_PWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M2_RPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M2_LPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M3_RPWM, LEDC_FREQ, LEDC_RESOLUTION);
  ledcAttach(M3_LPWM, LEDC_FREQ, LEDC_RESOLUTION);

  stopAll();

  pinMode(TURN_ENCA, INPUT);
  pinMode(TURN_ENCB, INPUT);
  turntableLastState =
    (digitalRead(TURN_ENCA) << 1) | digitalRead(TURN_ENCB);
  attachInterrupt(digitalPinToInterrupt(TURN_ENCA), turntableISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(TURN_ENCB), turntableISR, CHANGE);

  shoulderI2c.begin(AS5600_SHOULDER_SDA, AS5600_SHOULDER_SCL, 400000);
  elbowI2c.begin(AS5600_ELBOW_SDA, AS5600_ELBOW_SCL, 400000);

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
    long count = turntableCount;
    interrupts();

    StaticJsonDocument<192> doc;
    doc["type"] = "telemetry";
    doc["id"] = LOWER_BOARD_ID;
    JsonArray values = doc.createNestedArray("values");
    values.add((float)count);
    values.add((float)readAS5600(shoulderI2c));
    values.add((float)readAS5600(elbowI2c));
    serializeJson(doc, Serial);
    Serial.println();
    lastTelemetryMs = millis();
  }
}
