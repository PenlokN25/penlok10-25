import tkinter as tk
from PIL import Image, ImageTk
import cv2
import lgpio
import time
import sys

# GPIO setup
CHIP = 0
BUTTON_GPIO = 20
h = lgpio.gpiochip_open(CHIP)
lgpio.gpio_claim_input(h, BUTTON_GPIO, lgpio.SET_PULL_UP)

# Tkinter window
window = tk.Tk()
window.title("Tekan tombol untuk melihat kamera")
label = tk.Label(window)
label.pack()

# State tracking
kamera_aktif = False
cap = None
last_press = 0
waktu_mulai = 0
last_button_activity = time.time()
aktifitas_ada = False
kamera_mati_mulai = time.time()

DEBOUNCE = 0.3
AUTO_OFF = 5  # waktu aktif maksimum kamera
AUTO_EXIT = 7  # waktu idle saat kamera mati sebelum exit
prev_button_state = 1

def aktifkan_kamera():
    global cap, waktu_mulai
    cap = cv2.VideoCapture(0)
    cap.set(3, 640)
    cap.set(4, 480)
    if cap.isOpened():
        waktu_mulai = time.time()
        kamera_mati_mulai = 0
        print("Kamera AKTIF (otomatis mati dalam 5 detik)")
    else:
        print("Gagal membuka kamera")
        cap = None

def matikan_kamera():
    global cap, kamera_mati_mulai
    if cap:
        cap.release()
        cap = None
    kamera_mati_mulai = time.time()
    print("Kamera NONAKTIF")
    label.configure(image='')
    label.imgtk = None

def keluar_program():
    global aktifitas_ada
    print("Keluar dari program...")
    print("Aktivitas ada?", aktifitas_ada)
    matikan_kamera()
    lgpio.gpiochip_close(h)
    window.destroy()
    if aktifitas_ada:
        sys.exit(0)  # ✅ Aktivitas ada
    else:
        sys.exit(1)  # ✅ Tidak ada aktivitas (idle)

#def keluar_program():
#    print("Tidak ada aktivitas. Keluar dari program...")
#    matikan_kamera()
#    lgpio.gpiochip_close(h)
#    window.destroy()
#    sys.exit(0)

def update_frame():
    global kamera_aktif, last_press, prev_button_state, cap
    global waktu_mulai, last_button_activity, aktifitas_ada

    current_state = lgpio.gpio_read(h, BUTTON_GPIO)

    # Tombol ditekan (HIGH ke LOW)
    if prev_button_state == 1 and current_state == 0:
        now = time.time()
        if now - last_press > DEBOUNCE:
            aktifitas_ada = True 
            kamera_aktif = not kamera_aktif
            last_press = now
            last_button_activity = now  # reset idle timer

            if kamera_aktif:
                aktifkan_kamera()
            else:
                matikan_kamera()

    if current_state == 0:
        last_button_activity = time.time()  # selalu reset jika tombol ditekan

    prev_button_state = current_state

    # Auto-off kamera setelah 5 detik
    if kamera_aktif and (time.time() - waktu_mulai >= AUTO_OFF):
        kamera_aktif = False
        matikan_kamera()

    # Jika kamera nonaktif dan tidak ada aktivitas tombol selama 5 detik, keluar
#    if not kamera_aktif and (time.time() - last_button_activity >= AUTO_EXIT):
    if not kamera_aktif and (time.time() - kamera_mati_mulai >= AUTO_EXIT):
        keluar_program()

    # Tampilkan frame jika kamera aktif
    if kamera_aktif and cap:
        ret, frame = cap.read()
        if ret:
            cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(cv2image)
            imgtk = ImageTk.PhotoImage(image=img)
            label.imgtk = imgtk
            label.configure(image=imgtk)

    window.after(10, update_frame)

def on_closing():
    print("Menutup aplikasi...")
    keluar_program()

window.protocol("WM_DELETE_WINDOW", on_closing)

try:
    update_frame()
    window.mainloop()
except KeyboardInterrupt:
    keluar_program()
