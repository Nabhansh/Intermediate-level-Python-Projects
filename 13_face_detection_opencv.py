# ============================================================
# PROJECT 13: Face Detection / OpenCV
# Requires: pip install opencv-python pillow numpy
# ============================================================

import sys, os, subprocess

def ensure(pkg, imp=None):
    try: __import__(imp or pkg)
    except ImportError:
        print(f"  📦 Installing {pkg}...")
        subprocess.run([sys.executable,"-m","pip","install",pkg], capture_output=True)

ensure("opencv-python", "cv2")
ensure("Pillow", "PIL")
ensure("numpy", "numpy")

import cv2
import numpy as np

# Cascade classifiers (built into OpenCV)
FACE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
EYE_CASCADE  = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
SMILE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_smile.xml')
FULL_BODY_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_fullbody.xml')

def detect_faces_image(image_path, output_path=None, detect_eyes=True, detect_smile=False):
    """Detect faces in a static image."""
    img = cv2.imread(image_path)
    if img is None:
        print(f"  ❌ Could not load image: {image_path}")
        return

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    faces = FACE_CASCADE.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(30,30)
    )

    print(f"  👤 Faces detected: {len(faces)}")

    for i, (x, y, w, h) in enumerate(faces):
        # Draw rectangle around face
        cv2.rectangle(img, (x,y), (x+w,y+h), (0,255,0), 2)
        cv2.putText(img, f"Face {i+1}", (x, y-10),
                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

        roi_gray = gray[y:y+h, x:x+w]
        roi_color = img[y:y+h, x:x+w]

        if detect_eyes:
            eyes = EYE_CASCADE.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=10)
            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(roi_color, (ex,ey), (ex+ew,ey+eh), (255,0,0), 2)
            print(f"    👁️  Eyes in face {i+1}: {len(eyes)}")

        if detect_smile:
            smiles = SMILE_CASCADE.detectMultiScale(roi_gray, scaleFactor=1.8, minNeighbors=20)
            for (sx, sy, sw, sh) in smiles:
                cv2.rectangle(roi_color, (sx,sy), (sx+sw,sy+sh), (0,0,255), 2)

    # Save output
    if output_path is None:
        base = os.path.splitext(image_path)[0]
        output_path = base + "_detected.jpg"

    cv2.imwrite(output_path, img)
    print(f"  ✅ Saved: {output_path}")

    # Show result
    cv2.imshow("Face Detection Result", img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    return len(faces)

def detect_faces_webcam(detect_eyes=True, detect_smile=True, blur_faces=False, save_snapshots=False):
    """Real-time face detection via webcam."""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("  ❌ Cannot open webcam!")
        print("  Make sure your webcam is connected and not in use.")
        return

    print("  🎥 Webcam opened. Press:")
    print("     'q' = Quit")
    print("     's' = Save snapshot")
    print("     'b' = Toggle blur")
    print("     'e' = Toggle eyes")
    print("     'm' = Toggle smile")

    show_eyes = detect_eyes
    show_smile = detect_smile
    do_blur = blur_faces
    snapshot_count = 0
    fps_time = cv2.getTickCount()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("  ❌ Failed to read frame")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray_eq = cv2.equalizeHist(gray)

        faces = FACE_CASCADE.detectMultiScale(
            gray_eq, scaleFactor=1.1, minNeighbors=5, minSize=(50,50)
        )

        # FPS
        fps = cv2.getTickFrequency() / (cv2.getTickCount() - fps_time)
        fps_time = cv2.getTickCount()
        cv2.putText(frame, f"FPS: {fps:.0f}", (10,25),
                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)

        # Face count
        cv2.putText(frame, f"Faces: {len(faces)}", (10,55),
                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

        for (x, y, w, h) in faces:
            if do_blur:
                # Blur the face region
                face_roi = frame[y:y+h, x:x+w]
                blurred = cv2.GaussianBlur(face_roi, (99,99), 30)
                frame[y:y+h, x:x+w] = blurred
            else:
                cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)

            roi_gray  = gray[y:y+h, x:x+w]
            roi_color = frame[y:y+h, x:x+w]

            if show_eyes:
                eyes = EYE_CASCADE.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=10)
                for (ex,ey,ew,eh) in eyes:
                    cv2.rectangle(roi_color, (ex,ey), (ex+ew,ey+eh), (255,100,0), 2)

            if show_smile:
                smiles = SMILE_CASCADE.detectMultiScale(roi_gray, scaleFactor=1.8, minNeighbors=20)
                for (sx,sy,sw,sh) in smiles:
                    cv2.putText(roi_color, "😊", (sx, sy),
                                 cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 2)

        # Status overlay
        status = f"Eyes:{'ON' if show_eyes else 'OFF'} Smile:{'ON' if show_smile else 'OFF'} Blur:{'ON' if do_blur else 'OFF'}"
        cv2.putText(frame, status, (10, frame.shape[0]-10),
                     cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200,200,200), 1)

        cv2.imshow("🤖 Real-time Face Detection — Press Q to quit", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            snapshot_count += 1
            fname = f"snapshot_{snapshot_count:03d}.jpg"
            cv2.imwrite(fname, frame)
            print(f"  📸 Snapshot saved: {fname}")
        elif key == ord('b'):
            do_blur = not do_blur
            print(f"  Blur: {'ON' if do_blur else 'OFF'}")
        elif key == ord('e'):
            show_eyes = not show_eyes
        elif key == ord('m'):
            show_smile = not show_smile

    cap.release()
    cv2.destroyAllWindows()
    print(f"  ✅ Session ended. Snapshots taken: {snapshot_count}")

def count_people_image(image_path):
    """Count people in image using full body detection."""
    img = cv2.imread(image_path)
    if img is None:
        print(f"  ❌ Cannot load: {image_path}"); return
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bodies = FULL_BODY_CASCADE.detectMultiScale(gray, scaleFactor=1.05, minNeighbors=3, minSize=(30,80))
    for (x,y,w,h) in bodies:
        cv2.rectangle(img, (x,y), (x+w,y+h), (0,255,255), 2)
    print(f"  👥 People detected: {len(bodies)}")
    out = os.path.splitext(image_path)[0] + "_people.jpg"
    cv2.imwrite(out, img)
    cv2.imshow("People Detection", img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def apply_filter(image_path, filter_name):
    """Apply artistic filters to image."""
    img = cv2.imread(image_path)
    if img is None:
        print("  ❌ Cannot load image."); return

    filters = {
        "grayscale": lambda i: cv2.cvtColor(i, cv2.COLOR_BGR2GRAY),
        "blur":      lambda i: cv2.GaussianBlur(i, (15,15), 0),
        "edge":      lambda i: cv2.Canny(cv2.cvtColor(i,cv2.COLOR_BGR2GRAY), 100, 200),
        "cartoon":   lambda i: cv2.stylization(i, sigma_s=60, sigma_r=0.4),
        "pencil":    lambda i: cv2.pencilSketch(i, sigma_s=60, sigma_r=0.07, shade_factor=0.05)[1],
        "sharpen":   lambda i: cv2.filter2D(i, -1, np.array([[0,-1,0],[-1,5,-1],[0,-1,0]])),
        "sepia":     None
    }

    if filter_name == "sepia":
        sepia_matrix = np.array([[0.272,0.534,0.131],
                                   [0.349,0.686,0.168],
                                   [0.393,0.769,0.189]])
        result = cv2.transform(img, sepia_matrix)
        result = np.clip(result, 0, 255).astype(np.uint8)
    elif filter_name in filters:
        result = filters[filter_name](img)
    else:
        print(f"  Unknown filter: {filter_name}"); return

    out = os.path.splitext(image_path)[0] + f"_{filter_name}.jpg"
    cv2.imwrite(out, result)
    print(f"  ✅ Filter applied: {out}")
    cv2.imshow(f"Filter: {filter_name}", result)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def main():
    print("=" * 55)
    print("    👤 FACE DETECTION / OPENCV")
    print("=" * 55)
    print("  Powered by OpenCV Haar Cascades\n")

    while True:
        print("  1. 📸 Detect faces in image file")
        print("  2. 🎥 Real-time webcam face detection")
        print("  3. 👥 Count people in image")
        print("  4. 🎨 Apply image filter")
        print("  5. 📷 Test webcam")
        print("  6. 🚪 Quit")
        choice = input("\n  Choose: ").strip()

        if choice == "1":
            path = input("  Image path: ").strip()
            if os.path.exists(path):
                eyes = input("  Detect eyes? (y/n, default=y): ").lower() != "n"
                smile = input("  Detect smiles? (y/n): ").lower() == "y"
                detect_faces_image(path, detect_eyes=eyes, detect_smile=smile)
            else:
                print(f"  ❌ File not found: {path}")

        elif choice == "2":
            blur = input("  Blur detected faces? (y/n): ").lower() == "y"
            detect_faces_webcam(blur_faces=blur)

        elif choice == "3":
            path = input("  Image path: ").strip()
            if os.path.exists(path): count_people_image(path)
            else: print(f"  ❌ Not found: {path}")

        elif choice == "4":
            path = input("  Image path: ").strip()
            print("  Filters: grayscale, blur, edge, cartoon, pencil, sharpen, sepia")
            f = input("  Filter name: ").strip().lower()
            if os.path.exists(path): apply_filter(path, f)
            else: print("  ❌ File not found.")

        elif choice == "5":
            cap = cv2.VideoCapture(0)
            if cap.isOpened():
                print("  ✅ Webcam works! Press any key to close.")
                ret, frame = cap.read()
                if ret:
                    cv2.imshow("Webcam Test", frame)
                    cv2.waitKey(0)
                    cv2.destroyAllWindows()
                cap.release()
            else:
                print("  ❌ No webcam found.")

        elif choice == "6":
            print("\n  👋 Bye!"); break

if __name__ == "__main__":
    main()
