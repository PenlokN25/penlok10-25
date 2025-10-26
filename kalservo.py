from gpiozero import Servo
from time import sleep

# Konfigurasi sesuai standar servo MG996R: 1 ms (0°) – 2 ms (180°)
servo = Servo(13, min_pulse_width=1/1000, max_pulse_width=2/1000)  # GPIO 18 (BCM 12)

def degree_to_pulsewidth(degree):
    """
    Konversi derajat (0–180) ke pulsewidth dalam mikrodetik
    """
    degree = max(0, min(180, degree))  # Clamp ke rentang 0–180
    return 1000 + (degree / 180.0) * 1000  # dalam μs

def pulsewidth_to_value(pw_us):
    """
    Konversi pulsewidth (μs) ke nilai untuk gpiozero Servo (-1.0 sampai 1.0)
    """
    return (pw_us - 1500) / 500.0

try:
    while True:
        try:
            deg = float(input("\nMasukkan derajat (0–180), atau -1 untuk keluar: "))
            if deg == -1:
                break

            pw = degree_to_pulsewidth(deg)
            val = pulsewidth_to_value(pw)

            print(f"Derajat {deg}° → Pulsewidth: {pw:.0f}μs → Servo.value = {val:.2f}")
            servo.value = val
            sleep(1)

        except ValueError:
            print("Input tidak valid, coba lagi.")

finally:
    servo.detach()
    print("PWM servo dimatikan, selesai.")
