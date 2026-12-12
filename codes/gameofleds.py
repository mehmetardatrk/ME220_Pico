from machine import Pin  # GPIO pin control
import time              # Delay functions

# Define 8 LED pins (GP0 = left/Player 1 side, GP7 = right/Player 2 side)
leds = [
    Pin(0, Pin.OUT), Pin(1, Pin.OUT), Pin(2, Pin.OUT), Pin(3, Pin.OUT),
    Pin(4, Pin.OUT), Pin(5, Pin.OUT), Pin(6, Pin.OUT), Pin(7, Pin.OUT)
]

btn1 = Pin(13, Pin.IN, Pin.PULL_DOWN)  # Button 1 (Player 1) on GP13
btn2 = Pin(14, Pin.IN, Pin.PULL_DOWN)  # Button 2 (Player 2) on GP14

# Display an 8-bit number (0-255) on the LEDs in binary
def show(num):
    for i in range(8):
        leds[i].value((num >> i) & 1)  # Shift right by i and mask with AND 1

# Wait until button 1 is released (software debounce)
def wait_release():
    time.sleep_ms(20)
    while btn1.value() == 1:
        pass
    time.sleep_ms(20)

# Mode 1 & Mode 2: Running lights (with optional pause/resume)
def running(use_btn):
    val = 1
    direction = 1

    while True:
        show(val)
        if direction == 1:
            val = val << 1
        else:
            val = val >> 1

        if val == 128:
            direction = 0
        if val == 1:
            direction = 1

        time.sleep_ms(120)

        if use_btn:
            if btn1.value() == 1:
                wait_release()
                while btn1.value() == 0:
                    pass
                wait_release()

# Mode 6 (Lab 3): Game of LEDs
def game_of_leds():
    score1 = 0           # Player 1 score
    score2 = 0           # Player 2 score
    p1_shot = 0          # Player 1 active shot (0 = no shot)
    p2_shot = 0          # Player 2 active shot (0 = no shot)
    prev_b1 = 0          # Previous state of Button 1
    prev_b2 = 0          # Previous state of Button 2
    step_timer = 0       # Controls shot movement speed

    print("\n--- GAME OF LEDs STARTED ---")
    print("First to 5 points wins! Score: P1 = 0 | P2 = 0")
    show(0)

    while True:
        # Read current button states
        b1 = btn1.value()
        b2 = btn2.value()

        # Check if Player 1 just pressed Button 1
        if b1 == 1 and prev_b1 == 0:
            if p1_shot > 0:  # Double firing penalty
                score2 = score2 + 2
                p1_shot = 0
                p2_shot = 0
                print("PENALTY! Player 1 double fired! Player 2 gets +2 points.")
                print("Score -> Player 1:", score1, "| Player 2:", score2)
            else:
                p1_shot = 1  # Start shot at LED 0 (00000001)
                if p2_shot == 0:
                    print("Player 1 fired! Warning: Player 2 is unprotected!")

        # Check if Player 2 just pressed Button 2
        if b2 == 1 and prev_b2 == 0:
            if p2_shot > 0:  # Double firing penalty
                score1 = score1 + 2
                p1_shot = 0
                p2_shot = 0
                print("PENALTY! Player 2 double fired! Player 1 gets +2 points.")
                print("Score -> Player 1:", score1, "| Player 2:", score2)
            else:
                p2_shot = 128  # Start shot at LED 7 (10000000)
                if p1_shot == 0:
                    print("Player 2 fired! Warning: Player 1 is unprotected!")

        # Save button states for next loop
        prev_b1 = b1
        prev_b2 = b2

        # Move shots every 150 ms (15 x 10ms)
        step_timer = step_timer + 1
        if step_timer >= 15:
            step_timer = 0

            p1_active = p1_shot > 0
            p2_active = p2_shot > 0

            # Move active shots towards the opponent
            if p1_active:
                p1_shot = p1_shot << 1
            if p2_active:
                p2_shot = p2_shot >> 1

            # Check if shots clashed (met on same LED or crossed each other)
            if p1_active and p2_active and p1_shot >= p2_shot:
                p1_shot = 0
                p2_shot = 0
                print("CLASH! Shots cancelled each other. No points awarded.")
            else:
                # Check if Player 1's shot reached Player 2's end (passed 128)
                if p1_shot > 128:
                    score1 = score1 + 1
                    p1_shot = 0
                    print("HIT! Player 1 scored +1 point!")
                    print("Score -> Player 1:", score1, "| Player 2:", score2)

                # Check if Player 2's shot reached Player 1's end (dropped to 0)
                if p2_active and p2_shot == 0:
                    score2 = score2 + 1
                    print("HIT! Player 2 scored +1 point!")
                    print("Score -> Player 1:", score1, "| Player 2:", score2)

        # Show both shots on LEDs using bitwise OR
        show(p1_shot | p2_shot)

        # Check winning condition (5 points)
        if score1 >= 5:
            print("WINNER: Player 1 wins the game!\n")
            show(0)
            return  # Go back to main menu
        if score2 >= 5:
            print("WINNER: Player 2 wins the game!\n")
            show(0)
            return  # Go back to main menu

        time.sleep_ms(10)  # Short delay for responsive buttons

# Main menu loop
while True:
    print("Enter:")
    print("1 | for | running lights")
    print("2 | for | running lights with pause and resume")
    print("3 | for | binary count up on timer")
    print("4 | for | binary count up on button")
    print("5 | for | binary display of numbers [0-255]")
    print("6 | for | Game of LEDs")

    choice = input("Choice: ")

    if choice == "1":
        running(False)

    elif choice == "2":
        running(True)

    elif choice == "3":
        count = 0
        while True:
            show(count)
            print("Current count is", count)
            time.sleep_ms(200)
            count = count + 1
            if count > 255:
                count = 0

    elif choice == "4":
        count = 0
        show(count)
        while True:
            if btn1.value() == 1:
                wait_release()
                count = count + 1
                if count > 255:
                    count = 0
                show(count)
                print("Current count is", count)

    elif choice == "5":
        while True:
            text = input("Enter a number [0-255]: ")
            if text.isdigit() and 0 <= int(text) <= 255:
                show(int(text))
            else:
                print("Invalid number! Keeping old display.")

    elif choice == "6":
        game_of_leds()

    else:
        print("Invalid choice! Please enter 1 to 6.\n")
