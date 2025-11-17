from RPLCD.i2c import CharLCD
import lgpio
import time
import subprocess
from gpiozero import OutputDevice
import threading
from threading import Thread
import serial
import threading

# Inisialisasi pin relay (aktif LOW)
relay_1 = OutputDevice(6, active_high=False, initial_value=False)#lb
relay_2 = OutputDevice(9, active_high=False, initial_value=False)#l1
relay_3 = OutputDevice(10, active_high=False, initial_value=False)#l2
relay_4 = OutputDevice(19, active_high=False, initial_value=False)#l3

# Hubungkan ke Arduino
try:
    arduino = serial.Serial('/dev/ttyACM0', 9600, timeout=1)  # atau ttyUSB0 sesuai device kamu
    print("Arduino terhubung!")
except Exception as e:
    print("Gagal terhubung ke Arduino:", e)
    arduino = None


def trigger_relay(relay, delay=1):
    relay.on()
    time.sleep(delay)
    relay.off()

# Setup LCD
lcd = CharLCD('PCF8574', 0x27)

# Setup Keypad
COLUMNS = [8, 25, 11]
ROWS = [5, 1, 0, 7]
KEYS = [
    ['1', '2', '3'],
    ['4', '5', '6'],
    ['7', '8', '9'],
    ['*', '0', '#']
]

# Setup GPIO
PIN_BUTTON = 16
PIN_BUZZER = 21
PIN_RED = 23
PIN_GREEN = 22
led_red = 18
led_green = 27
PIN_GETAR = 24
TRIG_PIN = 15
ECHO_PIN = 17
DETECTION_THRESHOLD_CM = 7.5
gpio_hcsr_handle = lgpio.gpiochip_open(0)
h = lgpio.gpiochip_open(0)

for pin in COLUMNS:
    lgpio.gpio_claim_output(h, pin, 0)
for pin in ROWS:
    lgpio.gpio_claim_input(h, pin, lgpio.SET_PULL_DOWN)

lgpio.gpio_claim_output(h, PIN_RED, 1)
lgpio.gpio_claim_output(h, PIN_GREEN, 1)
lgpio.gpio_claim_output(h, led_red, 1)
lgpio.gpio_claim_output(h, led_green, 1)
lgpio.gpio_claim_output(h, PIN_BUZZER, 0)
lgpio.gpio_claim_input(h, PIN_BUTTON, lgpio.SET_PULL_UP)
lgpio.gpio_claim_input(h, PIN_GETAR)
last_press_time = 0
DEBOUNCE_DELAY = 0.3  # dalam detik
lgpio.gpio_claim_output(gpio_hcsr_handle, TRIG_PIN)
lgpio.gpio_claim_input(gpio_hcsr_handle, ECHO_PIN)
lgpio.gpio_write(gpio_hcsr_handle, TRIG_PIN, 0)
time.sleep(0.2)

def indikator_salah():
    # LED merah dan buzzer nyala 2 detik sebanyak 3x
    for _ in range(3):
        lgpio.gpio_write(h, PIN_RED, 0)
        lgpio.gpio_write(h, PIN_GREEN, 1)
        lgpio.gpio_write(h, PIN_BUZZER, 1)
        time.sleep(0.2)
        lgpio.gpio_write(h, PIN_RED, 1)
        lgpio.gpio_write(h, PIN_BUZZER, 0)
        time.sleep(0.2)  # jeda antar bunyi

def indikator_benar():
    # LED hijau dan buzzer menyala 5 detik
    lgpio.gpio_write(h, PIN_GREEN, 0)
    lgpio.gpio_write(h, PIN_RED, 1)
    lgpio.gpio_write(h, PIN_BUZZER, 1)
    time.sleep(1)
    lgpio.gpio_write(h, PIN_GREEN, 1)
    lgpio.gpio_write(h, PIN_BUZZER, 0)
    
def monitor_arduino():
    if not arduino:
        return
    while True:
        try:
            line = arduino.readline().decode('utf-8').strip()
            if line:
                print("[ARDUINO] >", line)
                if line.startswith("ULTRA:DETECTED"):
                    print("🔔 Barang terdeteksi di loker 3")
                    #subprocess.run(["python3", "infra_servo.py"])
                elif line.startswith("IR:DETECTED"):
                    print("🔔 Pintu loker 3 tertutup")
                    indikator_salah()
                elif line.startswith("RFID:ACCEPTED"):
                    uid = line.split(":")[2]
                    print(f"✅ RFID diterima UID: {uid}")
                    indikator_benar()
                    trigger_relay(relay_4, 1)
                elif line.startswith("RFID:DENIED"):
                    uid = line.split(":")[2]
                    print(f"❌ RFID ditolak UID: {uid}")
                    indikator_salah()
        except Exception as e:
            print("Error baca serial Arduino:", e)
        time.sleep(0.2)
threading.Thread(target=monitor_arduino, daemon=True).start()

def get_distance():
    lgpio.gpio_write(gpio_hcsr_handle, TRIG_PIN, 1)
    time.sleep(0.00001)
    lgpio.gpio_write(gpio_hcsr_handle, TRIG_PIN, 0)

    pulse_start = time.time()
    pulse_end = time.time()

    timeout_start_high = time.time()
    while lgpio.gpio_read(gpio_hcsr_handle, ECHO_PIN) == 0:
        pulse_start = time.time()
        if time.time() - timeout_start_high > 0.1:
            return -1

    timeout_start_low = time.time()
    while lgpio.gpio_read(gpio_hcsr_handle, ECHO_PIN) == 1:
        pulse_end = time.time()
        if time.time() - timeout_start_low > 0.1:
            return -1

    pulse_duration = pulse_end - pulse_start
    distance = (pulse_duration * 34300) / 2
    return distance


def read_key():
    for col_idx, col_pin in enumerate(COLUMNS):
        lgpio.gpio_write(h, col_pin, 1)
        for row_idx, row_pin in enumerate(ROWS):
            if lgpio.gpio_read(h, row_pin) == 1:
                lgpio.gpio_write(h, col_pin, 0)
                return KEYS[row_idx][col_idx]
        lgpio.gpio_write(h, col_pin, 0)
    return None

def wait_key():
    key = None
    while key is None:
        key = read_key()
        time.sleep(0.05)
    while read_key() is not None:
        time.sleep(0.05)
    return key

def monitor_ultrasonic():
    last_status = None
    while True:
        distance = get_distance()
        if distance != -1:
            if distance < DETECTION_THRESHOLD_CM:
                status = "🔔 Barang terdeteksi di loker 1"
                if status != last_status:
                    print(f"Distance: {distance:.2f} cm")
                    print(f"Locker Status: {status}")
                    last_status = status
                    time.sleep(3)
                    try:
                        subprocess.run(["python3", "infra_servo.py"])
                    except Exception as e:
                        print("Gagal menjalankan servo.py:", e)
            else:
                last_status = "EMPTY"
        time.sleep(1)
# Mulai pemantauan sensor ultrasonic
Thread(target=monitor_ultrasonic, daemon=True).start()

def monitor_getar():
    while True:
        val = lgpio.gpio_read(h, PIN_GETAR)
        if val == 1:
            print("Getaran TERDETEKSI!")
        time.sleep(0.2)
# Mulai thread pemantauan getaran
threading.Thread(target=monitor_getar, daemon=True).start()

def cek_push_button():
    global last_press_time
    if lgpio.gpio_read(h, PIN_BUTTON) == 0:
        now = time.time()
        if now - last_press_time > DEBOUNCE_DELAY:
            print("Tombol owner ditekan")
            last_press_time = now
            # Jalankan camowner.py
            try:
                subprocess.run(["python3", "camowner.py"])
                time.sleep(0.5)
                trigger_relay(relay_2, 1)  # Aktifkan relay 2 setelah camowner selesai
            except Exception as e:
                print("Gagal menjalankan camowner.py:", e)


def menu_utama():
    lcd.clear()
    lcd.cursor_pos = (0, 4)
    lcd.write_string("Penlok 2025")
    lcd.cursor_pos = (1, 0)
    lcd.write_string("Pilih opsi di bawah!")
    lcd.cursor_pos = (2, 0)
    lcd.write_string("1. Kirim Paket")
    lcd.cursor_pos = (3, 0)
    lcd.write_string("2. Ambil Paket")

def menu_kirim():
    lcd.clear()
    lcd.write_string("Kirim Paket")
    lcd.cursor_pos = (1, 0)
    lcd.write_string("1. Scan QR")
    lcd.cursor_pos = (2, 0)
    lcd.write_string("2. Masukkan ID")
    lcd.cursor_pos = (3, 0)
    lcd.write_string("*. Kembali")

def menu_scan_qr():
    lcd.clear()
    lcd.write_string("Scan kode QR")
    lcd.cursor_pos = (1, 0)
    lcd.write_string("Tekan tombol merah")
    time.sleep(0.5)

    # Jalankan script kamera dan tangkap hasil exit code
    try:
        result = subprocess.run(["python3", "camtimer.py"])
        exit_code = result.returncode
    except Exception as e:
        lcd.cursor_pos = (1, 0)
        lcd.write_string("Error kamera")
        print("Gagal menjalankan kamera:", e)
        time.sleep(2)
        return 'menu_utama'

    # Delay tergantung apakah tombol ditekan atau tidak
    if exit_code == 0:
        time.sleep(2)  # tombol ditekan
    else:
        time.sleep(7)  # tombol tidak ditekan

    lcd.clear()
    lcd.write_string("Selesai Scan QR")
    lcd.cursor_pos = (1, 0)
    lcd.write_string("Kembali ke menu")
    trigger_relay(relay_1, 1)
    time.sleep(2)
    return 'menu_utama'

def menu_input_id(kembali_ke):
    lcd.clear()
    lcd.write_string("Masukkan ID")
    lcd.cursor_pos = (3, 0)
    lcd.write_string("#. Hapus  *. Kembali")
    input_id = ""

    while True:
        lcd.cursor_pos = (1, 0)
        lcd.write_string(" " * 16)
        lcd.cursor_pos = (1, 0)
        lcd.write_string(input_id)

        key = wait_key()

        if key == '*':
            return kembali_ke
        elif key == '#':
            input_id = ""
        elif key and len(input_id) < 10:
            input_id += key

        lcd.cursor_pos = (1, 0)
        lcd.write_string(" " * 16)
        lcd.cursor_pos = (1, 0)
        lcd.write_string(input_id)

        if len(input_id) == 10:
            time.sleep(0.3)
            lcd.cursor_pos = (2, 0)
            lcd.write_string("Status:        ")
            if input_id == "1234567899":
                lcd.cursor_pos = (2, 0)
                lcd.write_string("Status: Benar   ")
                indikator_benar()
                time.sleep(0.5)
                trigger_relay(relay_1, 1)
                return 'menu_utama'
            else:
                lcd.cursor_pos = (2, 0)
                lcd.write_string("Status: Salah   ")
                indikator_salah()
                input_id = ""

def menu_ambil():
    lcd.clear()
    lcd.write_string("Masukkan ID")
    lcd.cursor_pos = (3, 0)
    lcd.write_string("#. Hapus  *. Kembali")
    input_id = ""

    while True:
        lcd.cursor_pos = (1, 0)
        lcd.write_string(" " * 16)
        lcd.cursor_pos = (1, 0)
        lcd.write_string(input_id)

        key = wait_key()

        if key == '*':
            return 'menu_utama'
        elif key == '#':
            input_id = ""
        elif key and len(input_id) < 4:
            input_id += key

        lcd.cursor_pos = (1, 0)
        lcd.write_string(" " * 16)
        lcd.cursor_pos = (1, 0)
        lcd.write_string(input_id)

        if len(input_id) == 4:
            time.sleep(0.3)
            lcd.cursor_pos = (2, 0)
            lcd.write_string("Status:        ")
            if input_id == "1234":
                lcd.cursor_pos = (2, 0)
                lcd.write_string("Status: Benar   ")
                lgpio.gpio_write(h, led_green, 0)
                lgpio.gpio_write(h, led_red, 1)
                lgpio.gpio_write(h, PIN_BUZZER, 1)
                time.sleep(0.8)
                lgpio.gpio_write(h, led_green, 1)
                lgpio.gpio_write(h, PIN_BUZZER, 0)
                time.sleep(0.5)
                trigger_relay(relay_3, 1)
                return 'menu_utama'
            else:
                lcd.cursor_pos = (2, 0)
                lcd.write_string("Status: Salah   ")
                lgpio.gpio_write(h, led_green, 1)  # Pastikan LED hijau mati
                for _ in range(3):
                    lgpio.gpio_write(h, led_red, 0)      # LED merah nyala
                    lgpio.gpio_write(h, PIN_BUZZER, 1)   # Buzzer nyala
                    time.sleep(0.2)
                    lgpio.gpio_write(h, led_red, 1)      # LED merah mati
                    lgpio.gpio_write(h, PIN_BUZZER, 0)   # Buzzer mati
                    time.sleep(0.2)

                input_id = ""

# Main loop
try:
    state = 'menu_utama'
    while True:
        if state == 'menu_utama':
            menu_utama()
            while True:
                cek_push_button()
                key = read_key()
                if key:
                    while read_key() is not None:
                        time.sleep(0.5)
                    if key == '1':
                        state = 'menu_kirim'
                    elif key == '2':
                        state = 'menu_ambil'
                    break
                time.sleep(0.05)
#        if state == 'menu_utama':
#            menu_utama()
#            key = wait_key()
#            if key == '1':
#                state = 'menu_kirim'
#            elif key == '2':
#               state = 'menu_ambil'

        elif state == 'menu_kirim':
            menu_kirim()
            key = wait_key()
            if key == '1':
                state = 'menu_scan_qr'
            elif key == '2':
                state = 'menu_input_id_kirim'
            elif key == '*':
                state = 'menu_utama'

        elif state == 'menu_scan_qr':
            state = menu_scan_qr()

        elif state == 'menu_input_id_kirim':
            state = menu_input_id('menu_kirim')

        elif state == 'menu_ambil':
            state = menu_ambil()

except KeyboardInterrupt:
    lcd.clear()
    lgpio.gpio_write(h, PIN_RED, 1)
    lgpio.gpio_write(h, PIN_GREEN, 1)
    lgpio.gpiochip_close(h)
    lgpio.gpiochip_close(gpio_hcsr_handle)

