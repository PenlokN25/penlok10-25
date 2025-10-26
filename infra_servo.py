import lgpio
import time
from gpiozero import Servo
from time import sleep

# --- Konfigurasi pin ---
IR_GPIO = 26       # Pin sensor infrared (BCM 26)
SERVO_GPIO = 13    # Pin servo (BCM 13)

# --- Inisialisasi perangkat ---
servo = Servo(SERVO_GPIO)
h = lgpio.gpiochip_open(0)
lgpio.gpio_claim_input(h, IR_GPIO)

# --- Fungsi kontrol servo ---
def buka_trapdoor():
    print("🚪 Membuka trapdoor...")
    servo.value = 1        # arah buka
    sleep(0.42)            # waktu sesuai uji coba
    servo.detach()         # hentikan sinyal servo

def tutup_trapdoor():
    print("🔒 Menutup trapdoor...")
    servo.value = -1       # arah tutup
    sleep(0.46)
    servo.detach()

print("🔍 Menunggu deteksi dari sensor infrared HW-201... (Ctrl+C untuk berhenti)")

try:
    while True:
        value = lgpio.gpio_read(h, IR_GPIO)
        
        if value == 0:  # Objek terdeteksi
            print("📡 Pintu loker 1 tertutup")
            buka_trapdoor()
            sleep(2)  # jeda 2 detik sebelum tutup
            tutup_trapdoor()
            print("✅ Selesai, servo sudah bergerak.")
            break  # keluar dari loop setelah satu kali deteksi

        else:
            print("⏳ Pintu loker 1 terbuka")
        
        time.sleep(0.2)

except KeyboardInterrupt:
    print("\nProgram dihentikan manual oleh pengguna.")

finally:
    servo.detach()
    lgpio.gpiochip_close(h)
    print("💤 Program selesai, semua perangkat dimatikan.")
