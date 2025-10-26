import tkinter as tk
from PIL import Image, ImageTk
import cv2
import time
import sys

# Tkinter window
window = tk.Tk()
window.title("Scan Otomatis")
label = tk.Label(window)
label.pack()

# Durasi
AUTO_OFF = 5  # durasi kamera aktif (dalam detik)

# Kamera
cap = None
waktu_mulai = time.time()

def aktifkan_kamera():
    global cap, waktu_mulai
    cap = cv2.VideoCapture(0)
    cap.set(3, 640)
    cap.set(4, 480)
    if cap.isOpened():
        waktu_mulai = time.time()
        print("Kamera AKTIF selama 5 detik...")
    else:
        print("Gagal membuka kamera")
        cap = None

def matikan_kamera():
    global cap
    if cap:
        cap.release()
        cap = None
    print("Kamera NONAKTIF")
    label.configure(image='')
    label.imgtk = None

def keluar_program():
    print("Selesai. Menutup aplikasi...")
    matikan_kamera()
    window.destroy()
    sys.exit(0)

def update_frame():
    global cap, waktu_mulai

    # Auto-off kamera setelah 5 detik
    if time.time() - waktu_mulai >= AUTO_OFF:
        keluar_program()
        return

    # Tampilkan frame jika kamera aktif
    if cap:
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
    aktifkan_kamera()
    update_frame()
    window.mainloop()
except KeyboardInterrupt:
    keluar_program()
