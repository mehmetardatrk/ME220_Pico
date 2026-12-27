## Hardware Connections (Raspberry Pi Pico W)

> **Warning:** Do not power the RC servo directly from the Pico's 3.3V or VBUS pins to avoid voltage drops or board damage. Use an external 5V power supply (e.g., a 7805 voltage regulator with a >7V source) and ensure a **common ground (GND)** between the external supply, the servo, and the Pi Pico W.

### Wiring Table

| Component | Component Pin | Connected To |
| :--- | :--- | :--- |
| **7805 Regulator** | Pin 1 (Input - Left) | External Power Supply (`>7V`, e.g., 9V battery `+`) |
| **7805 Regulator** | Pin 2 (GND - Middle) | Common `GND` (Power Supply `-`, Servo `GND`, Pico `GND`) |
| **7805 Regulator** | Pin 3 (Output - Right) | Servo Motor `5V` (Red / Middle wire) |
| **RC Servo Motor** | Signal (Yellow / Orange / White) | Pi Pico W `GP15` (Physical Pin 20) |
| **RC Servo Motor** | VCC / Power (Red / Middle) | 7805 `5V` Output |
| **RC Servo Motor** | GND (Brown / Black) | Common `GND` |
| **Potentiometer** | Outer Pin 1 | Pi Pico W `3V3(OUT)` (Physical Pin 36) |
| **Potentiometer** | Middle Pin (Wiper) | Pi Pico W `GP26 / ADC0` (Physical Pin 31) |
| **Potentiometer** | Outer Pin 2 | Pi Pico W `GND` (Physical Pin 38) |
