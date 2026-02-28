# ============================================================
# PROJECT 5: Voice Assistant
# Requires: pip install SpeechRecognition pyttsx3 requests
#           pip install pyaudio (or pip install pipwin && pipwin install pyaudio on Windows)
# ============================================================

import sys, os, subprocess, datetime, webbrowser, threading, json, time, math, random

def ensure(pkg, import_name=None):
    name = import_name or pkg.replace("-","_")
    try: __import__(name); return True
    except ImportError:
        print(f"  📦 Installing {pkg}...")
        r = subprocess.run([sys.executable,"-m","pip","install",pkg], capture_output=True)
        return r.returncode == 0

ensure("SpeechRecognition", "speech_recognition")
ensure("pyttsx3")
ensure("requests")

import speech_recognition as sr
import pyttsx3
import requests

class VoiceAssistant:
    def __init__(self, name="Aria"):
        self.name = name
        self.recognizer = sr.Recognizer()
        self.engine = pyttsx3.init()
        self.setup_voice()
        self.conversation_history = []
        self.notes = []
        self.reminders = []
        self.running = True

    def setup_voice(self):
        voices = self.engine.getProperty("voices")
        # Try to find a female voice
        for v in voices:
            if "female" in v.name.lower() or "zira" in v.name.lower() or "samantha" in v.name.lower():
                self.engine.setProperty("voice", v.id)
                break
        self.engine.setProperty("rate", 165)
        self.engine.setProperty("volume", 0.9)

    def speak(self, text):
        print(f"  🔊 {self.name}: {text}")
        self.engine.say(text)
        self.engine.runAndWait()

    def listen(self):
        with sr.Microphone() as source:
            print(f"  🎤 Listening...")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            try:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=8)
                text = self.recognizer.recognize_google(audio)
                print(f"  👤 You: {text}")
                return text.lower()
            except sr.WaitTimeoutError:
                return ""
            except sr.UnknownValueError:
                return ""
            except sr.RequestError:
                self.speak("Speech service is unavailable. Use text mode.")
                return ""

    def text_input(self):
        text = input("  > You: ").strip().lower()
        return text

    def get_time(self):
        now = datetime.datetime.now()
        return f"It's {now.strftime('%I:%M %p')} on {now.strftime('%A, %B %d %Y')}"

    def get_weather(self, city="London"):
        try:
            url = f"https://wttr.in/{city}?format=3"
            r = requests.get(url, timeout=5)
            return r.text.strip()
        except:
            return f"Could not fetch weather for {city}."

    def tell_joke(self):
        jokes = [
            "Why do programmers prefer dark mode? Because light attracts bugs!",
            "Why did the Python programmer fail the job interview? Because they couldn't pass the test!",
            "How many programmers does it take to change a light bulb? None — it's a hardware problem.",
            "I told my computer I needed a break. Now it won't stop sending me Kit-Kat ads.",
            "Why is it so hard to explain puns to kleptomaniacs? They always take things literally.",
        ]
        return random.choice(jokes)

    def calculate(self, expression):
        try:
            # Extract math from spoken expression
            expr = expression.replace("plus","+").replace("minus","-") \
                             .replace("times","*").replace("multiplied by","*") \
                             .replace("divided by","/").replace("x","*") \
                             .replace("squared","**2").replace("cubed","**3")
            # Keep only safe characters
            safe = "".join(c for c in expr if c in "0123456789.+-*/() ")
            result = eval(safe)
            return f"The answer is {result}"
        except:
            return "I couldn't calculate that."

    def add_note(self, note_text):
        self.notes.append({"text": note_text, "time": datetime.datetime.now().isoformat()})
        return f"Note saved: {note_text}"

    def read_notes(self):
        if not self.notes:
            return "You have no notes."
        notes_text = ". ".join([f"Note {i+1}: {n['text']}" for i,n in enumerate(self.notes)])
        return notes_text

    def open_website(self, site):
        sites = {
            "google": "https://google.com", "youtube": "https://youtube.com",
            "github": "https://github.com", "gmail": "https://gmail.com",
            "reddit": "https://reddit.com", "twitter": "https://twitter.com",
        }
        url = sites.get(site.lower(), f"https://{site}")
        webbrowser.open(url)
        return f"Opening {site}"

    def get_definition(self, word):
        try:
            url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
            r = requests.get(url, timeout=5).json()
            meaning = r[0]["meanings"][0]["definitions"][0]["definition"]
            return f"{word}: {meaning}"
        except:
            return f"Could not find definition for {word}."

    def process_command(self, command):
        if not command:
            return None

        self.conversation_history.append({"role": "user", "text": command})

        # Greetings
        if any(w in command for w in ["hello","hi","hey","good morning","good evening"]):
            return f"Hello! I'm {self.name}, your voice assistant. How can I help?"

        # Time & Date
        elif any(w in command for w in ["time","date","day","today"]):
            return self.get_time()

        # Weather
        elif "weather" in command:
            words = command.split()
            city = "London"
            for i, w in enumerate(words):
                if w in ("in","at","for") and i+1 < len(words):
                    city = words[i+1]
                    break
            return self.get_weather(city)

        # Jokes
        elif "joke" in command:
            return self.tell_joke()

        # Math
        elif any(w in command for w in ["calculate","compute","what is","how much is"]):
            return self.calculate(command)

        # Notes
        elif "note" in command or "remember" in command:
            note = command.replace("take a note","").replace("note that","") \
                          .replace("remember","").strip()
            if note:
                return self.add_note(note)
            else:
                return self.read_notes()

        elif "read" in command and "note" in command:
            return self.read_notes()

        # Open websites
        elif any(w in command for w in ["open","go to","visit","browse"]):
            for site in ["google","youtube","github","gmail","reddit","twitter"]:
                if site in command:
                    return self.open_website(site)
            return "Which website would you like to open?"

        # Define
        elif "define" in command or "definition" in command or "meaning of" in command:
            words = command.split()
            word = words[-1]
            return self.get_definition(word)

        # System
        elif any(w in command for w in ["quit","exit","bye","goodbye","stop"]):
            self.running = False
            return f"Goodbye! Have a great day!"

        # Help
        elif "help" in command or "what can you" in command:
            return ("I can help you with: time and date, weather, jokes, "
                    "calculations, taking notes, opening websites, defining words, "
                    "and more. Just ask!")

        # Flip a coin
        elif "coin" in command or "flip" in command:
            return f"It's {random.choice(['Heads', 'Tails'])}!"

        # Roll dice
        elif "dice" in command or "roll" in command:
            return f"You rolled a {random.randint(1, 6)}!"

        else:
            return (f"I'm not sure how to help with that. Try asking about "
                    "time, weather, jokes, calculations, or notes.")

    def run(self, use_voice=True):
        self.speak(f"Hello! I'm {self.name}, your personal assistant. How can I help you today?")

        while self.running:
            if use_voice:
                command = self.listen()
                if not command:
                    continue
            else:
                command = self.text_input()
                if not command:
                    continue

            response = self.process_command(command)
            if response:
                self.speak(response)
                self.conversation_history.append({"role": "assistant", "text": response})

def main():
    print("=" * 55)
    print("      🎙️  VOICE ASSISTANT — ARIA")
    print("=" * 55)
    print("  Capabilities:")
    print("  • Time & date  • Weather  • Jokes")
    print("  • Calculator   • Notes    • Open websites")
    print("  • Definitions  • Coin flip / Dice\n")

    print("  Mode: 1) Voice  2) Text")
    choice = input("  Choose (1/2): ").strip()
    use_voice = choice != "2"

    if use_voice:
        try:
            import pyaudio
        except ImportError:
            print("  ⚠️  PyAudio not found. Switching to text mode.")
            print("  To enable voice: pip install pyaudio")
            use_voice = False

    assistant = VoiceAssistant("Aria")
    assistant.run(use_voice=use_voice)

if __name__ == "__main__":
    main()
