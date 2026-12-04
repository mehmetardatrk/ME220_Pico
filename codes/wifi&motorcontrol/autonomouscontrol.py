import network
import socket
import select
import time
import struct
from machine import Pin, PWM, I2C

# --- AYARLAR ---
WIFI_TELEMETRI = True      # Yarışma günü False yapın (Wi-Fi tamamen kapanır)
SSID = "WIFI_ADINIZ"
PASSWORD = "WIFI_SIFRENIZ"

BEYAZ_DEGER = 0            # Beyaz çizgide 0 veren TCRT5000 için 0, tersi için 1
MAX_PWM = 55000            # 6V TT motorları 2S pilde korumak için üst sınır (~%84)
SCAN_SPEED = 24000         # Yerinde dönerek silindir tarama hızı
APPROACH_SPEED = 34000     # Silindire yaklaşma hızı
PUSH_SPEED = 45000         # Silindiri sağa (R) itme hızı
BACK_SPEED = 32000         # Sınırdan geri çekilme hızı

DETECT_MM = 650            # Silindir algılama menzili (Arena yarıçapı 970 mm)
CONTACT_MM = 75            # Silindir ön hazneye girdi kabul edilen mesafe

# --- FSM DURUMLARI ---
ST_CALIBRATE      = "CALIBRATE"
ST_WAIT_START     = "WAIT_START"
ST_SEARCH         = "SEARCH"
ST_APPROACH       = "APPROACH"
ST_ALIGN_AND_PUSH = "ALIGN_AND_PUSH"
ST_AVOID_BOUNDARY = "AVOID_BOUNDARY"

# --- DONANIM PİNLERİ ---
led = Pin("LED", Pin.OUT)

# L9110S Motor Sürücü (4x PWM)
mA1 = PWM(Pin(10)); mA2 = PWM(Pin(11))
mB1 = PWM(Pin(12)); mB2 = PWM(Pin(13))
for p in (mA1, mA2, mB1, mB2):
    p.freq(1000)

# 3x IR Çizgi Sensörü
ir_fl = Pin(14, Pin.IN)    # Ön Sol IR
ir_fr = Pin(15, Pin.IN)    # Ön Sağ IR
ir_bk = Pin(16, Pin.IN)    # Arka Orta IR

# --- HC-SR04 ULTRASONİK SENSÖR (Non-Blocking IRQ) ---
trig = Pin(17, Pin.OUT)
echo = Pin(18, Pin.IN)     # 1kΩ / 2kΩ gerilim bölücü üzerinden bağlanmalı
trig.low()

_echo_start_us = 0
_last_pulse_us = 0
_new_echo = False

def _echo_irq(pin):
    global _echo_start_us, _last_pulse_us, _new_echo
    t = time.ticks_us()
    if pin.value() == 1:
        _echo_start_us = t
    else:
        dt = time.ticks_diff(t, _echo_start_us)
        if 100 < dt < 15000:  # ~1.7 cm ile ~250 cm arası geçerli yankılar
            _last_pulse_us = dt
            _new_echo = True

echo.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=_echo_irq)
_dist_buf = [999, 999, 999]
_last_trig_ms = 0

def trigger_hcsr04(now_ms):
    """Her 60 ms'de bir sleep() kullanmadan 10 us tetik darbesi üretir."""
    global _last_trig_ms
    if time.ticks_diff(now_ms, _last_trig_ms) >= 60:
        _last_trig_ms = now_ms
        trig.high()
        t0 = time.ticks_us()
        while time.ticks_diff(time.ticks_us(), t0) < 10:
            pass
        trig.low()

# --- MPU6050 IMU (I2C0: GP0=SDA, GP1=SCL) ---
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
MPU_ADDR = 0x68
imu_ok = False
try:
    i2c.writeto_mem(MPU_ADDR, 0x6B, b"\x00")  # MPU6050 uyandır
    imu_ok = True
except OSError:
    print("UYARI: MPU6050 bulunamadi! Zamanlayici yedegi aktif.")

# --- PAYLAŞILAN VERİ YAPILARI (Sense -> Compute -> Actuate) ---
sensors = {
    "fl": False, "fr": False, "bk": False,
    "yaw": 0.0, "dt": 0.01,
    "dist_mm": 999
}

fsm = {
    "state": ST_CALIBRATE,
    "t_enter": time.ticks_ms(),
    "t_lost": 0,
    "avoid_type": "BOTH",
    "avoid_step": 0
}

cal = {"samples": 0, "sum": 0.0, "offset": 0.0}

pid = {
    "kp": 12.0,
    "ki": 0.0,
    "kd": 2.5,
    "target_yaw": 0.0,
    "prev_err": 0.0,
    "integral": 0.0
}

actuators = {"left": 0, "right": 0, "brake": False, "led": 0}

# --- OPSİYONEL WI-FI TELEMETRİ & CANLI PID AYARI (Non-Blocking) ---
wlan = None
poller = select.poll()
server = None
conn = None
server_hazir = False

if WIFI_TELEMETRI:
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)

def baglantiyi_kapat():
    global conn
    if conn:
        try:
            poller.unregister(conn)
        except OSError:
            pass
        try:
            conn.close()
        except OSError:
            pass
        conn = None

def telemetri_gonder(metin):
    if conn:
        try:
            conn.sendall((metin + "\n").encode("utf-8"))
        except OSError:
            baglantiyi_kapat()

def pid_komut_isle(mesaj):
    parcalar = mesaj.strip().lower().split()
    if not parcalar:
        return
    cmd = parcalar[0]

    if len(parcalar) == 2 and cmd in ("kp", "ki", "kd"):
        try:
            pid[cmd] = float(parcalar[1])
            pid["integral"] = 0.0  # Yeni kazançta integral birikimini sıfırla
            telemetri_gonder(
                f"[OK] {cmd}={pid[cmd]} | Kp:{pid['kp']} Ki:{pid['ki']} Kd:{pid['kd']}"
            )
        except ValueError:
            telemetri_gonder("Kullanim: kp <sayi> | ki <sayi> | kd <sayi>")
    elif cmd == "pid":
        telemetri_gonder(f"[PID] Kp:{pid['kp']} Ki:{pid['ki']} Kd:{pid['kd']}")
    else:
        telemetri_gonder("Komutlar: kp <sayi> | ki <sayi> | kd <sayi> | pid")

# --- YARDIMCI FONKSİYONLAR ---
def normalize_angle(a):
    while a > 180.0:
        a -= 360.0
    while a < -180.0:
        a += 360.0
    return a

def set_state(new_state):
    fsm["state"] = new_state
    fsm["t_enter"] = time.ticks_ms()
    fsm["t_lost"] = 0
    fsm["avoid_step"] = 0
    pid["prev_err"] = 0.0
    pid["integral"] = 0.0
    telemetri_gonder(
        f"[FSM] -> {new_state} | Yaw:{sensors['yaw']:.1f} | Dist:{sensors['dist_mm']}mm"
    )

def read_gyro_z():
    raw = i2c.readfrom_mem(MPU_ADDR, 0x47, 2)
    return struct.unpack(">h", raw)[0] / 131.0  # Ters dönüyorsa başına '-' koyun

def compute_pid():
    dt = max(sensors["dt"], 0.001)
    err = normalize_angle(pid["target_yaw"] - sensors["yaw"])
    pid["integral"] = max(-100.0, min(100.0, pid["integral"] + err * dt))
    deriv = (err - pid["prev_err"]) / dt
    pid["prev_err"] = err
    u = (pid["kp"] * err) + (pid["ki"] * pid["integral"]) + (pid["kd"] * deriv)
    return max(-MAX_PWM, min(MAX_PWM, int(u * 100))), err

# --- 1. SENSE (ALGILA) ---
def sense(now_ms, dt_sec):
    global _new_echo

    sensors["dt"] = dt_sec
    sensors["fl"] = (ir_fl.value() == BEYAZ_DEGER)
    sensors["fr"] = (ir_fr.value() == BEYAZ_DEGER)
    sensors["bk"] = (ir_bk.value() == BEYAZ_DEGER)

    # HC-SR04 tetikle ve gelen IRQ ölçümünü 3'lü medyan filtreden geçir
    trigger_hcsr04(now_ms)
    if _new_echo:
        _new_echo = False
        mm = int((_last_pulse_us * 343) // 2000)
        _dist_buf.pop(0)
        _dist_buf.append(mm)
        sensors["dist_mm"] = sorted(_dist_buf)[1]

    # MPU6050 oku
    if imu_ok:
        try:
            gz = read_gyro_z()
            if fsm["state"] == ST_CALIBRATE:
                cal["sum"] += gz
                cal["samples"] += 1
            else:
                rate = gz - cal["offset"]
                if abs(rate) < 0.3:  # Küçük jiroskop gürültüsü ölü bölgesi
                    rate = 0.0
                sensors["yaw"] = normalize_angle(sensors["yaw"] + rate * dt_sec)
        except OSError:
            pass

# --- 2. COMPUTE (HESAPLA - OTONOM FSM + PID) ---
def compute(now):
    elapsed = time.ticks_diff(now, fsm["t_enter"])
    st = fsm["state"]
    fl, fr, bk = sensors["fl"], sensors["fr"], sensors["bk"]
    dist = sensors["dist_mm"]

    actuators["brake"] = False
    actuators["left"] = 0
    actuators["right"] = 0

    # 1) AÇILIŞ KALİBRASYONU (2.5 sn hareketsiz - LED hızlı yanıp söner)
    if st == ST_CALIBRATE:
        actuators["led"] = (elapsed // 100) % 2
        if elapsed >= 2500:
            if imu_ok and cal["samples"] > 0:
                cal["offset"] = cal["sum"] / cal["samples"]
            sensors["yaw"] = 0.0
            pid["target_yaw"] = 0.0
            set_state(ST_WAIT_START)
        return

    # 2) ELİ ÇEKME BEKLEMESİ (1.5 sn - LED yavaş yanıp söner)
    if st == ST_WAIT_START:
        actuators["led"] = (elapsed // 350) % 2
        if elapsed >= 1500:
            set_state(ST_SEARCH)
        return

    # Otonom görev aktif -> LED sabit yanar
    actuators["led"] = 1

    # EN YÜKSEK ÖNCELİK: Beyaz Sınır Koruması (Override)
    if st != ST_AVOID_BOUNDARY:
        if fl or fr:
            fsm["avoid_type"] = "BOTH" if (fl and fr) else ("FL" if fl else "FR")
            set_state(ST_AVOID_BOUNDARY)
            st = ST_AVOID_BOUNDARY
            elapsed = 0
        elif bk:
            fsm["avoid_type"] = "BACK"
            set_state(ST_AVOID_BOUNDARY)
            st = ST_AVOID_BOUNDARY
            elapsed = 0

    # 3) ARAMA: Yerinde yavaşça dönerek silindir tara
    if st == ST_SEARCH:
        if elapsed < 3500:
            actuators["left"] = -SCAN_SPEED
            actuators["right"] = SCAN_SPEED
        elif elapsed < 4500:
            actuators["left"] = APPROACH_SPEED
            actuators["right"] = APPROACH_SPEED
        else:
            fsm["t_enter"] = now

        if dist < DETECT_MM:
            pid["target_yaw"] = sensors["yaw"]
            set_state(ST_APPROACH)

    # 4) YAKLAŞMA: Algılanan silindire doğru PID ile düz git
    elif st == ST_APPROACH:
        if imu_ok:
            u, _ = compute_pid()
            actuators["left"] = APPROACH_SPEED - u
            actuators["right"] = APPROACH_SPEED + u
        else:
            actuators["left"] = APPROACH_SPEED
            actuators["right"] = APPROACH_SPEED

        if dist <= CONTACT_MM:
            pid["target_yaw"] = 0.0  # Faz 1: Sağ (R = 0.0°) yönüne kilitlen
            set_state(ST_ALIGN_AND_PUSH)
        elif dist > DETECT_MM + 150:
            if fsm["t_lost"] == 0:
                fsm["t_lost"] = now
            elif time.ticks_diff(now, fsm["t_lost"]) > 400:
                set_state(ST_SEARCH)
        else:
            fsm["t_lost"] = 0

    # 5) HİZALAN VE İT: Önce 0° (Sağ/R) yönüne dön, sonra sınır çizgisine kadar it
    elif st == ST_ALIGN_AND_PUSH:
        if imu_ok:
            u, err = compute_pid()
            if abs(err) > 12.0:
                actuators["left"] = -u
                actuators["right"] = u
            else:
                actuators["left"] = PUSH_SPEED - u
                actuators["right"] = PUSH_SPEED + u
        else:
            actuators["left"] = PUSH_SPEED
            actuators["right"] = PUSH_SPEED

    # 6) SINIRDAN KAÇIŞ: Aktif Fren -> Geri Çekil -> Merkez Yönüne PID Dönüş
    elif st == ST_AVOID_BOUNDARY:
        atype = fsm["avoid_type"]
        if atype == "BACK":
            if elapsed < 120:
                actuators["brake"] = True
            elif elapsed < 450:
                actuators["left"] = APPROACH_SPEED
                actuators["right"] = APPROACH_SPEED
            else:
                set_state(ST_SEARCH)
            return

        if fsm["avoid_step"] == 0:
            actuators["brake"] = True
            if elapsed >= 150:
                fsm["avoid_step"] = 1
                fsm["t_enter"] = now

        elif fsm["avoid_step"] == 1:
            if bk or elapsed >= 450:
                donus = -135.0 if atype == "FL" else (135.0 if atype == "FR" else 150.0)
                pid["target_yaw"] = normalize_angle(sensors["yaw"] + donus)
                fsm["avoid_step"] = 2
                fsm["t_enter"] = now
            else:
                actuators["left"] = -BACK_SPEED
                actuators["right"] = -BACK_SPEED

        elif fsm["avoid_step"] == 2:
            if imu_ok:
                u, err = compute_pid()
                if abs(err) < 4.0 or elapsed >= 1500:
                    actuators["brake"] = True
                    set_state(ST_SEARCH)
                else:
                    actuators["left"] = -u
                    actuators["right"] = u
            else:
                if elapsed < 500:
                    actuators["left"] = 30000
                    actuators["right"] = -30000
                else:
                    set_state(ST_SEARCH)

# --- 3. ACTUATE (HAREKETE GEÇ) ---
def set_l9110s(pwm1, pwm2, speed, brake):
    if brake:
        pwm1.duty_u16(65535)
        pwm2.duty_u16(65535)
        return
    speed = max(-MAX_PWM, min(MAX_PWM, int(speed)))
    if speed > 0:
        pwm1.duty_u16(speed); pwm2.duty_u16(0)
    elif speed < 0:
        pwm1.duty_u16(0); pwm2.duty_u16(-speed)
    else:
        pwm1.duty_u16(0); pwm2.duty_u16(0)

def actuate():
    set_l9110s(mA1, mA2, actuators["left"], actuators["brake"])
    set_l9110s(mB1, mB2, actuators["right"], actuators["brake"])
    led.value(actuators["led"])

# --- ANA DÖNGÜ (%100 NON-BLOCKING, 100 Hz) ---
son_kontrol = time.ticks_ms()
son_wifi = time.ticks_ms()
son_telemetri = time.ticks_ms()

while True:
    now = time.ticks_ms()
    dt_ms = time.ticks_diff(now, son_kontrol)

    # A) 100 Hz (10 ms) Sense -> Compute -> Actuate
    if dt_ms >= 10:
        son_kontrol = now
        sense(now, dt_ms / 1000.0)
        compute(now)
        actuate()

    # B) Non-Blocking Wi-Fi Telemetri & Canlı PID Ayarı
    if WIFI_TELEMETRI:
        if not server_hazir and time.ticks_diff(now, son_wifi) >= 500:
            son_wifi = now
            if wlan.isconnected():
                ip = wlan.ifconfig()[0]
                server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server.bind(("", 1234))
                server.listen(1)
                server.setblocking(False)
                poller.register(server, select.POLLIN)
                server_hazir = True
                print("Telemetri hazir: nc", ip, "1234")

        if server_hazir:
            for sock, event in poller.poll(0):
                if sock is server:
                    baglantiyi_kapat()
                    conn, _ = server.accept()
                    conn.setblocking(False)
                    poller.register(conn, select.POLLIN)
                    telemetri_gonder("ME 220 Telemetri + Canli PID (kp/ki/kd <deger> | pid)")

                elif sock is conn:
                    if event & (select.POLLHUP | select.POLLERR):
                        baglantiyi_kapat()
                        continue
                    try:
                        veri = conn.recv(256)
                    except OSError as e:
                        if e.args and e.args[0] == 11:
                            continue
                        baglantiyi_kapat()
                        continue
                    if not veri:
                        baglantiyi_kapat()
                        continue
                    try:
                        metin = veri.decode("utf-8")
                    except UnicodeError:
                        continue
                    for satir in metin.splitlines():
                        if satir.strip():
                            pid_komut_isle(satir)

            # Her 250 ms'de bir canlı telemetri bas
            if conn and time.ticks_diff(now, son_telemetri) >= 250:
                son_telemetri = now
                telemetri_gonder(
                    f"ST:{fsm['state']} | Dist:{sensors['dist_mm']}mm | "
                    f"Yaw:{sensors['yaw']:.1f}/{pid['target_yaw']:.1f} | "
                    f"IR:{int(sensors['fl'])}{int(sensors['fr'])}{int(sensors['bk'])}"
                )
