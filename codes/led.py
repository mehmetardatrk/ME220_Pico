from machine import Pin

greenled = Pin(5, Pin.OUT)
redled = Pin(4, Pin.OUT)

greenled.value(1)
redled.value(1)

**********
from machine import Pin
import time

# Kullanılacak GPIO pinlerini listele
pin_listesi = [0, 1, 2, 3, 4, 5, 6, 7]
ledler = [Pin(pin, Pin.OUT) for pin in pin_listesi]

while True:
    # İleri doğru kayma
    for led in ledler:
        led.value(1)
        time.sleep(0.08)
        led.value(0)
        
    # Geri doğru kayma
    for led in reversed(ledler[1:-1]):
        led.value(1)
        time.sleep(0.08)
        led.value(0)

