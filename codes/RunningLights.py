from machine import Pin
import time

leds = [
    Pin(0, Pin.OUT), Pin(1, Pin.OUT), Pin(2, Pin.OUT), Pin(3, Pin.OUT),
    Pin(4, Pin.OUT), Pin(5, Pin.OUT), Pin(6, Pin.OUT), Pin(7, Pin.OUT)
]

btn = Pin(15, Pin.IN, Pin.PULL_DOWN)

def show(num):
    for i in range(8):
        
        leds[i].value((num >> i) & 1)

def wait_release():
    time.sleep_ms(20)          
    while btn.value() == 1:    
        pass
    time.sleep_ms(20)          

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
            if btn.value() == 1:
                wait_release()          
                while btn.value() == 0: 
                    pass
                wait_release()          

while True:
    print("Enter:")
    print("1 | for | running lights")
    print("2 | for | running lights with pause and resume")
    print("3 | for | binary count up on timer")
    print("4 | for | binary count up on button")
    print("5 | for | binary display of numbers [1-255]")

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
            if btn.value() == 1: 
                wait_release()   
                count = count + 1
                if count > 255:  
                    count = 0
                show(count)
                print("Current count is", count)

    elif choice == "5":
        while True:
            text = input("Enter a number [1-255]: ")
            
            if text.isdigit() and 1 <= int(text) <= 255:
                show(int(text))  # Update LEDs
            else:
                print("Invalid number! Keeping old display.")

    else:
        print("Invalid choice! Please enter 1 to 5.\n")
