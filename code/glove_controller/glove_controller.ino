/*
  Glove controller (master) - Teleoperated Robotic Hand with Haptic Feedback
  Board: ESP32 Dev Module (ESP32 DevKit V1)
  - Reads 5 flex sensors, converts to closure 0-100 % (0 = open, 100 = fist).
  - Sends closures to the hand over ESP-NOW at ~50 Hz.
  - Feedback from the hand: contact -> vibration, slip -> double buzz,
    gas leak -> buzzer + LED + pulsing vibration.
  Wiring: Flex 3.3V -> sensor -> GPIO -> 47k -> GND (GPIO32 thumb, 33 index, 34 middle, 35 ring, 36 little)
          GPIO25 vibration motor (BC547), GPIO27 buzzer (BC547), GPIO14 LED (220 ohm)
*/
#include <WiFi.h>
#include <esp_now.h>

const int NUM_FINGERS = 5;
const int flexPins[NUM_FINGERS] = {32, 33, 34, 35, 36};
const char* fingerNames[NUM_FINGERS] = {"Thumb", "Index", "Middle", "Ring", "Little"};
const int VIB_MOTOR = 25;
const int BUZZER    = 27;
const int LED_PIN   = 14;

typedef struct { uint8_t closure[NUM_FINGERS]; uint32_t seq; } CommandPacket;
typedef struct { uint8_t contactThumb, contactIndex, slip, gas; uint16_t forceThumb, forceIndex; } StatusPacket;

uint8_t broadcastAddr[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
CommandPacket cmd;
volatile StatusPacket status;
volatile uint32_t lastStatusMs = 0;

float openVal[NUM_FINGERS], fistVal[NUM_FINGERS], filtered[NUM_FINGERS];
const float ALPHA = 0.3;

int readAveraged(int pin) {
  long sum = 0;
  for (int i = 0; i < 8; i++) { sum += analogRead(pin); delayMicroseconds(150); }
  return sum / 8;
}
void beep(int times, int onMs = 120, int offMs = 120) {
  for (int i = 0; i < times; i++) { digitalWrite(BUZZER, HIGH); delay(onMs); digitalWrite(BUZZER, LOW); delay(offMs); }
}
void countdown(const char* msg) {
  Serial.println(); Serial.println(msg);
  for (int s = 3; s > 0; s--) { Serial.printf("  starting in %d...\n", s); delay(1000); }
  Serial.println("  HOLD STILL - measuring");
}
void captureAverage(float *dest, unsigned long durationMs) {
  long sums[NUM_FINGERS] = {0}; long count = 0; unsigned long t0 = millis();
  while (millis() - t0 < durationMs) {
    for (int i = 0; i < NUM_FINGERS; i++) sums[i] += readAveraged(flexPins[i]);
    count++; delay(10);
  }
  for (int i = 0; i < NUM_FINGERS; i++) dest[i] = (float)sums[i] / count;
}
void calibrate() {
  beep(1); countdown("Calibration step 1: keep hand OPEN and flat"); captureAverage(openVal, 2000); Serial.println("  done");
  beep(2); countdown("Calibration step 2: make a FIST");           captureAverage(fistVal, 2000); Serial.println("  done\n");
  for (int i = 0; i < NUM_FINGERS; i++) {
    filtered[i] = openVal[i];
    Serial.printf("%-6s  open=%4.0f  fist=%4.0f  range=%4.0f\n", fingerNames[i], openVal[i], fistVal[i], fabs(fistVal[i] - openVal[i]));
    if (fabs(fistVal[i] - openVal[i]) < 60) Serial.printf("  WARNING: %s has a very small range\n", fingerNames[i]);
  }
  beep(1, 600, 100); Serial.println("\nCalibration complete.");
}

#if ESP_ARDUINO_VERSION_MAJOR >= 3
void onReceive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
#else
void onReceive(const uint8_t *mac, const uint8_t *data, int len) {
#endif
  if (len == sizeof(StatusPacket)) { memcpy((void *)&status, data, sizeof(StatusPacket)); lastStatusMs = millis(); }
}
void setupEspNow() {
  WiFi.mode(WIFI_STA); WiFi.disconnect();
  if (esp_now_init() != ESP_OK) { Serial.println("ESP-NOW init failed"); while (true) { beep(3, 60, 60); delay(1000); } }
  esp_now_register_recv_cb(onReceive);
  esp_now_peer_info_t peer = {}; memcpy(peer.peer_addr, broadcastAddr, 6); peer.channel = 0; peer.encrypt = false;
  esp_now_add_peer(&peer);
}

void updateFeedback() {
  unsigned long now = millis();
  bool linkOk = (now - lastStatusMs) < 500;
  bool gas = linkOk && status.gas, slip = linkOk && status.slip;
  bool contact = linkOk && (status.contactThumb || status.contactIndex);
  if (gas) { bool p = (now / 250) % 2; digitalWrite(LED_PIN, HIGH); digitalWrite(BUZZER, p); digitalWrite(VIB_MOTOR, p); return; }
  digitalWrite(LED_PIN, linkOk ? LOW : ((now / 500) % 2));
  digitalWrite(BUZZER, LOW);
  if (slip) { digitalWrite(VIB_MOTOR, ((now / 80) % 4) < 2); return; }
  digitalWrite(VIB_MOTOR, contact);
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12); analogSetAttenuation(ADC_11db);
  pinMode(VIB_MOTOR, OUTPUT); pinMode(BUZZER, OUTPUT); pinMode(LED_PIN, OUTPUT);
  delay(1500); calibrate(); setupEspNow();
  Serial.println("Glove ready.");
  Serial.println("Flex %:  T   I   M   R   L  | Force (from hand): Thumb  Index | Status");
}

unsigned long lastSend = 0, lastPrint = 0;
void loop() {
  unsigned long now = millis();
  if (now - lastSend >= 20) {                      // 50 Hz
    lastSend = now;
    for (int i = 0; i < NUM_FINGERS; i++) {
      float raw = readAveraged(flexPins[i]);
      filtered[i] = ALPHA * raw + (1 - ALPHA) * filtered[i];
      float range = fistVal[i] - openVal[i], pct = 0;
      if (fabs(range) > 1) pct = (filtered[i] - openVal[i]) / range * 100.0;
      cmd.closure[i] = (uint8_t)constrain(pct, 0, 100);
    }
    cmd.seq++;
    esp_now_send(broadcastAddr, (uint8_t *)&cmd, sizeof(cmd));
  }
  updateFeedback();

  if (now - lastPrint >= 200) {                    // 5 lines per second
    lastPrint = now;
    bool linkOk = (now - lastStatusMs) < 500;
    Serial.printf("Flex %%: %3d %3d %3d %3d %3d | Force: T %4u  I %4u | ",
                  cmd.closure[0], cmd.closure[1], cmd.closure[2], cmd.closure[3], cmd.closure[4],
                  linkOk ? status.forceThumb : 0, linkOk ? status.forceIndex : 0);
    if (!linkOk) Serial.println("HAND NOT CONNECTED");
    else Serial.printf("%s%s%s\n",
                       (status.contactThumb || status.contactIndex) ? "TOUCH  " : "",
                       status.slip ? "SLIP  " : "",
                       status.gas ? "GAS ALARM!" : "Gas: ok");
  }
}
