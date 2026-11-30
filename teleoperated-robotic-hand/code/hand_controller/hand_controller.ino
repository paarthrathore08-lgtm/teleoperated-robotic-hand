/*
  Hand controller (slave) - Teleoperated Robotic Hand with Haptic Feedback
  Board: ESP32 Dev Module.  Library: Adafruit PWM Servo Driver Library
  5 servos on PCA9685: ch0 thumb bend, ch1 index, ch2 middle, ch3 ring+little, ch5 thumb swing
  - Each finger servo follows its own glove flex sensor (ring+little = whichever is bent more)
  - Thumb swing follows the thumb
  - FSRs on thumb and index: contact feedback, force limit, slip reflex
  - MQ-135 gas alarm above 500 counts; fail-safe opening if glove signal is lost
  Wiring: PCA9685 VCC->3V3, GND->GND, SDA->21, SCL->22, green V+/GND -> buck 5.1V
          FSR thumb 3.3V->FSR->GPIO34->47k->GND, FSR index 3.3V->FSR->GPIO35->47k->GND
          MQ-135 VCC 5V, AO->10k->GPIO32->20k->GND
*/
#include <WiFi.h>
#include <esp_now.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pca = Adafruit_PWMServoDriver(0x40);

const bool USE_FSR = true;
const bool USE_GAS = true;

const int NUM_FINGERS = 4;
const int fingerCh[NUM_FINGERS] = {0, 1, 2, 3};
//                              Thumb Index Middle Ring+Little
int servoOpenUs[NUM_FINGERS]   = {2050, 1450, 1600,  950};
int servoClosedUs[NUM_FINGERS] = {1550,  550, 2400, 2450};
const int THUMB_ROT_CH = 5;
int thumbRotOutUs = 2000;
int thumbRotInUs  = 1250;   // thumb facing the fingers

bool reverseFinger[NUM_FINGERS] = {false, false, false, false};
bool reverseThumbRotation       = false;

const bool OPEN_CLOSE_MODE = true;
const int  CLOSE_AT = 70;
const int  OPEN_AT  = 30;

const int FSR_THUMB = 34, FSR_INDEX = 35, GAS_PIN = 32;

//                           Thumb  Index
const float forceContact[2] = { 50, 150};
const float forceMax[2]     = {170, 600};
const float slipDrop[2]     = { 60, 150};
const unsigned long SLIP_WINDOW_MS = 80;
const float REFLEX_STEP = 8, REFLEX_MAX = 25;

const float MAX_STEP        = 4.0;
const float GAS_ALARM_LEVEL = 500;
const unsigned long LINK_TIMEOUT_MS = 500;

const int GLOVE_FINGERS = 5;
typedef struct { uint8_t closure[GLOVE_FINGERS]; uint32_t seq; } CommandPacket;
typedef struct { uint8_t contactThumb, contactIndex, slip, gas; uint16_t forceThumb, forceIndex; } StatusPacket;

uint8_t broadcastAddr[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
volatile CommandPacket cmd;
volatile uint32_t lastCmdMs = 0;
StatusPacket status;

float position[NUM_FINGERS] = {0, 0, 0, 0};
bool  closedState[NUM_FINGERS] = {false, false, false, false};
float reflex[2] = {0, 0}, force[2] = {0, 0};
float gasFiltered = 0;
unsigned long slipFlagUntil = 0;
const int HIST = 8;
float hist[2][HIST]; unsigned long histTime[HIST]; int histPos = 0;

int readAveraged(int pin) {
  long sum = 0;
  for (int i = 0; i < 6; i++) { sum += analogRead(pin); delayMicroseconds(100); }
  return sum / 6;
}
int closureToUs(int f, float pct) {
  pct = constrain(pct, 0, 100);
  int openV  = reverseFinger[f] ? servoClosedUs[f] : servoOpenUs[f];
  int closeV = reverseFinger[f] ? servoOpenUs[f]   : servoClosedUs[f];
  return openV + (int)((closeV - openV) * pct / 100.0);
}
bool detectSlip(int s) {
  unsigned long now = millis(); float peak = force[s];
  for (int i = 0; i < HIST; i++) if (now - histTime[i] <= SLIP_WINDOW_MS && hist[s][i] > peak) peak = hist[s][i];
  return (peak - force[s]) > slipDrop[s] && peak > forceContact[s];
}

#if ESP_ARDUINO_VERSION_MAJOR >= 3
void onReceive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
#else
void onReceive(const uint8_t *mac, const uint8_t *data, int len) {
#endif
  if (len == sizeof(CommandPacket)) { memcpy((void *)&cmd, data, sizeof(CommandPacket)); lastCmdMs = millis(); }
}
void setupEspNow() {
  WiFi.mode(WIFI_STA); WiFi.disconnect();
  if (esp_now_init() != ESP_OK) { Serial.println("ESP-NOW init failed"); while (true) delay(1000); }
  esp_now_register_recv_cb(onReceive);
  esp_now_peer_info_t peer = {}; memcpy(peer.peer_addr, broadcastAddr, 6); peer.channel = 0; peer.encrypt = false;
  esp_now_add_peer(&peer);
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12); analogSetAttenuation(ADC_11db);
  if (reverseThumbRotation) { int t = thumbRotOutUs; thumbRotOutUs = thumbRotInUs; thumbRotInUs = t; }
  Wire.begin(21, 22);
  pca.begin(); pca.setOscillatorFrequency(27000000); pca.setPWMFreq(50);
  delay(10);
  for (int f = 0; f < NUM_FINGERS; f++) pca.writeMicroseconds(fingerCh[f], closureToUs(f, 0));
  pca.writeMicroseconds(THUMB_ROT_CH, thumbRotOutUs);
  if (USE_GAS) {
    long sum = 0;
    for (int i = 0; i < 20; i++) { sum += readAveraged(GAS_PIN); delay(50); }
    gasFiltered = sum / 20.0;
    Serial.printf("Gas reading now = %.0f, alarm above %.0f\n", gasFiltered, GAS_ALARM_LEVEL);
  }
  for (int i = 0; i < HIST; i++) { hist[0][i] = 0; hist[1][i] = 0; histTime[i] = 0; }
  setupEspNow();
  Serial.println("Hand ready.");
}

unsigned long lastLoop = 0, lastSend = 0, lastPrint = 0;
void loop() {
  unsigned long now = millis();
  if (now - lastLoop < 20) return;
  lastLoop = now;
  bool linkOk = (now - lastCmdMs) < LINK_TIMEOUT_MS;

  if (USE_FSR) {
    force[0] = 0.4 * readAveraged(FSR_THUMB) + 0.6 * force[0];
    force[1] = 0.4 * readAveraged(FSR_INDEX) + 0.6 * force[1];
  }
  bool gasAlarm = false;
  if (USE_GAS) { gasFiltered = 0.1 * readAveraged(GAS_PIN) + 0.9 * gasFiltered; gasAlarm = gasFiltered > GAS_ALARM_LEVEL; }
  bool contact[2] = { USE_FSR && force[0] > forceContact[0], USE_FSR && force[1] > forceContact[1] };

  bool slip = USE_FSR && (detectSlip(0) || detectSlip(1));
  hist[0][histPos] = force[0]; hist[1][histPos] = force[1]; histTime[histPos] = now;
  histPos = (histPos + 1) % HIST;

  int flexIn[NUM_FINGERS];
  if (linkOk) {
    flexIn[0] = cmd.closure[0]; flexIn[1] = cmd.closure[1]; flexIn[2] = cmd.closure[2];
    flexIn[3] = max((int)cmd.closure[3], (int)cmd.closure[4]);
  } else for (int f = 0; f < NUM_FINGERS; f++) flexIn[f] = 0;

  float target[NUM_FINGERS];
  for (int f = 0; f < NUM_FINGERS; f++) {
    if (OPEN_CLOSE_MODE) {
      if (flexIn[f] >= CLOSE_AT) closedState[f] = true;
      else if (flexIn[f] <= OPEN_AT) closedState[f] = false;
      target[f] = closedState[f] ? 100 : 0;
    } else target[f] = flexIn[f];
  }

  if (linkOk && slip) {
    reflex[0] = min(reflex[0] + REFLEX_STEP, REFLEX_MAX);
    reflex[1] = min(reflex[1] + REFLEX_STEP, REFLEX_MAX);
    slipFlagUntil = now + 400;
  }
  if (target[0] < 20 && target[1] < 20) { reflex[0] = 0; reflex[1] = 0; }
  target[0] += reflex[0]; target[1] += reflex[1];

  if (USE_FSR) for (int s = 0; s < 2; s++) if (force[s] > forceMax[s] && target[s] > position[s]) target[s] = position[s];

  float stepLimit = linkOk ? MAX_STEP : MAX_STEP / 2;
  for (int f = 0; f < NUM_FINGERS; f++) {
    float diff = constrain(target[f], 0, 100) - position[f];
    position[f] += constrain(diff, -stepLimit, stepLimit);
    pca.writeMicroseconds(fingerCh[f], closureToUs(f, position[f]));
  }
  bool oppose = linkOk && position[0] > 50;
  pca.writeMicroseconds(THUMB_ROT_CH, oppose ? thumbRotInUs : thumbRotOutUs);

  if (now - lastSend >= 50) {
    lastSend = now;
    status.contactThumb = contact[0]; status.contactIndex = contact[1];
    status.slip = now < slipFlagUntil; status.gas = gasAlarm;
    status.forceThumb = (uint16_t)force[0]; status.forceIndex = (uint16_t)force[1];
    esp_now_send(broadcastAddr, (uint8_t *)&status, sizeof(status));
  }
  if (now - lastPrint >= 100) {
    lastPrint = now;
    Serial.printf("glove %3d %3d %3d %3d %3d | hand %3.0f %3.0f %3.0f %3.0f | force T %4.0f I %4.0f %s%s| gas %4.0f %s | link %d\n",
      linkOk ? cmd.closure[0] : 0, linkOk ? cmd.closure[1] : 0, linkOk ? cmd.closure[2] : 0,
      linkOk ? cmd.closure[3] : 0, linkOk ? cmd.closure[4] : 0,
      position[0], position[1], position[2], position[3], force[0], force[1],
      (contact[0] || contact[1]) ? "TOUCH " : "", (now < slipFlagUntil) ? "SLIP " : "",
      gasFiltered, gasAlarm ? "ALARM" : "ok", (int)linkOk);
  }
}
