# 🐍 15 Intermediate Python Projects

All 15 intermediate-level Python projects from the "60 Python Project Ideas" list.

---

## 📋 Project List

| # | Project | Type | Key Dependencies |
|---|---------|------|-----------------|
| 01 | **Personal Expense Tracker** | Console | `stdlib only` |
| 02 | **PDF Merger / Splitter** | Console | `PyPDF2`, `fpdf2` |
| 03 | **Chat App** | Socket/Console | `stdlib only` |
| 04 | **RSS / Social Notifier** | Console | `feedparser`, `plyer`, `requests` |
| 05 | **Voice Assistant** | Console/Audio | `SpeechRecognition`, `pyttsx3` |
| 06 | **Markdown Editor** | GUI (Tkinter) | `markdown` |
| 07 | **URL Shortener** | Console + Server | `pyshorteners`, `qrcode`, `Pillow` |
| 08 | **Screenshot Tool** | GUI (Tkinter) | `Pillow`, `pyautogui` |
| 09 | **Chatbot** | Console | `stdlib only` + Wikipedia API |
| 10 | **Task Manager (Kanban UI)** | GUI (Tkinter) | `stdlib only` |
| 11 | **Productivity App** | GUI (Tkinter) | `stdlib only` |
| 12 | **Desktop Notifier (OCR)** | Console | `pytesseract`, `plyer`, `pyautogui` |
| 13 | **Face Detection / OpenCV** | Console/GUI | `opencv-python`, `numpy` |
| 14 | **Link Scraper** | Console | `requests`, `beautifulsoup4`, `lxml` |
| 15 | **Job Scraper** | Console | `requests`, `beautifulsoup4`, `lxml` |

---

## 🚀 Quick Start

```bash
# Install all dependencies at once:
pip install PyPDF2 fpdf2 feedparser plyer requests SpeechRecognition pyttsx3 markdown pyshorteners qrcode Pillow pyautogui pytesseract opencv-python numpy beautifulsoup4 lxml

# Run any project:
python 01_expense_tracker.py
python 06_markdown_editor.py
python 10_task_manager_ui.py
python 11_productivity_app.py
```

---

## ⚙️ Special Setup Notes

### Project 03 — Chat App
```bash
# Terminal 1 (server):
python 03_chat_app.py server
# Terminal 2 (client):
python 03_chat_app.py client
# Terminal 3 (another client):
python 03_chat_app.py client
```

### Project 05 — Voice Assistant
- **Voice mode**: Install `pyaudio` (`pip install pyaudio`)
- **Text mode**: Works without any extra setup

### Project 07 — URL Shortener
- Starts a local server on `http://localhost:8080`
- Supports TinyURL and dag.gd APIs

### Project 12 — Desktop Notifier (OCR)
- Requires **Tesseract OCR** installed separately
- Download: https://github.com/UB-Mannheim/tesseract/wiki
- Set path in code if on Windows

### Project 13 — Face Detection
- Webcam required for real-time detection
- Works on any image file for static detection
- All cascades included with OpenCV — no downloads needed

---

## 🎯 Feature Highlights

- **Expense Tracker**: CSV export, monthly budget alerts, category breakdown
- **PDF Merger**: Merge, split, rotate, watermark, page extraction
- **Chat App**: Multi-client, DMs (`/dm user msg`), `/users` command
- **Chatbot**: Math, weather (live), Wikipedia facts, notes, jokes
- **Kanban Board**: Drag-to-column, color cards, search, priorities
- **Productivity App**: Pomodoro + Habit streaks + Goals + Stats
- **Job Scraper**: 2 free API sources, filter, CSV export
- **Link Scraper**: Multi-type extraction, broken link checker, site crawl
- **Face Detection**: Eye/smile detection, blur faces, real-time webcam

---

## 📚 Requirements
- Python **3.8+**
- Tkinter (comes with standard Python; Linux: `sudo apt install python3-tk`)
