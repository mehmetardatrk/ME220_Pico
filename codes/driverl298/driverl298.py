from machine import Pin, PWM
from time import sleep

# Motor A
in1 = Pin(10, Pin.OUT)
in2 = Pin(11, Pin.OUT)
ena = PWM(Pin(12))
ena.freq(1000)

def forward(speed):
    in1.value(1)
    in2.value(0)
    ena.duty_u16(speed)      # 0 - 65535

def backward(speed):
    in1.value(0)
    in2.value(1)
    ena.duty_u16(speed)

def stop():
    in1.value(0)
    in2.value(0)
    ena.duty_u16(0)

while True:
    forward(40000)
    sleep(2)
    stop()
    sleep(1)
    backward(40000)
    sleep(2)
    stop()
    sleep(1)
