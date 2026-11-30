// Servo calibration tool (5 servos): 0 thumb, 1 index, 2 middle, 3 ring+little, 5 thumb swing
// Keys: 0-3/5 select, + / - move 50 us, o save open, c save closed, t test, p print values
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
Adafruit_PWMServoDriver pca = Adafruit_PWMServoDriver(0x40);
const int chans[5] = {0, 1, 2, 3, 5};
const char* names[5] = {"Thumb", "Index", "Middle", "Ring+Little", "Thumb swing"};
int pos[5] = {1500, 1500, 1500, 1500, 1500}, openUs[5] = {0}, closUs[5] = {0}, sel = 0;
void moveTo(int i, int us) { us = constrain(us, 500, 2500); pos[i] = us; pca.writeMicroseconds(chans[i], us); Serial.printf("%s -> %d\n", names[i], us); }
void moveSlow(int i, int a, int b) { int s = (b > a) ? 10 : -10; for (int u = a; (s > 0) ? u <= b : u >= b; u += s) { pca.writeMicroseconds(chans[i], u); delay(12); } pos[i] = b; }
void setup() {
  Serial.begin(115200); Wire.begin(21, 22);
  pca.begin(); pca.setOscillatorFrequency(27000000); pca.setPWMFreq(50); delay(10);
  for (int i = 0; i < 5; i++) pca.writeMicroseconds(chans[i], 1500);
  Serial.println("0-3,5 select | +/- move | o open | c closed | t test | p print");
}
void loop() {
  if (!Serial.available()) return;
  char k = Serial.read();
  if (k >= '0' && k <= '3') sel = k - '0'; else if (k == '5') sel = 4;
  else if (k == '+') moveTo(sel, pos[sel] + 50); else if (k == '-') moveTo(sel, pos[sel] - 50);
  else if (k == 'o') openUs[sel] = pos[sel]; else if (k == 'c') closUs[sel] = pos[sel];
  else if (k == 't' && openUs[sel] && closUs[sel]) { moveSlow(sel, openUs[sel], closUs[sel]); delay(400); moveSlow(sel, closUs[sel], openUs[sel]); }
  else if (k == 'p') {
    Serial.printf("int servoOpenUs[4]   = {%d, %d, %d, %d};\n", openUs[0], openUs[1], openUs[2], openUs[3]);
    Serial.printf("int servoClosedUs[4] = {%d, %d, %d, %d};\n", closUs[0], closUs[1], closUs[2], closUs[3]);
    Serial.printf("int thumbRotOutUs = %d; int thumbRotInUs = %d;\n", openUs[4], closUs[4]);
  }
}
