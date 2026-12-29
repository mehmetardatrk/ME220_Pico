from machine import Pin, PWM
import time

# Replace these with your servo's empirical limits (in ms)
P_MIN = 0.45
P_MAX = 2.3

servo = PWM(Pin(16))
servo.freq(50)

def move_to_angle(angle):
    # Clamp angle to [-90, 90] degrees for safety
    if angle < -90:
        angle = -90
    elif angle > 90:
        angle = 90

    # Map [-90, 90] degrees to [P_MIN, P_MAX] ms
    pulse_ms = P_MIN + ((angle + 90) / 180.0) * (P_MAX - P_MIN)
    servo.duty_ns(int(pulse_ms * 1_000_000))

print("Protocol Ready! Example: s45:1000,-45:1000,0:2000e")
print("Enter 0 to release the motor.")

while True:
    message = input("Enter command: ").strip()

    if message == "0":
        servo.duty_ns(0)
        print("Motor released.")
        continue

    # Check if the message starts with 's' and ends with 'e'
    if message.startswith("s") and message.endswith("e"):
        # Remove 's' and 'e' markers
        payload = message[1:-1]

        if not payload:
            print("Empty command!")
            continue

        # Split into individual pos:wait pairs
        pairs = payload.split(",")

        for pair in pairs:
            try:
                parts = pair.split(":")
                target_angle = float(parts[0])
                wait_ms = int(parts[1])

                print(f"Moving to {target_angle} deg | Waiting {wait_ms} ms")
                move_to_angle(target_angle)
                time.sleep_ms(wait_ms)

            except (ValueError, IndexError):
                print(f"Skipped invalid pair: {pair}")

        print("Motion sequence completed.")
    else:
        print("Invalid format! Message must start with 's' and end with 'e'.")
