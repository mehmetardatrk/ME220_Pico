## Wiring

| L298N Pin | Pico Pin | Description |
|-----------|----------|-------------|
| ENA       | GP12     | Motor A speed (PWM) |
| IN1       | GP10     | Motor A direction |
| IN2       | GP11     | Motor A direction |
| GND       | GND      | Common ground (required) |
| +12V      | External supply + | Motor power |

**Optional: Motor B**

| L298N Pin | Pico Pin | Description |
|-----------|----------|-------------|
| ENB       | GP15     | Motor B speed (PWM) |
| IN3       | GP13     | Motor B direction |
| IN4       | GP14     | Motor B direction |

> **Note:** Remove the ENA/ENB jumpers on the L298N, otherwise PWM speed control will not work. The Pico and the motor supply must share a common GND.
