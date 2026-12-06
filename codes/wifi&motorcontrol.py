import network
import socket
import time
from machine import Pin

SSID = "WIFI_ADINIZ"
PASSWORD = "WIFI_SIFRENIZ"

# Motor Pinleri
mA1 = Pin(10, Pin.OUT)
mA2 = Pin(11, Pin.OUT)
mB1 = Pin(12, Pin.OUT)
mB2 = Pin(13, Pin.OUT)

def dur():   mA1.low();  mA2.low();  mB1.low();  mB2.low()
def ileri(): mA1.high(); mA2.low();  mB1.high(); mB2.low()
def geri():  mA1.low();  mA2.high(); mB1.low();  mB2.high()
def sol():   mA1.low();  mA2.high(); mB1.high(); mB2.low()
def sag():   mA1.high(); mA2.low();  mB1.low();  mB2.high()

# Wi-Fi Bağlantısı
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

while not wlan.isconnected():
    time.sleep(0.5)

ip = wlan.ifconfig()[0]
print("Baglandi! Ubuntu terminaline sunu yazin: nc", ip, "1234")

# TCP Soketi (Port 1234)
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('', 1234))
s.listen(1)
dur()

while True:
    conn, addr = s.accept()
    print("Baglanan cihaz:", addr)
    conn.sendall(b"Pico W baglandi. Komutlar: w, s, a, d, x veya herhangi bir veri\n")
    
    try:
        while True:
            veri = conn.recv(1024)
            if not veri:
                break  # Bağlantı koptu
            
            mesaj = veri.decode('utf-8').strip()
            print("Gelen:", mesaj)
            
            if mesaj == "w":
                ileri()
                conn.sendall(b"OK: Ileri\n")
            elif mesaj == "s":
                geri()
                conn.sendall(b"OK: Geri\n")
            elif mesaj == "a":
                sol()
                conn.sendall(b"OK: Sol\n")
            elif mesaj == "d":
                sag()
                conn.sendall(b"OK: Sag\n")
            elif mesaj == "x":
                dur()
                conn.sendall(b"OK: Durdu\n")
            else:
                # Motor komutu degilse gelen veriyi isle/geri bildir
                conn.sendall(("Veri alindi: " + mesaj + "\n").encode('utf-8'))
    except Exception as e:
        print("Hata:", e)
    finally:
        dur()
        conn.close()
        print("Baglanti kapandi, yeni baglanti bekleniyor...")
