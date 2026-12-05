# ME 220 Lab 2 - Introduction to Raspberry Pi Pico
# 8 LEDs are connected to GP0 (LSB) through GP7 (MSB).
# 1 Push Button is connected between GP15 and 3.3V using the internal pull-down resistor.

from machine import Pin
import time

# Define the 8 LED pins directly in a list (GP0 = LSB, GP7 = MSB)
leds = [
    Pin(0, Pin.OUT), Pin(1, Pin.OUT), Pin(2, Pin.OUT), Pin(3, Pin.OUT),
    Pin(4, Pin.OUT), Pin(5, Pin.OUT), Pin(6, Pin.OUT), Pin(7, Pin.OUT)
]

# Set up the button on GP15 with internal pull-down (0 = not pressed, 1 = pressed)
btn = Pin(15, Pin.IN, Pin.PULL_DOWN)


# Function 1: Display any number (0-255) on the 8 LEDs in binary
def show(num):
    for i in range(8):
        # Shift 'num' right by 'i' bits and use bitwise AND (& 1) to get that bit
        leds[i].value((num >> i) & 1)


# Function 2: Wait until the button is released (prevents bouncing/double clicks)
def wait_release():
    time.sleep_ms(20)          # Small delay for press bounce
    while btn.value() == 1:    # Wait here while button is held down (HIGH)
        pass
    time.sleep_ms(20)          # Small delay for release bounce


# Function 3: Mode 1 and Mode 2 (Running lights, with optional pause/resume button)
def running(use_btn):
    val = 1          # Start with the first LED on (binary 00000001)
    direction = 1    # 1 means shift left, 0 means shift right

    while True:
        show(val)
        if direction == 1:
            val = val << 1   # Bitshift left to move to the next LED
        else:
            val = val >> 1   # Bitshift right to move back

        # Change direction when we hit the last LED (128) or first LED (1)
        if val == 128:
            direction = 0
        if val == 1:
            direction = 1

        time.sleep_ms(120)   # Speed of the running lights

        # For Mode 2: if button is pressed, pause until it is pressed again
        if use_btn:
            if btn.value() == 1:
                wait_release()          # Wait for the pause press to be released
                while btn.value() == 0: # Stay paused until button is pressed again
                    pass
                wait_release()          # Wait for the resume press to be released


# Main program: Show menu and ask for user choice
while True:
    print("Enter:")
    print("1 | for | running lights")
    print("2 | for | running lights with pause and resume")
    print("3 | for | binary count up on timer")
    print("4 | for | binary count up on button")
    print("5 | for | binary display of numbers [1-255]")

    choice = input("Choice: ")

    # Mode 1: Running lights
    if choice == "1":
        running(False)

    # Mode 2: Running lights with pause and resume
    elif choice == "2":
        running(True)

    # Mode 3: Binary count up on timer (every 200 ms)
    elif choice == "3":
        count = 0
        while True:
            show(count)
            print("Current count is", count)
            time.sleep_ms(200)
            count = count + 1
            if count > 255:      # Roll back to 0 after 255
                count = 0

    # Mode 4: Binary count up on button press and release
    elif choice == "4":
        count = 0
        show(count)              # Start from 0
        while True:
            if btn.value() == 1: # If button is pressed (HIGH)
                wait_release()   # Wait until it is released
                count = count + 1
                if count > 255:  # Roll back to 0 after 255
                    count = 0
                show(count)
                print("Current count is", count)

    # Mode 5: Binary display of numbers [1-255]
    elif choice == "5":
        while True:
            text = input("Enter a number [1-255]: ")
            # Check if the input is a valid number in range
            if text.isdigit() and 1 <= int(text) <= 255:
                show(int(text))  # Update LEDs
            else:
                print("Invalid number! Keeping old display.")

    # Handle invalid menu choice
    else:
        print("Invalid choice! Please enter 1 to 5.\n")