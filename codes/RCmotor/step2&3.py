from machine import Pin, PWM

# Initialize PWM on GP15 at 50 Hz (20 ms period)
servo = PWM(Pin(15))
servo.freq(50)

print("RC Servo Calibration")
print("Enter pulse width in ms (e.g., 1.5). Enter 0 to release the motor.")

while True:
    try:
        user_input = input("Pulse width (ms) or 0: ").strip()
        pulse_ms = float(user_input)

        if pulse_ms == 0:
            # Stop PWM signal to release the servo
            servo.duty_ns(0)
            print("Motor released.")
        elif 0.3 <= pulse_ms <= 3.0:
            # Convert milliseconds to nanoseconds and apply to PWM
            servo.duty_ns(int(pulse_ms * 1_000_000))
            print(f"Applied pulse width: {pulse_ms} ms")
        else:
            print("Value out of safe test range! Try between 0.3 and 3.0 ms.")

    except ValueError:
        print("Invalid input! Please enter a number (e.g., 1.5 or 0).")
