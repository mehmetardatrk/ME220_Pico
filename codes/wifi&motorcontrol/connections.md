# ME 220 Autonomous Sorting Robot — Raspberry Pi Pico W

100% non-blocking (`ticks_ms()`, IRQ & `select.poll(0)`) MicroPython firmware implementing a **Sense–Compute–Actuate** Finite State Machine (FSM) with **PID heading control**, **HC-SR04 ultrasonic scanning**, **3x IR boundary protection**, and optional **Wi-Fi telemetry / live PID tuning** from an Ubuntu terminal.

## Hardware Requirements

- **Controller:** Raspberry Pi Pico W (or Pico 2 W)
- **Drive:** Dual DC Motor Driver (`L9110S` / `L298N` / `MX1508`) + 2x TT DC Gear Motors
- **Boundary Sensors:** 3x IR Line Sensors (`TCRT5000` or `QTR-1A` — 2x Front, 1x Rear)
- **Orientation (IMU):** 1x `MPU6050` (I2C)
- **Distance Sensor:** 1x `HC-SR04` Ultrasonic Sensor + `1 kΩ` & `2 kΩ` resistors (for 5V-to-3.3V ECHO voltage divider)
- **Power:** 2x 18650 Li-Ion batteries in series (`2S`, 7.4V–8.4V), `MP1584EN` 5V Buck Converter, and `1N5822` (3A) Schottky Diode

## Power Architecture

```text
[ 2S 18650 Pack (7.4V - 8.4V) ]
       │
       ├──► [ Main Switch ] ──► Motor Driver VCC (Motors)
       │
       └──► [ MP1584EN Buck (Set to 5.0V!) ] ──► HC-SR04 VCC
                       │
                       └──► [ 1N5822 Schottky Diode ] ──► Pico VSYS
                            (Silver band toward VSYS)        │
                                                             └──► Pico 3V3(OUT) ──► MPU6050 + 3x IR Sensors
```

> **Important Safety Notes:**
> - **Adjust the Buck Converter to 5.0V** with a multimeter *before* connecting the Pico W.
> - Ensure a **common GND** connecting the battery `-`, motor driver, buck converter, Pico W, and all sensors.
> - Pico GPIO pins are **3.3V logic** (not 5V tolerant). Always use a voltage divider on the HC-SR04 `ECHO` pin (unless using a 3.3V-compatible `HC-SR04P`).

## Wiring & Pinout

### 1. Motor Driver (L9110S — 4x PWM)

| Raspberry Pi Pico W | L9110S Driver | L298N / MX1508 | Notes |
| :--- | :--- | :--- | :--- |
| `GP10` | `A-1A` | `IN1` | Left Motor PWM 1 |
| `GP11` | `A-1B` | `IN2` | Left Motor PWM 2 |
| `GP12` | `B-1A` | `IN3` | Right Motor PWM 1 |
| `GP13` | `B-1B` | `IN4` | Right Motor PWM 2 |
| `GND` | `GND` | `GND` | Common Ground |
| *Not Connected* | `VCC` | `12V` / `VCC` | Direct 2S Battery `+` (7.4V–8.4V) |

- Connect Left TT motor to **Motor A** and Right TT motor to **Motor B**. Swap a motor's two wires if it spins in reverse.

### 2. IR Boundary Sensors (3.3V)

| Raspberry Pi Pico W | IR Sensor Pin | Position / Role |
| :--- | :--- | :--- |
| `GP14` | Front-Left `DO` | Front-Left Boundary Detection |
| `GP15` | Front-Right `DO` | Front-Right Boundary Detection |
| `GP16` | Rear-Center `DO` | Rear Boundary Detection |
| `3V3(OUT)` | All IR `VCC` | 3.3V Sensor Power |
| `GND` | All IR `GND` | Common Ground |

- Mount 5–10 mm above the arena floor. If logic is inverted, toggle `BEYAZ_DEGER` (`0` or `1`) in `main.py`.

### 3. MPU6050 IMU (I2C0 — 3.3V)

| Raspberry Pi Pico W | MPU6050 Pin | Role |
| :--- | :--- | :--- |
| `GP0` | `SDA` | I2C Data |
| `GP1` | `SCL` | I2C Clock |
| `3V3(OUT)` | `VCC` | 3.3V Power |
| `GND` | `GND` | Common Ground |

- Mount flat near the robot's center of mass. If the robot turns opposite to the PID target, negate the return value in `read_gyro_z()`.

### 4. HC-SR04 Ultrasonic Sensor (5V Power / 3.3V Echo)

| Raspberry Pi Pico W | HC-SR04 Pin | Notes |
| :--- | :--- | :--- |
| `GP17` | `TRIG` | Direct connection (3.3V trigger) |
| `GP18` | `ECHO` | **Via 1 kΩ / 2 kΩ voltage divider** |
| *Not Connected* | `VCC` | 5V Buck Converter output |
| `GND` | `GND` | Common Ground |

**ECHO Voltage Divider:**
```text
HC-SR04 ECHO ──[ 1 kΩ ]──┬──► Pico GP18
                         │
                     [ 2 kΩ ]
                         │
                        GND
```

- Mount 4–5 cm above the floor, facing straight ahead to avoid false ground reflections.

## Autonomous Startup Sequence

Save the code as **`main.py`** on the Raspberry Pi Pico W so it runs automatically on power-up without a PC:

1. Place the robot inside the dohyo facing **Right (`R`, 0°)** and turn on power.
2. **`CALIBRATE` (0 – 2.5 s) — Fast LED Blink:** Keep the robot completely still while the MPU6050 calibrates its gyro Z-axis offset.
3. **`WAIT_START` (2.5 – 4.0 s) — Slow LED Blink:** Calibration complete; step back / hands off.
4. **Autonomous Mission (4.0 s+) — Solid LED:** Runs the 100 Hz FSM (`SEARCH` → `APPROACH` → `ALIGN_AND_PUSH` with highest-priority `AVOID_BOUNDARY` override).

## Wi-Fi Telemetry & Live PID Tuning (Ubuntu)

The robot starts autonomously even without Wi-Fi. During testing, set `WIFI_TELEMETRI = True` with your **2.4 GHz** credentials and connect from an Ubuntu terminal:

```bash
nc <PICO_IP_ADDRESS> 1234
```

Live telemetry prints every 250 ms (`ST`, `Dist`, `Yaw/Target`, `IR`). You can tune PID gains on the fly by typing:

| Command | Example | Action |
| :--- | :--- | :--- |
| `kp <value>` | `kp 14.5` | Update Proportional gain (`Kp`) |
| `ki <value>` | `ki 0.0` | Update Integral gain (`Ki`) |
| `kd <value>` | `kd 3.2` | Update Derivative gain (`Kd`) |
| `pid` | `pid` | Print current `Kp`, `Ki`, `Kd` values |

> **Competition Day:** Save your tuned `Kp / Ki / Kd` values into the `pid` dictionary in `main.py` and set `WIFI_TELEMETRI = False`.
