from gpiozero import Servo
from time import sleep

servo = Servo(13)  # pin GPIO yang digunakan

def buka_trapdoor():
    print("Membuka trapdoor")
    servo.value = 1        # putar ke arah membuka
    sleep(0.42)             # atur durasi sesuai uji coba
    servo.detach()         # hentikan agar tidak terus muter

def tutup_trapdoor():
    print("Menutup trapdoor")
    servo.value = -1       # putar ke arah menutup
    sleep(0.46)             # sama dengan waktu membuka
    servo.detach()

try:
    buka_trapdoor()
    sleep(2)               # tunggu sejenak
    tutup_trapdoor()
finally:
    servo.detach()
    print("Selesai, servo dimatikan.")
