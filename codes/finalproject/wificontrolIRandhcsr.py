import network
import socket
import select
import time
from machine import Pin

# --- Wi-Fi Settings ---
SSID = "arda_iphone"
PASSWORD = "arda0606"

# --- Sensor Calibration and Thresholds ---
# Use 0 for TCRT5000 modules that output 0 (LOW) on a white line, 1 for the opposite.
WHITE_VALUE = 0
OBSTACLE_DISTANCE_MM = 150  # 15 cm (automatic stop threshold)

# --- Motor Pins (L293D: IN1..IN4) ---
mA1 = Pin(16, Pin.OUT)   # L293D Pin 2  (IN1)
mA2 = Pin(17, Pin.OUT)   # L293D Pin 7  (IN2)
mB1 = Pin(18, Pin.OUT)   # L293D Pin 10 (IN3)
mB2 = Pin(19, Pin.OUT)   # L293D Pin 15 (IN4)

# --- IR Sensor Pins ---
ir_fl = Pin(26, Pin.IN)  # Front Left
ir_fr = Pin(27, Pin.IN)  # Front Right
ir_bk = Pin(28, Pin.IN)  # Back Center

# --- HC-SR04 Ultrasonic Sensor Pins (Non-Blocking IRQ) ---
trig = Pin(13, Pin.OUT)
echo = Pin(22, Pin.IN)   # Must be connected through a 1kΩ / 2kΩ voltage divider
trig.low()

_echo_start_us = 0
_last_pulse_us = 0
_new_echo = False
_waiting_echo = False
_dist_buf = [999, 999, 999]
_last_trig_ms = 0

def _echo_irq(pin):
    global _echo_start_us, _last_pulse_us, _new_echo, _waiting_echo
    t = time.ticks_us()
    if pin.value() == 1:
        _echo_start_us = t
    else:
        dt = time.ticks_diff(t, _echo_start_us)
        if dt > 100:  # Filter out noise
            _last_pulse_us = dt if dt < 15000 else 15000
            _new_echo = True
            _waiting_echo = False

echo.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=_echo_irq)

def trigger_hcsr04(now_ms):
    """Generates a 10 us trigger pulse every 60 ms without using sleep()."""
    global _last_trig_ms, _waiting_echo
    if time.ticks_diff(now_ms, _last_trig_ms) >= 60:
        _last_trig_ms = now_ms
        _waiting_echo = True
        trig.high()
        t0 = time.ticks_us()
        while time.ticks_diff(time.ticks_us(), t0) < 10:
            pass
        trig.low()

# --- System State Variables ---
sensor = {"fl": False, "fr": False, "bk": False, "dist_mm": 999}
prev_ir = (False, False, False)
move_direction = "STOP"
boundary_guard = True  # Controls both the IR white line and the 15 cm obstacle protection

# --- Network Variables ---
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

poller = select.poll()
server = None
conn = None
server_ready = False

def write_to_terminal(text):
    global conn
    if conn:
        try:
            conn.sendall((text + "\n").encode("utf-8"))
        except OSError:
            pass

def close_connection():
    global conn, move_direction
    move_direction = "STOP"
    if conn:
        try:
            poller.unregister(conn)
        except OSError:
            pass
        conn.close()
        conn = None
    print("Connection closed.")

# --- 1. SENSE ---
def sense(now_ms):
    global _new_echo, _waiting_echo

    sensor["fl"] = (ir_fl.value() == WHITE_VALUE)
    sensor["fr"] = (ir_fr.value() == WHITE_VALUE)
    sensor["bk"] = (ir_bk.value() == WHITE_VALUE)

    # Pass the incoming echo through a 3-sample median filter
    if _new_echo:
        _new_echo = False
        mm = int((_last_pulse_us * 343) // 2000)
        _dist_buf.pop(0)
        _dist_buf.append(min(mm, 999))
        sensor["dist_mm"] = sorted(_dist_buf)[1]
    elif _waiting_echo and time.ticks_diff(now_ms, _last_trig_ms) >= 50:
        # If no echo returned within 50 ms, assume the path ahead is clear
        _waiting_echo = False
        _dist_buf.pop(0)
        _dist_buf.append(999)
        sensor["dist_mm"] = sorted(_dist_buf)[1]

    trigger_hcsr04(now_ms)

# --- 2. COMPUTE ---
def compute():
    global prev_ir, move_direction
    fl, fr, bk = sensor["fl"], sensor["fr"], sensor["bk"]
    dist = sensor["dist_mm"]

    # Report to terminal if IR state changed
    if (fl, fr, bk) != prev_ir:
        prev_ir = (fl, fr, bk)
        if fl or fr or bk:
            write_to_terminal(f"[IR WARNING] FrontLeft:{int(fl)} FrontRight:{int(fr)} Back:{int(bk)}")

    # Boundary and 15 cm Obstacle Protection (Override)
    if boundary_guard:
        if (fl or fr) and move_direction == "FORWARD":
            move_direction = "STOP"
            write_to_terminal("EMERGENCY STOP: Front sensor detected a white line!")
        elif dist <= OBSTACLE_DISTANCE_MM and move_direction == "FORWARD":
            move_direction = "STOP"
            write_to_terminal(f"EMERGENCY STOP: Obstacle {dist} mm ({dist / 10.0:.1f} cm) ahead!")
        elif bk and move_direction == "BACKWARD":
            move_direction = "STOP"
            write_to_terminal("EMERGENCY STOP: Rear sensor detected a white line!")

# --- 3. ACTUATE ---
def actuate():
    if move_direction == "FORWARD":
        mA1.high(); mA2.low();  mB1.high(); mB2.low()
    elif move_direction == "BACKWARD":
        mA1.low();  mA2.high(); mB1.low();  mB2.high()
    elif move_direction == "LEFT":
        mA1.low();  mA2.high(); mB1.high(); mB2.low()
    elif move_direction == "RIGHT":
        mA1.high(); mA2.low();  mB1.low();  mB2.high()
    else:
        mA1.low();  mA2.low();  mB1.low();  mB2.low()

def handle_command(message):
    global move_direction, boundary_guard
    fl, fr, bk = sensor["fl"], sensor["fr"], sensor["bk"]
    dist = sensor["dist_mm"]

    if message == "w":
        if boundary_guard and (fl or fr):
            write_to_terminal("BLOCKED: White line ahead, cannot move forward!")
        elif boundary_guard and dist <= OBSTACLE_DISTANCE_MM:
            write_to_terminal(f"BLOCKED: Object {dist} mm ({dist / 10.0:.1f} cm) ahead!")
        else:
            move_direction = "FORWARD"
            write_to_terminal("OK: Forward")
    elif message == "s":
        if boundary_guard and bk:
            write_to_terminal("BLOCKED: White line behind, cannot move backward!")
        else:
            move_direction = "BACKWARD"
            write_to_terminal("OK: Backward")
    elif message == "a":
        move_direction = "LEFT"
        write_to_terminal("OK: Left")
    elif message == "d":
        move_direction = "RIGHT"
        write_to_terminal("OK: Right")
    elif message == "x":
        move_direction = "STOP"
        write_to_terminal("OK: Stopped")
    elif message == "u":
        write_to_terminal(f"Distance -> {dist} mm ({dist / 10.0:.1f} cm)")
    elif message == "r":
        write_to_terminal(
            f"IR -> FrontLeft:{int(fl)} | FrontRight:{int(fr)} | Back:{int(bk)} || Distance -> {dist} mm"
        )
    elif message == "k":
        boundary_guard = not boundary_guard
        write_to_terminal("Boundary + Obstacle Guard: " + ("ON" if boundary_guard else "OFF"))
    else:
        print("Received data:", message)
        write_to_terminal("Data received: " + message)

# --- TIMERS ---
last_control_time = time.ticks_ms()
last_wifi_check = time.ticks_ms()
print("Waiting for Wi-Fi (system keeps running without blocking)...")

# --- MAIN LOOP (100% NON-BLOCKING) ---
while True:
    now = time.ticks_ms()

    # A) 100 Hz (10 ms) Sense -> Compute -> Actuate loop
    if time.ticks_diff(now, last_control_time) >= 10:
        last_control_time = now
        sense(now)
        compute()
        actuate()

    # B) Non-blocking Wi-Fi connection check (every 500 ms)
    if not server_ready and time.ticks_diff(now, last_wifi_check) >= 500:
        last_wifi_check = now
        if wlan.isconnected():
            ip = wlan.ifconfig()[0]
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("", 1234))
            server.listen(1)
            server.setblocking(False)
            poller.register(server, select.POLLIN)
            server_ready = True
            print("Connected! Type in your Ubuntu terminal: nc", ip, "1234")

    # C) Instant TCP socket check with 0 ms timeout
    if server_ready:
        for sock, event in poller.poll(0):
            if sock is server:
                if conn:
                    close_connection()
                conn, addr = server.accept()
                conn.setblocking(False)
                poller.register(conn, select.POLLIN)
                print("Connected device:", addr)
                write_to_terminal("Pico W + IR + HC-SR04 (15cm Guard) Ready. Commands: w, s, a, d, x, r, u, k")

            elif sock is conn:
                if event & (select.POLLHUP | select.POLLERR):
                    close_connection()
                    continue
                try:
                    data = conn.recv(1024)
                except OSError as e:
                    if e.args and e.args[0] == 11:  # EAGAIN: no data yet
                        continue
                    close_connection()
                    continue

                if not data:
                    close_connection()
                    continue

                for line in data.decode("utf-8").splitlines():
                    message = line.strip()
                    if message:
                        handle_command(message)
