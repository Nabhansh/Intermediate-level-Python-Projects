# ============================================================
# PROJECT 8: Screenshot Tool
# Requires: pip install Pillow pyautogui
# ============================================================

import os, sys, time, subprocess, threading, datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

def ensure(pkg, imp=None):
    try: __import__(imp or pkg)
    except ImportError:
        subprocess.run([sys.executable,"-m","pip","install",pkg], capture_output=True)

ensure("Pillow", "PIL")
ensure("pyautogui")

from PIL import Image, ImageTk, ImageDraw, ImageFilter, ImageEnhance
import pyautogui

SAVE_DIR = os.path.join(os.path.expanduser("~"), "Screenshots")
os.makedirs(SAVE_DIR, exist_ok=True)

class ScreenshotTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Screenshot Tool")
        self.root.geometry("520x600")
        self.root.configure(bg="#1E1E2E")
        self.root.resizable(False, False)
        self.screenshots = []
        self.current_img = None
        self.delay = 0
        self.build_ui()

    def build_ui(self):
        # Title
        tk.Label(self.root, text="📸 Screenshot Tool", font=("Arial",18,"bold"),
                  bg="#1E1E2E", fg="#CBA6F7").pack(pady=15)

        # Delay setting
        delay_frame = tk.Frame(self.root, bg="#1E1E2E")
        delay_frame.pack(pady=5)
        tk.Label(delay_frame, text="Delay (sec):", bg="#1E1E2E", fg="white").pack(side=tk.LEFT)
        self.delay_var = tk.IntVar(value=0)
        for v in [0,1,2,3,5,10]:
            tk.Radiobutton(delay_frame, text=str(v), variable=self.delay_var, value=v,
                            bg="#1E1E2E", fg="white", selectcolor="#313244",
                            activebackground="#1E1E2E").pack(side=tk.LEFT, padx=4)

        # Capture buttons
        btn_frame = tk.Frame(self.root, bg="#1E1E2E")
        btn_frame.pack(pady=10)

        btn_cfg = {"font":("Arial",11),"width":18,"pady":8,"relief":tk.FLAT,"cursor":"hand2"}
        tk.Button(btn_frame, text="📷 Full Screen",
                   bg="#CBA6F7", fg="#1E1E2E", command=self.capture_full,
                   **btn_cfg).grid(row=0, column=0, padx=5, pady=4)
        tk.Button(btn_frame, text="🪟 Active Window",
                   bg="#89DCEB", fg="#1E1E2E", command=self.capture_window,
                   **btn_cfg).grid(row=0, column=1, padx=5, pady=4)
        tk.Button(btn_frame, text="✂️  Region",
                   bg="#A6E3A1", fg="#1E1E2E", command=self.capture_region,
                   **btn_cfg).grid(row=1, column=0, padx=5, pady=4)
        tk.Button(btn_frame, text="⏱️  Auto Capture",
                   bg="#F9E2AF", fg="#1E1E2E", command=self.auto_capture,
                   **btn_cfg).grid(row=1, column=1, padx=5, pady=4)

        # Preview
        tk.Label(self.root, text="Preview:", bg="#1E1E2E", fg="#888",
                  font=("Arial",10)).pack()
        self.preview_label = tk.Label(self.root, bg="#313244",
                                       width=460, height=200, cursor="hand2")
        self.preview_label.pack(pady=5)
        self.preview_label.bind("<Double-Button-1>", lambda e: self.open_in_viewer())

        # Action buttons
        action_frame = tk.Frame(self.root, bg="#1E1E2E")
        action_frame.pack(pady=5)
        for text, cmd, color in [
            ("💾 Save",       self.save_screenshot, "#A6E3A1"),
            ("📋 Copy",       self.copy_to_clipboard, "#89B4FA"),
            ("🎨 Edit",       self.edit_screenshot,   "#F38BA8"),
            ("🗂️ Open Folder",self.open_folder,       "#FAB387"),
        ]:
            tk.Button(action_frame, text=text, command=cmd,
                       bg=color, fg="#1E1E2E", font=("Arial",10),
                       padx=8, pady=5, relief=tk.FLAT).pack(side=tk.LEFT, padx=3)

        # History
        tk.Label(self.root, text="History:", bg="#1E1E2E", fg="#888",
                  font=("Arial",10)).pack(anchor="w", padx=10)
        self.history_list = tk.Listbox(self.root, bg="#313244", fg="#CDD6F4",
                                        height=4, font=("Consolas",9),
                                        selectbackground="#45475A")
        self.history_list.pack(fill=tk.X, padx=10, pady=(0,5))
        self.history_list.bind("<<ListboxSelect>>", self.load_from_history)

        # Status
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(self.root, textvariable=self.status_var, bg="#2A2A3E",
                  fg="#888", font=("Arial",9)).pack(fill=tk.X)

    def set_status(self, msg):
        self.status_var.set(f"  {msg}")

    def do_capture(self, capture_fn):
        delay = self.delay_var.get()
        if delay:
            self.set_status(f"Capturing in {delay}s...")
            self.root.after(delay * 1000, lambda: self._execute_capture(capture_fn))
        else:
            self.root.after(200, lambda: self._execute_capture(capture_fn))

    def _execute_capture(self, fn):
        try:
            img = fn()
            if img:
                self.current_img = img
                self.show_preview(img)
                self.set_status(f"Captured! {img.size[0]}x{img.size[1]}px")
        except Exception as e:
            self.set_status(f"Error: {e}")

    def capture_full(self):
        self.root.iconify()
        def fn():
            time.sleep(0.3)
            img = pyautogui.screenshot()
            self.root.deiconify()
            return img
        self.do_capture(fn)

    def capture_window(self):
        self.root.iconify()
        def fn():
            time.sleep(0.3)
            img = pyautogui.screenshot()
            self.root.deiconify()
            return img
        self.do_capture(fn)

    def capture_region(self):
        """Simple region capture by asking for coordinates."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Region Capture")
        dialog.geometry("280x200")
        dialog.configure(bg="#1E1E2E")
        labels = ["X:", "Y:", "Width:", "Height:"]
        defaults = [0, 0, 800, 600]
        entries = []
        for i, (label, default) in enumerate(zip(labels, defaults)):
            tk.Label(dialog, text=label, bg="#1E1E2E", fg="white").grid(row=i, column=0, padx=10, pady=4, sticky="e")
            e = tk.Entry(dialog, bg="#313244", fg="white", width=8)
            e.insert(0, str(default))
            e.grid(row=i, column=1, padx=10, pady=4)
            entries.append(e)

        def do():
            try:
                x, y, w, h = [int(e.get()) for e in entries]
                dialog.destroy()
                self.root.iconify()
                time.sleep(0.3)
                img = pyautogui.screenshot(region=(x, y, w, h))
                self.root.deiconify()
                self.current_img = img
                self.show_preview(img)
                self.set_status(f"Region captured! {w}x{h}")
            except Exception as e:
                self.set_status(f"Error: {e}")
                dialog.destroy()

        tk.Button(dialog, text="Capture", command=do, bg="#A6E3A1",
                   fg="#1E1E2E", font=("Arial",11)).grid(row=4, column=0, columnspan=2, pady=10)

    def auto_capture(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Auto Capture")
        dialog.geometry("250x150")
        dialog.configure(bg="#1E1E2E")
        tk.Label(dialog, text="Interval (seconds):", bg="#1E1E2E", fg="white").pack(pady=10)
        interval_var = tk.IntVar(value=5)
        tk.Spinbox(dialog, from_=1, to=60, textvariable=interval_var,
                    bg="#313244", fg="white", width=6).pack()
        tk.Label(dialog, text="Count:", bg="#1E1E2E", fg="white").pack(pady=5)
        count_var = tk.IntVar(value=5)
        tk.Spinbox(dialog, from_=1, to=100, textvariable=count_var,
                    bg="#313244", fg="white", width=6).pack()

        def start():
            interval = interval_var.get()
            count = count_var.get()
            dialog.destroy()
            self.set_status(f"Auto-capturing {count} shots every {interval}s...")
            def run():
                for i in range(count):
                    time.sleep(interval)
                    img = pyautogui.screenshot()
                    fname = self.save_auto(img, i+1)
                    self.root.after(0, lambda: self.show_preview(img))
                    self.root.after(0, lambda f=fname: self.set_status(f"Auto: saved {f}"))
            threading.Thread(target=run, daemon=True).start()

        tk.Button(dialog, text="Start", command=start, bg="#A6E3A1", fg="#1E1E2E").pack(pady=8)

    def save_auto(self, img, n):
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = os.path.join(SAVE_DIR, f"auto_{ts}_{n}.png")
        img.save(fname)
        return fname

    def show_preview(self, img):
        thumb = img.copy()
        thumb.thumbnail((460, 200))
        photo = ImageTk.PhotoImage(thumb)
        self.preview_label.config(image=photo)
        self.preview_label.image = photo
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.screenshots.insert(0, img)
        self.history_list.insert(0, f"[{ts}] {img.size[0]}x{img.size[1]}")
        if len(self.screenshots) > 10:
            self.screenshots.pop()
            self.history_list.delete(10)

    def save_screenshot(self):
        if not self.current_img:
            messagebox.showwarning("No Screenshot", "Take a screenshot first!")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default = os.path.join(SAVE_DIR, f"screenshot_{ts}.png")
        path = filedialog.asksaveasfilename(initialfile=default,
            defaultextension=".png",
            filetypes=[("PNG","*.png"),("JPEG","*.jpg"),("BMP","*.bmp")])
        if path:
            self.current_img.save(path)
            self.set_status(f"Saved: {os.path.basename(path)}")

    def copy_to_clipboard(self):
        if not self.current_img:
            messagebox.showwarning("No Screenshot", "Take a screenshot first!"); return
        try:
            import io
            output = io.BytesIO()
            self.current_img.save(output, "BMP")
            data = output.getvalue()[14:]  # Remove BMP header for clipboard
            output.close()
            # Windows clipboard
            import ctypes
            ctypes.windll.user32.OpenClipboard(0)
            ctypes.windll.user32.EmptyClipboard()
            ctypes.windll.user32.SetClipboardData(8, ctypes.create_string_buffer(data, len(data)))
            ctypes.windll.user32.CloseClipboard()
            self.set_status("Copied to clipboard!")
        except:
            self.set_status("Clipboard copy not supported on this OS. Use Save instead.")

    def edit_screenshot(self):
        if not self.current_img:
            messagebox.showwarning("No Screenshot", "Take a screenshot first!"); return
        dialog = tk.Toplevel(self.root)
        dialog.title("Quick Edit")
        dialog.geometry("300x220")
        dialog.configure(bg="#1E1E2E")
        tk.Label(dialog, text="Quick Edits", font=("Arial",13,"bold"),
                  bg="#1E1E2E", fg="white").pack(pady=10)
        btn_style = {"bg":"#313244","fg":"white","width":22,"pady":5,"relief":tk.FLAT}
        orig = self.current_img.copy()

        def apply(fn):
            self.current_img = fn(orig.copy())
            self.show_preview(self.current_img)
            self.set_status("Edit applied!")

        for label, fn in [
            ("Grayscale",   lambda i: i.convert("L").convert("RGB")),
            ("Blur",        lambda i: i.filter(ImageFilter.BLUR)),
            ("Enhance Contrast", lambda i: ImageEnhance.Contrast(i).enhance(1.5)),
            ("Flip Horizontal",  lambda i: i.transpose(Image.FLIP_LEFT_RIGHT)),
            ("Reset",       lambda i: orig.copy()),
        ]:
            tk.Button(dialog, text=label, command=lambda f=fn: apply(f), **btn_style).pack(pady=2)

    def open_in_viewer(self):
        if self.current_img:
            self.current_img.show()

    def open_folder(self):
        os.startfile(SAVE_DIR) if sys.platform == "win32" else os.system(f"xdg-open '{SAVE_DIR}'")

    def load_from_history(self, event):
        sel = self.history_list.curselection()
        if sel:
            idx = sel[0]
            if idx < len(self.screenshots):
                self.current_img = self.screenshots[idx]
                self.show_preview(self.current_img)

if __name__ == "__main__":
    root = tk.Tk()
    app = ScreenshotTool(root)
    root.mainloop()
