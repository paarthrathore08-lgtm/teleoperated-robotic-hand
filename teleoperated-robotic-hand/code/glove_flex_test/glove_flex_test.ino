// Glove flex sensor test + calibration (ESP32 DevKit V1)
// Each flex sensor: one leg to 3.3V, other leg to its GPIO pin,
// and a 10k resistor from that same GPIO pin to GND.
// Open Serial Monitor at 115200 baud.

const int NUM_FINGERS = 5;
const int flexPins[NUM_FINGERS] = {32, 33, 34, 35, 36};   // thumb, index, middle, ring, little
const char* names[NUM_FINGERS] = {"Thumb", "Index", "Middle", "Ring", "Little"};

int minVal[NUM_FINGERS];   // lowest reading seen
int maxVal[NUM_FINGERS];   // highest reading seen

// Average several readings to reduce ESP32 ADC noise
int readAveraged(int pin) {
  long sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(pin);
    delayMicroseconds(200);
  }
  return sum / 10;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);          // 0 to 4095
  analogSetAttenuation(ADC_11db);    // full 0 to 3.3V range
  for (int i = 0; i < NUM_FINGERS; i++) {
    minVal[i] = 4095;
    maxVal[i] = 0;
  }
  Serial.println("Open and close your hand slowly a few times to calibrate.");
}

void loop() {
  for (int i = 0; i < NUM_FINGERS; i++) {
    int v = readAveraged(flexPins[i]);
    if (v < minVal[i]) minVal[i] = v;
    if (v > maxVal[i]) maxVal[i] = v;

    // 0% = finger straight, 100% = finger fully bent (direction depends on wiring)
    int percent = 0;
    if (maxVal[i] - minVal[i] > 50) {
      percent = map(v, minVal[i], maxVal[i], 0, 100);
    }

    Serial.print(names[i]);
    Serial.print(": ");
    Serial.print(v);
    Serial.print(" (");
    Serial.print(percent);
    Serial.print("%)  ");
  }
  Serial.println();
  delay(100);
}
