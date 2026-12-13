from machine import Pin  # GPIO pin control
import time              # Delay and timer functions

# Define 8 LED pins (GP0 = Player 1 side, GP7 = Player 2 side)
leds = [
    Pin(0, Pin.OUT), Pin(1, Pin.OUT), Pin(2, Pin.OUT), Pin(3, Pin.OUT),
    Pin(4, Pin.OUT), Pin(5, Pin.OUT), Pin(6, Pin.OUT), Pin(7, Pin.OUT)
]

btn1 = Pin(13, Pin.IN, Pin.PULL_DOWN)  # Button 1 (Player 1) on GP13
btn2 = Pin(14, Pin.IN, Pin.PULL_DOWN)  # Button 2 (Player 2) on GP14

# Interrupt flags and debounce timers
flag1 = False
flag2 = False
last1 = 0
last2 = 0

# ISR for Button 1 (150ms debounce)
def isr1(pin):
    global flag1, last1
    now = time.ticks_ms()
    if now - last1 > 150:
        flag1 = True
        last1 = now

# ISR for Button 2 (150ms debounce)
def isr2(pin):
    global flag2, last2
    now = time.ticks_ms()
    if now - last2 > 150:
        flag2 = True
        last2 = now

# Attach rising-edge interrupts (0 -> 1 on press)
btn1.irq(trigger=Pin.IRQ_RISING, handler=isr1)
btn2.irq(trigger=Pin.IRQ_RISING, handler=isr2)

# Display an 8-bit number (0-255) on LEDs using bitshift and bitwise AND
def show(num):
    for i in range(8):
        leds[i].value((num >> i) & 1)

# Main game function
def game_of_leds():
    global flag1, flag2
    flag1, flag2 = False, False    # Clear any old button presses
    score1, score2 = 0, 0          # Player scores
    p1, p2 = 0, 0                  # Active shots (0 = no shot)

    print("\n--- GAME OF LEDs STARTED (First to 5 wins) ---")
    show(0)

    while score1 < 5 and score2 < 5:
        # Check Player 1 button
        if flag1:
            flag1 = False
            if p1 > 0:             # Double firing penalty
                score2 += 2
                p1, p2 = 0, 0
                print("PENALTY! P1 double fired! P2 +2 | Score:", score1, "-", score2)
            else:
                p1 = 1             # Start shot at LED 0
                if p2 == 0:
                    print("P1 fired! Warning: P2 is unprotected!")

        # Check Player 2 button
        if flag2:
            flag2 = False
            if p2 > 0:             # Double firing penalty
                score1 += 2
                p1, p2 = 0, 0
                print("PENALTY! P2 double fired! P1 +2 | Score:", score1, "-", score2)
            else:
                p2 = 128           # Start shot at LED 7
                if p1 == 0:
                    print("P2 fired! Warning: P1 is unprotected!")

        show(p1 | p2)              # Show both shots using bitwise OR
        time.sleep_ms(80)          # Fast shot movement speed

        # Check if shots clashed before moving
        if p1 > 0 and p2 > 0 and p1 >= p2:
            p1, p2 = 0, 0
            print("CLASH! Shots cancelled. No points.")
            continue

        # Move Player 1 shot left (or score if it reached LED 7)
        if p1 == 128:
            score1 += 1
            p1 = 0
            print("HIT! P1 +1 | Score:", score1, "-", score2)
        elif p1 > 0:
            p1 = p1 << 1

        # Move Player 2 shot right (or score if it reached LED 0)
        if p2 == 1:
            score2 += 1
            p2 = 0
            print("HIT! P2 +1 | Score:", score1, "-", score2)
        elif p2 > 0:
            p2 = p2 >> 1

        # Check if shots clashed or crossed after moving
        if p1 > 0 and p2 > 0 and p1 >= p2:
            p1, p2 = 0, 0
            print("CLASH! Shots cancelled. No points.")

    # Declare winner and turn off LEDs
    if score1 >= 5:
        print("WINNER: Player 1!\n")
    else:
        print("WINNER: Player 2!\n")
    show(0)

# Main menu loop (returns here after each game)
while True:
    print("=== GAME OF LEDs ===")
    print("1 | Start Game")
    choice = input("Choice: ")

    if choice == "1":
        game_of_leds()
    else:
        print("Invalid choice! Press 1 to start.\n")
