# Vajra

Vajra is adapted from Team Vyadh's IRC26 manual-control stack. It keeps
the ROS 2 Humble packages, keyboard/GCS `String` input, custom joint messages,
launch package, and encoder merger, while replacing Bluetooth/RFCOMM with two
independent USB serial links.

## Hardware

ESP32 1 / Lower Arm:

| Local motor | Function | Pins |
|---|---|---|
| M1 | Turntable / Cytron MD20A | DIR 25, PWM 26 |
| M2 | Shoulder / BTS7960 | RPWM 27, LPWM 14 |
| M3 | Elbow / BTS7960 | RPWM 17, LPWM 16 |

ESP32 2 / Upper Arm:

| Local motor | Function | Pins |
|---|---|---|
| M4 | Wrist pitch / BTS7960 | RPWM 27, LPWM 14 |
| M5 | Differential A / BTS7960 | RPWM 16, LPWM 17 |
| M6 | Differential B / BTS7960 | RPWM 18, LPWM 19 |
| M7 | Gripper / BTS7960 | RPWM 21, LPWM 22 |

Sensors and current inputs are mapped exactly as configured in
`esp32/espA_motors_encoders.cpp` and `esp32/espB_motors_encoders.cpp`.
Telemetry is raw counts/raw ADC where calibration is not supplied.

## ROS 2 build

Requirements: Ubuntu 22.04, ROS 2 Humble, `python3-serial`.

```bash
sudo apt install ros-humble-ros-base python3-serial
mkdir -p ~/vajra_ws/src
cp -a Vajra/src/. ~/vajra_ws/src/
cd ~/vajra_ws
colcon build --symlink-install
source install/setup.bash
```

## One-command local control

From `/home/singh/Vajra`, run:

```bash
./run_vajra.sh
```

Optional arguments are lower-board port, upper-board port, and communication
timeout milliseconds:

```bash
./run_vajra.sh /dev/ttyUSB0 /dev/ttyUSB1 0
```

The script builds the ROS workspace, starts the launch stack, starts the local
web control server, and opens `http://127.0.0.1:8088/` in a browser. Stop the
script with Ctrl+C to end the launch.

## USB setup

Set each ESP32 to a stable port in the launch or in
`src/arm_bringup/config/vajra.yaml`. Prefer `/dev/serial/by-id/...` once the
device exposes a stable ID. Identity is verified in protocol; port enumeration
order is never used as board identity.

```bash
ros2 launch arm_bringup arm.launch.py \
  lower_serial_port:=/dev/ttyUSB0 \
  upper_serial_port:=/dev/ttyUSB1
```

## ESP32 flashing

Arduino CLI compile checks were run with:

```bash
arduino-cli compile --fqbn esp32:esp32:esp32 esp32/espA_motors_encoders.cpp
arduino-cli compile --fqbn esp32:esp32:esp32 esp32/espB_motors_encoders.cpp
```

Flash each board while discharging motor power. Adjust the actual USB port,
and do not change GPIO assignments without hardware approval:

```bash
arduino-cli upload --fqbn esp32:esp32:esp32 \
  -p /dev/ttyUSB0 esp32/espA_motors_encoders.cpp

arduino-cli upload --fqbn esp32:esp32:esp32 \
  -p /dev/ttyUSB1 esp32/espB_motors_encoders.cpp
```

## Keyboard control

```bash
ros2 run test_pubsub keyboard_teleop
```

Existing key groups:

| Key | Axis |
|---|---|
| q/e | Turntable |
| i/k | Shoulder |
| o/l | Elbow |
| t/g | Wrist pitch |
| y/h | Wrist yaw |
| u/j | Wrist roll |
| r/f | Gripper |
| x | Explicit stop |

For a combined wrist command, publish signed PWM values as a single
`String`, for example:

```text
yaw=100,roll=40
```

The upper-arm writer mixes it to `M5 = yaw + roll` and `M6 = yaw - roll`.
Output limiting scales both values by the same factor. M5 and M6 are never
published as independent logical joints.

## Safety and unresolved settings

- Motion is disabled until both boards report the verified identity.
- Invalid/partial/wrong-board packets are ignored.
- Startup and reconnect send zero PWM; the host repeats a stop until fresh
  commands arrive.
- `communication_timeout_ms` is `0` in the supplied configuration; it is TBD
  and must not be enabled without a reviewed threshold.
- GPIO14 has boot-pulse risk. External pull-down/wiring review is required.
  R_EN/L_EN wiring is TBD.
- Encoder output types and 3.3 V compatibility are TBD.
- CPR/gear-ratio angle conversion is disabled.
- ACS712 details are TBD; upper-arm telemetry reports raw ADC.
- Motor polarity and joint limits are TBD.
- Software stop and watchdog are not substitutes for a physical emergency
  stop.
