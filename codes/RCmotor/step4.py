from machine import Pin, PWM, ADC
import time

# Replace these with the empirical limits found in Step 3 (in ms)
P_MIN = 0.45
P_MAX = 2.3

servo = PWM(Pin(16))
servo.freq(50)

pot = ADC(Pin(26))  # GP26 (ADC0)

print("Potentiometer servo control started...")

while True:
    # Read 16-bit ADC value (0 to 65535)
    pot_value = pot.read_u16()

    # Map potentiometer range to [P_MIN, P_MAX]
    pulse_ms = P_MIN + (pot_value / 65535.0) * (P_MAX - P_MIN)

    # Send PWM signal to servo
    servo.duty_ns(int(pulse_ms * 1_000_000))

    # Small delay to prevent jitter
    time.sleep_ms(20)
