import json
import os,cv2,numpy as np
from PIL import Image
from datetime import datetime
base_dir="dataset"
def capture_faces(user_id, save_folder=base_dir):
    user_folder = os.path.join(save_folder, user_id)
    if not os.path.exists(user_folder):
        os.makedirs(user_folder)

    # Load Haar Cascade untuk deteksi wajah
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')

    cap = cv2.VideoCapture(0)
    count = 0
    cap.set(3, 640)  # Width
    cap.set(4, 480)  # Height
    minW = 0.1 * cap.get(3)
    minH = 0.1 * cap.get(4)
    while count < 50:  # Misalnya, ambil 10 gambar untuk setiap pengguna
        ret, frame = cap.read()
        if not ret:
            print("Tidak dapat mengakses kamera.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
            face = gray[y:y+h, x:x+w]
            print(np.average(face))
            face_resize=cv2.resize(face,(220,220))
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            file_path = os.path.join(user_folder, f"{user_id}_{timestamp}_{count}.jpg")
            cv2.imwrite(file_path, face_resize)
            count += 1
        cv2.imshow("Capturing Faces", frame)

        if cv2.waitKey(1) & 0xFF == ord('q') or count >= 10:
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"Captured {count} images for user {user_id}")

def train_or_update_user_data(training_dir, model_save_path, target_user, target_label):
    face_recognizer = cv2.face.LBPHFaceRecognizer.create()
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')

    log_file = f"{target_user}_trained_images.log"
    trained_images = get_trained_images(log_file, target_user)
    faces = []
    labels = []

    user_path = os.path.join(training_dir, target_user)
    new_images = []

    # Pastikan folder user ada
    if os.path.isdir(user_path):
        for file in os.listdir(user_path):
            if file.endswith(("jpg", "jpeg", "png")):
                image_path = os.path.join(user_path, file)
                if image_path in trained_images:
                    continue  # Skip image yang sudah dilatih sebelumnya

                image = Image.open(image_path).convert("L")
                image_np = np.array(image, "uint8")
                detected_faces = face_cascade.detectMultiScale(image_np, 1.2, 5)
                for (x, y, w, h) in detected_faces:
                    faces.append(image_np)
                    labels.append(target_label)
                    new_images.append(image_path)
                    print(f"Detected faces in {file}: {detected_faces}")

        print(f"Data wajah ditemukan untuk user {target_user}: {len(faces)} gambar baru.")
    else:
        print(f"Folder user {target_user} tidak ditemukan.")

    if faces:
        # Update model dengan data baru
        if os.path.exists(model_save_path):
            face_recognizer.read(model_save_path)
            face_recognizer.update(faces, np.array(labels))
        else:
            face_recognizer.train(faces, np.array(labels))
        face_recognizer.save(model_save_path)
        print(f"Data baru untuk user {target_user} ditambahkan ke model dan disimpan di {model_save_path}.")

        # Update daftar gambar yang telah dilatih
        update_trained_images(log_file, new_images)
    else:
        print(f"Tidak ada wajah baru untuk user {target_user}.")

def check_label_in_model(model_path, target_label):
    """Periksa apakah label sudah ada di model."""
    face_recognizer = cv2.face.LBPHFaceRecognizer.create()

    if os.path.exists(model_path):
        face_recognizer.read(model_path)
        # Ambil semua label di model
        labels = face_recognizer.getLabels()
        return target_label in labels
    return False
def get_trained_images(log_file, user_folder):
    """Membaca daftar gambar yang sudah dilatih dari file log."""
    trained_images = set()
    if os.path.exists(log_file):
        with open(log_file, "r") as file:
            trained_images = set(file.read().splitlines())
    return trained_images

def update_trained_images(log_file, new_images):
    """Menambahkan gambar baru yang telah dilatih ke file log."""
    with open(log_file, "a") as file:
        for image in new_images:
            file.write(f"{image}\n")

def recognize_from_video(model_path, label_to_user):
    recognizer = cv2.face.LBPHFaceRecognizer.create()
    recognizer.read(model_path)
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')

    cap = cv2.VideoCapture(0)
    cap.set(3, 680)  # Width
    cap.set(4, 480)  # Height
    minW = 0.1 * cap.get(3)
    minH = 0.1 * cap.get(4)
    print("Mulai prediksi dari video...")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Gagal membuka video.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.2, 5, minSize=(round(minW), round(minH)))

        for (x, y, w, h) in faces:
            face_image = gray[y:y+h, x:x+w]
            face_image=cv2.resize(face_image,(220,220))
            label, confidence = recognizer.predict(face_image)
            label_name = [key for key, value in label_to_user.items() if value == label]
            label_name = label_name[0] if label_name else "Unknown"
            akurasi=f'{label}_{confidence}'
            print(akurasi)
            if confidence < 50:
                label_text ="  {0}%".format(round(100 - confidence))
                color = (0, 255, 0)
            else:
                label_text ="  {0}%".format(round(100 - confidence))
                color = (0, 0, 255)
            # Menambahkan teks dan kotak wajah
            cv2.putText(frame, label_text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
            cv2.putText(frame, label_name, (x+100,y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

        # Menampilkan frame hasil prediksi
        cv2.imshow("Recognize Wajah", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


def recognize_from_image(image_path, model_path, label_to_user):
    # Load the trained model
    recognizer = cv2.face.LBPHFaceRecognizer.create()
    recognizer.read(model_path)

    # Load the face detection model
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')

    # Read the image
    image = cv2.imread(image_path)
    if image is None:
        print(f"Error: Could not load image at {image_path}")
        return

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Detect faces in the image
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(30,30))

    # Loop through all detected faces
    for (x, y, w, h) in faces:
        face_image = gray[y:y+h, x:x+w]
        label, confidence = recognizer.predict(face_image)
        label_name = [key for key, value in label_to_user.items() if value == label]
        label_name = label_name[0] if label_name else "Unknown"
        # label_name=  label_to_user.get(label, "Unknown")
        akurasi=f'{label}_{confidence}'
        print(akurasi)
        if confidence < 50:
            label_text ="  {0}%".format(round(100 - confidence))
            color = (0, 255, 0)
        else:
            label_text ="  {0}%".format(round(100 - confidence))
            color = (0, 0, 255)
        # Menambahkan teks dan kotak wajah
        cv2.putText(image, label_text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
        cv2.putText(image, label_name, (x+100,y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        cv2.rectangle(image, (x, y), (x + w, y + h), (255, 0, 0), 2)

    # Show the image with prediction
    cv2.imshow("Face Recognition", image)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


# capture_faces("Fahmi")



training_dir = "datasetnewwawa"
model_save_path = "lbph_model.xml"
save_path_new='lbph_model.xml'
# model_save_new='/home/fahmi-lenovo-arch/file_fahmi/python/buat_pa_linux/buat_pa_wajah_be/hasiltraining/lbph_model.xml'
label_to_user_path = "label_to_user.json"
image_path='image_test/Fahmi_20250503_113849_1.jpeg'
image_path2 = 'imagefromraspi/Bagas_20241125_141518_4.jpeg'

# # image_path2='D:/its me/file fahmi/pemrograman/python/inteillj/sistem_pengenalan_wajah/sistem_pengenalan_input_wajah/datasetnew/Bagas/Bagas_20241112_224357_0.jpg'
# label_to_user = train_model(training_dir, model_save_path,label_to_user_path,22232)
labelnew={103744:'Fahmi'}
# update_training_data(
#     training_dir=training_dir,
#     model_save_path=model_save_path,
#     target_user="Messi",
#     target_label=23434234 # Misalnya label 10 untuk user baru
# )
# train_or_update_user_data(
#     training_dir=base_dir,
#     model_save_path=model_save_path,
#     target_user="Fahmi",
#     target_label=103744  # Label untuk user Bagas
# )
labetouser={label: user for user, label in labelnew.items()}
# recognize_from_image(image_path, model_save_path, labetouser)
#
# capture_image('image_test',"Fahmi")
#
recognize_from_video(model_save_path, labetouser)
