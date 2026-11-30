# Teleoperated Robotic Hand

A glove-controlled robotic hand built for the CAD and Simulation Lab project at USAR, GGSIPU. The idea is to handle hazardous materials (chemicals, hot objects) from a distance: you wear the glove, and the robotic hand copies your fingers over a wireless link.

![demo](images/demo.gif)

Full demo video: [media/demo-video.mp4](media/demo-video.mp4)

## What it does

Most glove-controlled hands only copy finger movement. This one adds a few things on top of that:

- Force sensors on the thumb and index fingertips. The hand stops closing if it squeezes too hard, and tightens a bit if the object starts slipping.
- An MQ-135 gas sensor on the wrist that warns if the container being held is leaking.
- Feedback to the operator: the glove vibrates on touch, buzzes on slip, and beeps with an LED on a gas alarm.
- If the wireless link drops, the hand opens on its own.

## How it works

The glove has five flex sensors read by an ESP32. After a quick calibration (open hand, then fist), each finger is mapped to 0-100% and sent to the hand using ESP-NOW about 50 times a second.

The hand has a second ESP32 driving five servos through a PCA9685. The servos pull fishing-line tendons to bend the fingers, and rubber bands pull them back. The ring and little fingers share one servo, and a small servo in the palm swings the thumb in. A finger closes above 70% and opens below 30%, which keeps it from flickering.

![architecture](images/architecture.png)

## Photos

<p>
  <img src="images/full-system.jpg" width="32%">
  <img src="images/hand-isometric.jpg" width="32%">
  <img src="images/glove.jpg" width="32%">
</p>

CAD views: [isometric](images/cad-isometric.png), [front/side/top](images/cad-views.png), [exploded](images/cad-exploded.png)

## Hardware

- 2x ESP32 DevKit V1
- 5x 2.2" flex sensors (with 47k resistors)
- 4x MG90S servos + 1x SG90 (thumb swing)
- PCA9685 servo driver
- 2x FSR402 force sensors (with 47k resistors)
- MQ-135 gas sensor (10k/20k divider on the output)
- Vibration motor, buzzer and LED on the glove (BC547 transistors)
- 2x 18650 cells, 2S BMS, XL4015 buck converter set to 5.1V
- 1000uF capacitor on the servo supply
- 3D printed hand (PLA), braided fishing line for tendons

## Wiring

Glove ESP32:
- Flex sensors (3.3V -> sensor -> pin -> 47k -> GND): thumb 32, index 33, middle 34, ring 35, little 36
- Vibration motor: GPIO 25 (through a BC547)
- Buzzer: GPIO 27 (through a BC547)
- LED: GPIO 14

Hand ESP32:
- PCA9685: SDA 21, SCL 22
- Servos on PCA9685 channels: 0 thumb, 1 index, 2 middle, 3 ring+little, 5 thumb swing
- FSR thumb: GPIO 34, FSR index: GPIO 35
- MQ-135: GPIO 32

Circuit diagrams: [glove](images/glove-circuit.png), [hand](images/hand-circuit.png)

## Running it

1. Install the ESP32 board package and the Adafruit PWM Servo Driver library in Arduino IDE.
2. Upload `code/hand_controller` to the hand ESP32 and `code/glove_controller` to the glove ESP32.
3. If your servos are different, use `code/servo_calibration` first to find each servo's open and closed values, and put them in the hand code.
4. Turn on the hand and give the gas sensor 2-3 minutes to warm up, then press EN.
5. Power the glove and follow the beeps: one beep = hold your hand open, two beeps = make a fist.

## Results

- All five flex sensors gave a range of 1500-2400 ADC counts between open hand and fist.
- The gas sensor reads about 250 in clean air and over 1500 near perfume; the alarm is set at 500.
- With MG90S servos the hand can safely hold objects up to about 100 g.

More details, analysis and graphs are in the [project report](docs/project-report.pdf) and the [data](data) folder.

## Author

Paarth Rathore

B.Tech Automation and Robotics, USAR, GGSIPU East Delhi Campus. Guided by Dr. Amanpreet Singh.

## Credits

The 3D printed hand is based on an open-source design from Instructables. The glove, electronics, code and sensing features were built for this project.

Code is under the MIT License.
