import network
import socket
import select
import time
from machine import Pin

# --- Wi-Fi Ayarları ---
SSID = "WIFI_ADINIZ"
PASSWORD = "WIFI_SIFRENIZ"

# --- IR Sensör Kalibrasyonu ---
# Beyaz çizgide 0 (LOW) veren TCRT5000 modülleri için 0, tersi için 1 yapın.
BEYAZ_DEGER = 0

# --- Motor Pinleri ---
mA1 = Pin(10, Pin.OUT)
mA2 = Pin(11, Pin.OUT)
mB1 = Pin(12, Pin.OUT)
mB2 = Pin(13, Pin.OUT)

# --- IR Sensör Pinleri ---
ir_fl = Pin(14, Pin.IN)  # Ön Sol
ir_fr = Pin(15, Pin.IN)  # Ön Sağ
ir_bk = Pin(16, Pin.IN)  # Arka Orta

# --- Sistem Durum Değişkenleri ---
sensor = {"fl": False, "fr": False, "bk": False}
onceki_ir = (False, False, False)
hareket_yonu = "DUR"
sinir_koruma = True

# --- Ağ Değişkenleri ---
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

poller = select.poll()
server = None
conn = None
server_hazir = False

def terminale_yaz(metin):
    global conn
    if conn:
        try:
            conn.sendall((metin + "\n").encode("utf-8"))
        except OSError:
            pass

def baglantiyi_kapat():
    global conn, hareket_yonu
    hareket_yonu = "DUR"
    if conn:
        try:
            poller.unregister(conn)
        except OSError:
            pass
        conn.close()
        conn = None
    print("Baglanti kapandi.")

# --- 1. SENSE (ALGILA) ---
def sense():
    sensor["fl"] = (ir_fl.value() == BEYAZ_DEGER)
    sensor["fr"] = (ir_fr.value() == BEYAZ_DEGER)
    sensor["bk"] = (ir_bk.value() == BEYAZ_DEGER)

# --- 2. COMPUTE (HESAPLA) ---
def compute():
    global onceki_ir, hareket_yonu
    fl, fr, bk = sensor["fl"], sensor["fr"], sensor["bk"]

    # IR durumu değiştiyse terminale bildir
    if (fl, fr, bk) != onceki_ir:
        onceki_ir = (fl, fr, bk)
        if fl or fr or bk:
            terminale_yaz(f"[IR UYARI] OnSol:{int(fl)} OnSag:{int(fr)} Arka:{int(bk)}")

    # Sınır koruma (Override)
    if sinir_koruma:
        if (fl or fr) and hareket_yonu == "ILERI":
            hareket_yonu = "DUR"
            terminale_yaz("ACIL DURUS: On sensor beyaz cizgi gordu!")
        elif bk and hareket_yonu == "GERI":
            hareket_yonu = "DUR"
            terminale_yaz("ACIL DURUS: Arka sensor beyaz cizgi gordu!")

# --- 3. ACTUATE (HAREKETE GEÇ) ---
def actuate():
    if hareket_yonu == "ILERI":
        mA1.high(); mA2.low();  mB1.high(); mB2.low()
    elif hareket_yonu == "GERI":
        mA1.low();  mA2.high(); mB1.low();  mB2.high()
    elif hareket_yonu == "SOL":
        mA1.low();  mA2.high(); mB1.high(); mB2.low()
    elif hareket_yonu == "SAG":
        mA1.high(); mA2.low();  mB1.low();  mB2.high()
    else:
        mA1.low();  mA2.low();  mB1.low();  mB2.low()

def komut_isle(mesaj):
    global hareket_yonu, sinir_koruma
    fl, fr, bk = sensor["fl"], sensor["fr"], sensor["bk"]

    if mesaj == "w":
        if sinir_koruma and (fl or fr):
            terminale_yaz("ENGEL: On tarafta beyaz cizgi var, ileri gidilemez!")
        else:
            hareket_yonu = "ILERI"
            terminale_yaz("OK: Ileri")
    elif mesaj == "s":
        if sinir_koruma and bk:
            terminale_yaz("ENGEL: Arka tarafta beyaz cizgi var, geri gidilemez!")
        else:
            hareket_yonu = "GERI"
            terminale_yaz("OK: Geri")
    elif mesaj == "a":
        hareket_yonu = "SOL"
        terminale_yaz("OK: Sol")
    elif mesaj == "d":
        hareket_yonu = "SAG"
        terminale_yaz("OK: Sag")
    elif mesaj == "x":
        hareket_yonu = "DUR"
        terminale_yaz("OK: Durdu")
    elif mesaj == "r":
        terminale_yaz(f"IR Durumu -> OnSol:{int(fl)} | OnSag:{int(fr)} | Arka:{int(bk)}")
    elif mesaj == "k":
        sinir_koruma = not sinir_koruma
        terminale_yaz("Sinir Korumasi: " + ("ACIK" if sinir_koruma else "KAPALI"))
    else:
        print("Gelen veri:", mesaj)
        terminale_yaz("Veri alindi: " + mesaj)

# --- ZAMANLAYICILAR ---
son_kontrol_zamani = time.ticks_ms()
son_wifi_kontrol = time.ticks_ms()
print("Wi-Fi bekleniyor (sistem bloklanmadan calisiyor)...")

# --- ANA DÖNGÜ (%100 NON-BLOCKING) ---
while True:
    simdi = time.ticks_ms()

    # A) 100 Hz (10 ms) Sense -> Compute -> Actuate Döngüsü
    if time.ticks_diff(simdi, son_kontrol_zamani) >= 10:
        son_kontrol_zamani = simdi
        sense()
        compute()
        actuate()

    # B) Non-Blocking Wi-Fi Bağlantı Kontrolü (Her 500 ms'de bir)
    if not server_hazir and time.ticks_diff(simdi, son_wifi_kontrol) >= 500:
        son_wifi_kontrol = simdi
        if wlan.isconnected():
            ip = wlan.ifconfig()[0]
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("", 1234))
            server.listen(1)
            server.setblocking(False)
            poller.register(server, select.POLLIN)
            server_hazir = True
            print("Baglandi! Ubuntu terminaline yazin: nc", ip, "1234")

    # C) 0 ms Timeout ile Anlık TCP Soket Kontrolü
    if server_hazir:
        for sock, event in poller.poll(0):
            if sock is server:
                if conn:
                    baglantiyi_kapat()
                conn, addr = server.accept()
                conn.setblocking(False)
                poller.register(conn, select.POLLIN)
                print("Baglanan cihaz:", addr)
                terminale_yaz("Pico W + IR Hazir. Komutlar: w, s, a, d, x, r, k")

            elif sock is conn:
                if event & (select.POLLHUP | select.POLLERR):
                    baglantiyi_kapat()
                    continue
                try:
                    veri = conn.recv(1024)
                except OSError as e:
                    if e.args and e.args[0] == 11:  # EAGAIN: Henüz veri yok
                        continue
                    baglantiyi_kapat()
                    continue

                if not veri:
                    baglantiyi_kapat()
                    continue

                # Arka arkaya birden fazla satır geldiyse her birini işle
                for satir in veri.decode("utf-8").splitlines():
                    mesaj = satir.strip()
                    if mesaj:
                        komut_isle(mesaj)
