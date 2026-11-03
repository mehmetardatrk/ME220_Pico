from machine import Pin

greenled = Pin(5, Pin.OUT)
redled = Pin(4, Pin.OUT)

greenled.value(1)
redled.value(1)

print("wiring OK")
