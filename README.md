# Distributed MQTT Remote-Controlled Robot Simulator

Remote controlled robot simulator with automated headlight, push button trigger, 
and potentiometer steering. MQTT allows remote control node to communicate 
movement requested to robot. Robot reports position information back to remote control.

## System Architecture
* **Remote Control (`remote_control.py`):**
  * Polls a push-button throttle and reads a potentiometer via Channel 1 of an **MCP3208** 
      12-bit SPI ADC, quantizing raw `0`–`4095` values into `-13` to `13` steering steps.
  * Optimizes network traffic by publishing MQTT messages only on button state changes or 
      steering updates while active.
  * Subscribes to live robot telemetry and prints formatted `x, y, heading` coordinates 
      to the terminal.
* **Robot Controller (`robot.py`):**
  * Subscribes to remote control commands and maps `-13` to `13` inputs to headings 
      (`-135°` to `135°`), updating 2D `x-y` position (at `0.5 ft/s`) and transmitting 
      telemetry at **10 Hz** while moving.
  * Continuously monitors a photoresistor voltage divider on Channel 0 of the ADC, 
      dimming LED headlight based on light conditions.

## Hardware & Pinout
* **Controller:** Raspberry Pi
* **ADC:** Microchip MCP3208 (12-bit, SPI interface on `CE0` / Pin 24)
* **Inputs:**
  * Breadboard Push Button (throttle)
  * Rotary Potentiometer → MCP3208 `CH1`
  * Photoresistor + 10 kΩ/11 kΩ voltage divider → MCP3208 `CH0`
* **Output (Headlight):** LED + 150 Ω current-limiting resistor driven by a 
    `PSMN2R0-30PL` MOSFET (with 10 kΩ gate pull-down)

### Breadboard Layout
![Breadboard Layout](docs/breadboard_picture.png)
### System Block Diagram
![System Block Diagram](docs/block_diagram.png)

## Prerequisites & Environment
* **OS:** Raspberry Pi OS (developed on a course-provided Linux image)
* **Interfaces Enabled:** SPI (`raspi-config`), Hardware PWM (`/sys/class/pwm/pwmchip0`)
* **Dependencies:** Python 3, `RPi.GPIO`, `spidev`, `paho-mqtt` (`v1.6.1`)

## My Contributions vs. Coursework Context
* **Designed & Implemented:**
  * Built both `remote_control.py` and `robot.py` from scratch under timed exam conditions 
      based on functional specification (no step-by-step lab manual).
  * Designed and implemented Interface Control Document (ICD) for MQTT communication 
      between remote controller and robot. Used the MCP3208 datasheet to add communication
      capability with another channel on `adc_utils.py`.
  * Implemented the ADC quantization math, event-driven MQTT publishing logic, 10 Hz 
      `sin`/`cos` kinematic updates, and automated headlight control.
* **Reused Coursework Drivers:**
  * Utilized the `adc_utils.py` SPI driver developed in prior coursework labs.
  * Utilized the `pwm_utils.py` Hardware PWM driver developed in prior coursework labs.

## Build Instructions
Build circuits as specified in breadboard layout and block diagram. Ensure Hardware 
PWM is enabled for RPi Pin 12 and SPI interface is enabled. Download paho-mqtt from 
GitHub on RPi in `mqtt-fan` directory.

Run `python robot.py <name1> <name2> [ -c | --calibrate ]` on the robot device/terminal, utilizing 
calibration flag if wanting to manually specify brightest and darkest conditions. 
Run `python remote_controller.py <name2> <name1>` on the remote control device/terminal.