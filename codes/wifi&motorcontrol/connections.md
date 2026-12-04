# Raspberry Pi Pico W — Wi-Fi Motor & IR Sensor Control (TCP Socket)

Lightweight, 100% non-blocking (`ticks_ms()` & `select.poll(0)`) MicroPython TCP server for controlling dual TT DC motors, reading 3x IR boundary sensors, and receiving telemetry/text data over Wi-Fi directly from an Ubuntu terminal using `netcat`.

## Hardware Requirements

- Raspberry Pi Pico W (or Pico 2 W)
- Dual DC Motor Driver (L9110S / L298N / MX1508)
- 2x TT DC Gear Motors
- 3x IR Line Sensors (TCRT5000 or QTR-1A — 2x Front, 1x Rear)
- External Power Supply (e.g., 4x AA Batteries / 6V or 2S 18650)

## Wiring

> **Important:**
> - Do **not** power the motor driver from the Pico's `3V3` pin. Use an external power source for the driver and ensure a **common GND** between the Pico W, motor driver, IR sensors, and battery pack.
> - Pico GPIO pins are **3.3V logic** (not 5V tolerant). Power the IR sensors from the Pico's `3V3(OUT)` pin.

### Motor Driver Connections

| Raspberry Pi Pico W | L9110S Driver | L298N / MX1508 | Notes |
| :--- | :--- | :--- | :--- |
| `GP10` | `A-1A` | `IN1` | Left Motor Control 1 |
| `GP11` | `A-1B` | `IN2` | Left Motor Control 2 |
| `GP12` | `B-1A` | `IN3` | Right Motor Control 1 |
| `GP13` | `B-1B` | `IN4` | Right Motor Control 2 |
| `GND` | `GND` | `GND` | Common ground with battery `-` |
| *Not Connected* | `VCC` | `12V` / `VCC` | External battery `+` |

- Connect the Left TT motor to **Motor A** terminals and the Right TT motor to **Motor B** terminals.
- If a motor spins in reverse, swap its two wires on the terminal block.

### IR Sensor Connections

| Raspberry Pi Pico W | IR Sensor Pin | Position / Role |
| :--- | :--- | :--- |
| `GP14` | Front-Left `DO` | Front-Left Boundary Detection |
| `GP15` | Front-Right `DO` | Front-Right Boundary Detection |
| `GP16` | Rear-Center `DO` | Rear Boundary Detection |
| `3V3(OUT)` | All IR `VCC` | 3.3V Sensor Power |
| `GND` | All IR `GND` | Common Ground |

- Mount the IR sensors 5–10 mm above the ground.
- Adjust the onboard potentiometer on each TCRT5000 module so it cleanly distinguishes between the black surface and the white boundary line (if logic is inverted, update `BEYAZ_DEGER` in `main.py`).

## Setup

1. Flash **MicroPython** firmware onto your Raspberry Pi Pico W.
2. Update `SSID` and `PASSWORD` in `main.py` with your **2.4 GHz** Wi-Fi credentials.
3. Upload and run the script via Thonny IDE or `mpremote`.
4. Note the IP address printed in the console (e.g., `192.168.1.50`).

## Terminal Connection (Ubuntu)

Connect to the Pico W TCP server on port `1234` using `netcat`:

```bash
nc <PICO_IP_ADDRESS> 1234
```

Example:
```bash
nc 192.168.1.50 1234
```

Press `Ctrl + C` to disconnect. Motors automatically stop when the connection closes.

## Commands

Type a command and press `Enter`:

| Command | Action |
| :--- | :--- |
| `w` | Move Forward (blocked if front IR detects white line) |
| `s` | Move Backward (blocked if rear IR detects white line) |
| `a` | Turn Left |
| `d` | Turn Right |
| `x` | Stop Motors |
| `r` | Read current IR sensor states (`1` = white line, `0` = black surface) |
| `k` | Toggle automatic boundary protection ON/OFF |
| `<any text>` | Sends custom string data to Pico W |
