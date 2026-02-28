# ============================================================
# PROJECT 12: Desktop Notifier (OCR + Computer Vision)
# Screenshots text via OCR, clipboard monitor, custom alerts
# Requires: pip install pillow pytesseract pyautogui plyer
#           Install Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki
# ============================================================

import sys, os, subprocess, time, threading, datetime, json

def ensure(pkg, imp=None):
    try: __import__(imp or pkg)
    except ImportError:
        subprocess.run([sys.executable,"-m","pip","install",pkg], capture_output=True)

for p,i in [("Pillow","PIL"),("pyautogui","pyautogui"),("plyer","plyer"),("pytesseract","pytesseract")]:
    ensure(p,i)

from PIL import Image, ImageGrab, ImageFilter, ImageEnhance
import pyautogui
from plyer import notification

try:
    import pytesseract
    # Windows: set path if needed
    if sys.platform == "win32":
        possible_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
        for p in possible_paths:
            if os.path.exists(p):
                pytesseract.pytesseract.tesseract_cmd = p
                break
    OCR_AVAILABLE = True
except:
    OCR_AVAILABLE = False

CONFIG_FILE = "notifier_config.json"
LOG_FILE = "notifications_log.txt"

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f: return json.load(f)
    return {
        "keywords": ["error", "warning", "urgent", "deadline", "meeting"],
        "check_interval": 5,
        "monitor_clipboard": True,
        "ocr_region": None,
        "scheduled": []
    }

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f: json.dump(cfg, f, indent=2)

def send_desktop_notification(title, message, timeout=6):
    try:
        notification.notify(title=title[:50], message=message[:200],
                             app_name="Desktop Notifier", timeout=timeout)
    except:
        pass
    # Always log
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {title}: {message}\n")
    print(f"  🔔 [{ts}] {title}: {message[:80]}")

def ocr_screenshot(region=None):
    """Take screenshot and extract text using OCR."""
    if not OCR_AVAILABLE:
        return ""
    try:
        if region:
            img = pyautogui.screenshot(region=region)
        else:
            img = pyautogui.screenshot()
        # Preprocess for better OCR
        img = img.convert("L")  # Grayscale
        img = ImageEnhance.Contrast(img).enhance(2.0)
        img = img.filter(ImageFilter.SHARPEN)
        text = pytesseract.image_to_string(img)
        return text
    except Exception as e:
        return ""

def monitor_screen_for_keywords(cfg, stop_event):
    """Monitor screen text for specified keywords."""
    print(f"  👁️  Monitoring screen for keywords: {cfg['keywords']}")
    last_found = set()

    while not stop_event.is_set():
        text = ocr_screenshot(cfg.get("ocr_region"))
        text_lower = text.lower()

        for keyword in cfg["keywords"]:
            if keyword.lower() in text_lower:
                key = f"{keyword}_{datetime.datetime.now().minute}"
                if key not in last_found:
                    last_found.add(key)
                    # Find context around keyword
                    idx = text_lower.find(keyword.lower())
                    context = text[max(0,idx-30):idx+60].strip().replace("\n"," ")
                    send_desktop_notification(
                        f"🔍 Keyword: '{keyword}'",
                        f"Found on screen: ...{context}..."
                    )

        # Keep cache small
        if len(last_found) > 100:
            last_found.clear()

        stop_event.wait(cfg["check_interval"])

def monitor_clipboard(cfg, stop_event):
    """Monitor clipboard for keyword changes."""
    print("  📋 Monitoring clipboard...")
    last_text = ""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()

        while not stop_event.is_set():
            try:
                current = root.clipboard_get()
                if current != last_text and len(current) > 3:
                    last_text = current
                    for kw in cfg["keywords"]:
                        if kw.lower() in current.lower():
                            send_desktop_notification(
                                f"📋 Clipboard: '{kw}'",
                                current[:150]
                            )
                            break
            except:
                pass
            stop_event.wait(1)
        root.destroy()
    except Exception as e:
        print(f"  Clipboard monitor error: {e}")

def ocr_image_file(image_path):
    """Extract text from an image file."""
    if not OCR_AVAILABLE:
        print("  ❌ OCR not available. Install Tesseract.")
        return
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        print(f"\n  📄 Extracted Text from {os.path.basename(image_path)}:")
        print("  " + "─"*50)
        print(text)
        print("  " + "─"*50)
        # Save to file
        out = image_path.rsplit(".",1)[0] + "_ocr.txt"
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"  ✅ Saved to: {out}")
    except Exception as e:
        print(f"  ❌ OCR error: {e}")

def screenshot_and_ocr():
    """Take a screenshot and extract text."""
    if not OCR_AVAILABLE:
        print("  ❌ OCR not available.")
        return
    print("  📸 Taking screenshot in 3 seconds...")
    time.sleep(3)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"ocr_screenshot_{ts}.png"
    img = pyautogui.screenshot()
    img.save(fname)
    print(f"  ✅ Screenshot saved: {fname}")
    print("  🔍 Extracting text...")
    text = pytesseract.image_to_string(img)
    print("\n  Extracted Text Preview:")
    print(text[:500])
    out = fname.replace(".png","_text.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"\n  ✅ Full text saved to: {out}")

def schedule_notification(cfg):
    """Add a scheduled notification."""
    print("\n  --- SCHEDULE NOTIFICATION ---")
    title = input("  Title: ").strip()
    message = input("  Message: ").strip()
    time_str = input("  Time (HH:MM, 24h format): ").strip()
    try:
        datetime.datetime.strptime(time_str, "%H:%M")
        cfg.setdefault("scheduled", []).append({
            "title": title, "message": message, "time": time_str, "active": True
        })
        save_config(cfg)
        print(f"  ✅ Scheduled: '{title}' at {time_str}")
    except ValueError:
        print("  Invalid time format!")

def check_scheduled(cfg, stop_event):
    """Background thread to check scheduled notifications."""
    while not stop_event.is_set():
        now = datetime.datetime.now().strftime("%H:%M")
        for sched in cfg.get("scheduled", []):
            if sched.get("active") and sched["time"] == now:
                send_desktop_notification(f"⏰ {sched['title']}", sched["message"])
                sched["active"] = False
                save_config(cfg)
        stop_event.wait(30)

def view_log():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, encoding="utf-8") as f:
            lines = f.readlines()
        recent = lines[-20:]
        print(f"\n  Last {len(recent)} notifications:")
        print("  " + "─"*50)
        for line in recent:
            print("  " + line.strip())
    else:
        print("  No log yet.")

def main():
    cfg = load_config()
    print("=" * 55)
    print("    🔔 DESKTOP NOTIFIER (OCR + CV)")
    print("=" * 55)
    print(f"  OCR (Tesseract): {'✅ Available' if OCR_AVAILABLE else '❌ Not installed'}")
    if not OCR_AVAILABLE:
        print("  Install: https://github.com/UB-Mannheim/tesseract/wiki")

    stop_event = threading.Event()
    active_threads = []

    while True:
        print("\n  1. 🚀 Start full monitor (screen + clipboard)")
        print("  2. 👁️  Start screen OCR monitor only")
        print("  3. 📋 Start clipboard monitor only")
        print("  4. ⏰ Schedule a notification")
        print("  5. 📸 Take screenshot + OCR")
        print("  6. 🖼️  OCR from image file")
        print("  7. 🔑 Manage keywords")
        print("  8. 📋 View notification log")
        print("  9. 🧪 Send test notification")
        print("  10. ⏹ Stop monitoring")
        print("  11. 🚪 Quit")
        choice = input("\n  Choose: ").strip()

        if choice in ("1", "2", "3"):
            stop_event.clear()
            if choice in ("1","2") and OCR_AVAILABLE:
                t = threading.Thread(target=monitor_screen_for_keywords,
                                      args=(cfg, stop_event), daemon=True)
                t.start(); active_threads.append(t)
            if choice in ("1","3"):
                t = threading.Thread(target=monitor_clipboard,
                                      args=(cfg, stop_event), daemon=True)
                t.start(); active_threads.append(t)
            t = threading.Thread(target=check_scheduled,
                                  args=(cfg, stop_event), daemon=True)
            t.start(); active_threads.append(t)
            print("  ✅ Monitoring started. Press Enter to stop or use option 10.")

        elif choice == "4": schedule_notification(cfg)
        elif choice == "5": screenshot_and_ocr()

        elif choice == "6":
            path = input("  Image path: ").strip()
            if os.path.exists(path): ocr_image_file(path)
            else: print(f"  ❌ File not found: {path}")

        elif choice == "7":
            print(f"  Current keywords: {cfg['keywords']}")
            action = input("  (a)dd / (r)emove / (b)ack: ").strip().lower()
            if action == "a":
                kw = input("  Keyword: ").strip().lower()
                if kw and kw not in cfg["keywords"]:
                    cfg["keywords"].append(kw)
                    save_config(cfg)
                    print(f"  ✅ Added: {kw}")
            elif action == "r":
                kw = input("  Remove keyword: ").strip().lower()
                if kw in cfg["keywords"]:
                    cfg["keywords"].remove(kw)
                    save_config(cfg)
                    print(f"  ✅ Removed: {kw}")

        elif choice == "8": view_log()
        elif choice == "9":
            send_desktop_notification("🧪 Test", "Desktop notifier is working!")

        elif choice == "10":
            stop_event.set()
            active_threads.clear()
            print("  ⏹ Monitoring stopped.")

        elif choice == "11":
            stop_event.set()
            print("\n  👋 Bye!")
            break

if __name__ == "__main__":
    main()
