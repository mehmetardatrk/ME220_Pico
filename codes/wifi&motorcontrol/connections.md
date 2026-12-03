# Raspberry Pi Pico W — Wi-Fi Motor Control (TCP Socket)

Lightweight MicroPython TCP server for controlling dual TT DC motors and receiving telemetry/text data over Wi-Fi directly from an Ubuntu terminal using `netcat`.

## Hardware Requirements

- Raspberry Pi Pico W (or Pico 2 W)
- Dual DC Motor Driver (L9110S / L298N / MX1508)
- 2x TT DC Gear Motors
- External Power Supply (e.g., 4x AA Batteries / 6V)

## Wiring

> **Important:** Do not power the motor driver from the Pico's `3V3` pin. Use an external power source for the driver and ensure a **common GND** between the Pico W, the motor driver, and the battery pack.

| Raspberry Pi Pico W | L9110S Driver | L298N / MX1508 | Notes |
| :--- | :--- | :--- | :--- |
| `GP10` | `A-1A` | `IN1` | Left Motor Control 1 |
| `GP11` | `A-1B` | `IN2` | Left Motor Control 2 |
| `GP12` | `B-1A` | `IN3` | Right Motor Control 1 |
| `GP13` | `B-1B` | `IN4` | Right Motor Control 2 |
| `GND` | `GND` | `GND` | Common ground with battery `-` |
| *Not Connected* | `VCC` | `12V` / `VCC` | External battery `+` (6V) |

- Connect the Left TT motor to **Motor A** terminals and the Right TT motor to **Motor B** terminals.
- If a motor spins in reverse, swap its two wires on the terminal block.

## Setup

1. Flash **MicroPython** firmware onto your Raspberry Pi Pico W.
2. Update `SSID` and `PASSWORD` in `main.py` with your **2.4 GHz** Wi-Fi credentials.
3. Upload and run the script via Thonny IDE or `mpremote`.
4. Note the IP address printed in the console (e.g., `192.168.1.50`).

## Terminal Connection (Ubuntu)

Connect to the Pico W TCP server on port `1234` using `netcat`:

```bash
nc <PICO_IP_ADDRESS> 1234
