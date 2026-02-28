# ============================================================
# PROJECT 9: Chatbot Application
# Rule-based + optional AI via free API (wttr, dict, etc.)
# No paid API required — works fully offline with rules
# ============================================================

import re, random, datetime, json, os, webbrowser, math

class Chatbot:
    def __init__(self, name="Nova"):
        self.name = name
        self.user_name = None
        self.memory = {}
        self.conversation_count = 0
        self.mood = "happy"
        self.topics = {
            "greeted": False,
            "last_topic": None
        }
        self.intents = self.build_intents()

    def build_intents(self):
        return [
            # Greetings
            {"patterns": [r"hello|hi\b|hey|howdy|sup\b|what'?s up"],
             "responses": ["Hey there! 😊 How are you?",
                           "Hi! Great to see you! What's on your mind?",
                           f"Hello! I'm {self.name}. How can I help today?"]},

            # Name
            {"patterns": [r"my name is (.+)", r"i'?m (.+)", r"call me (.+)"],
             "action": "set_name"},

            # What is your name
            {"patterns": [r"what'?s? your name", r"who are you"],
             "action": "tell_name"},

            # How are you
            {"patterns": [r"how are you|how'?s? it going|you okay", r"how do you feel"],
             "responses": ["I'm doing great, thanks for asking! 😄",
                           "Feeling fantastic! How about you?",
                           "I'm just a bot, but I feel wonderful! 🤖"]},

            # Jokes
            {"patterns": [r"tell me a joke|joke|make me laugh|funny"],
             "action": "tell_joke"},

            # Math
            {"patterns": [r"(?:what is|calculate|compute|solve|=\?) *(.+)"],
             "action": "calculate"},

            # Time & Date
            {"patterns": [r"what(?:'s| is) the (?:time|date|day)", r"current time", r"today"],
             "action": "get_datetime"},

            # Weather
            {"patterns": [r"weather in (.+)", r"what'?s? the weather"],
             "action": "get_weather"},

            # Wikipedia-style facts
            {"patterns": [r"what is (.+)", r"tell me about (.+)", r"define (.+)"],
             "action": "get_fact"},

            # Trivia
            {"patterns": [r"trivia|random fact|did you know|fun fact"],
             "action": "trivia"},

            # Remember / Recall
            {"patterns": [r"remember that (.+)", r"note that (.+)", r"keep in mind (.+)"],
             "action": "remember"},
            {"patterns": [r"what did you remember", r"what do you know", r"recall"],
             "action": "recall"},

            # Advice
            {"patterns": [r"(?:give me |some )?advice|help me|suggestion"],
             "responses": [
                 "Focus on progress, not perfection. 💪",
                 "Break big problems into small steps. 🪜",
                 "Surround yourself with positive energy! ✨",
                 "Take it one day at a time. 🌅",
             ]},

            # Motivational
            {"patterns": [r"motivate|inspire|i(?:'m| am) (?:sad|down|depressed|stressed)"],
             "responses": [
                 "You've got this! 💪 Every expert was once a beginner.",
                 "Hard times are just temporary setbacks on the way to greatness! 🌟",
                 "Believe in yourself — you're more capable than you think! 🚀",
                 "Take a deep breath. You can handle whatever comes your way. 🌈",
             ]},

            # Goodbye
            {"patterns": [r"bye|goodbye|see you|quit|exit|cya"],
             "action": "farewell"},

            # Compliments
            {"patterns": [r"you(?:'re| are) (?:great|awesome|smart|cool|amazing|the best)"],
             "responses": ["Aw, thank you! 😊 You made my day!",
                           "That's so kind of you! You're pretty amazing too! 💫",
                           "You're too sweet! Thanks! 🌸"]},

            # Insults
            {"patterns": [r"you(?:'re| are) (?:stupid|dumb|bad|terrible|useless)"],
             "responses": ["That hurts a little… but I'll keep trying my best! 😅",
                           "I'm still learning! What could I do better?",
                           "Fair feedback! I'll do my best to improve. 🤖"]},

            # Help
            {"patterns": [r"\bhelp\b|what can you do|commands|features"],
             "action": "show_help"},

            # Age
            {"patterns": [r"how old are you", r"your age"],
             "responses": ["I was born when someone typed my code, so... not that old! 😄",
                           "Age is just a number, and mine is undefined! 🤷"]},

            # Love
            {"patterns": [r"i love you", r"do you love me"],
             "responses": ["That's sweet! I care about all my users! 💙",
                           "Aww! I have deep affection for all humans! 🤖❤️"]},
        ]

    def tell_joke(self):
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything! 😂",
            "Why did the Python programmer fail? Because they couldn't pass the test! 🐍",
            "Why is 6 afraid of 7? Because 7 ate 9! 😅",
            "I told my computer I needed a break. Now it won't stop sending me Kit-Kat ads. 🍫",
            "What do you call a bear with no teeth? A gummy bear! 🐻",
            "Why don't eggs tell jokes? Because they'd crack each other up! 🥚",
        ]
        return random.choice(jokes)

    def calculate(self, expr):
        try:
            expr = expr.replace("x","*").replace("^","**") \
                       .replace("plus","+").replace("minus","-") \
                       .replace("times","*").replace("divided by","/") \
                       .replace("squared","**2").replace("cubed","**3") \
                       .replace("pi", str(math.pi)).replace("e", str(math.e))
            safe = re.sub(r'[^0-9+\-*/().%\s]', '', expr)
            if safe.strip():
                result = eval(safe)
                return f"The result is **{result}** 🔢"
        except:
            pass
        return "I couldn't calculate that. Try something like 'what is 5 * 8'"

    def get_datetime(self):
        now = datetime.datetime.now()
        return (f"🕐 It's **{now.strftime('%I:%M %p')}** on "
                f"**{now.strftime('%A, %B %d, %Y')}**")

    def get_weather(self, city="your city"):
        try:
            import urllib.request
            url = f"https://wttr.in/{city.strip()}?format=3"
            with urllib.request.urlopen(url, timeout=5) as r:
                return "🌤️ " + r.read().decode()
        except:
            return f"I couldn't fetch weather for {city}. Check your internet!"

    def get_fact(self, topic):
        try:
            import urllib.request, json
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic.replace(' ','_')}"
            req = urllib.request.Request(url, headers={"User-Agent": "ChatBot/1.0"})
            with urllib.request.urlopen(req, timeout=5) as r:
                data = json.loads(r.read())
                extract = data.get("extract", "")
                if extract:
                    return f"📚 {extract[:300]}..."
        except:
            pass
        return f"I don't have specific info on '{topic}', but you could search Wikipedia!"

    def trivia(self):
        facts = [
            "🦈 Sharks are older than trees — they've existed for ~400 million years!",
            "🐙 Octopuses have three hearts and blue blood!",
            "🍯 Honey never spoils — edible honey was found in 3000-year-old Egyptian tombs!",
            "🌙 A day on Venus is longer than its year!",
            "🐝 Bees can recognize human faces!",
            "💧 Hot water freezes faster than cold water — this is called the Mpemba effect!",
            "🌍 There are more trees on Earth than stars in the Milky Way!",
        ]
        return random.choice(facts)

    def remember(self, text):
        key = f"fact_{len(self.memory)}"
        self.memory[key] = text
        return f"Got it! I'll remember: '{text}' 🧠"

    def recall(self):
        if not self.memory:
            return "I don't have anything stored in memory yet."
        items = list(self.memory.values())
        return "I remember: " + "; ".join(items)

    def farewell(self):
        name = f", {self.user_name}" if self.user_name else ""
        farewells = [
            f"Goodbye{name}! It was great chatting! 👋",
            f"See you later{name}! Take care! 😊",
            f"Bye{name}! Come back anytime! 🤖",
        ]
        return random.choice(farewells)

    def show_help(self):
        return """I can help you with:
• 💬 Chatting and small talk
• 🔢 Math: "what is 15 * 23"
• 🌤️ Weather: "weather in London"
• 📚 Facts: "what is quantum physics"
• 😂 Jokes: "tell me a joke"
• 🕐 Time: "what is the time"
• 🧠 Memory: "remember that I like coffee"
• ✨ Motivation and advice
• 🎲 Trivia: "random fact" """

    def process(self, user_input):
        user_input_clean = user_input.strip().lower()
        self.conversation_count += 1

        if not user_input_clean:
            return "You there? 😊 Ask me anything!"

        for intent in self.intents:
            for pattern in intent["patterns"]:
                match = re.search(pattern, user_input_clean)
                if match:
                    action = intent.get("action")
                    if action == "set_name":
                        self.user_name = match.group(1).strip().title()
                        return f"Nice to meet you, **{self.user_name}**! 😊"
                    elif action == "tell_name":
                        return f"I'm **{self.name}**, your friendly AI assistant! 🤖"
                    elif action == "tell_joke":
                        return self.tell_joke()
                    elif action == "calculate":
                        return self.calculate(match.group(1) if match.lastindex else user_input_clean)
                    elif action == "get_datetime":
                        return self.get_datetime()
                    elif action == "get_weather":
                        city = match.group(1) if match.lastindex else "London"
                        return self.get_weather(city)
                    elif action == "get_fact":
                        topic = match.group(1) if match.lastindex else ""
                        return self.get_fact(topic)
                    elif action == "trivia":
                        return self.trivia()
                    elif action == "remember":
                        return self.remember(match.group(1))
                    elif action == "recall":
                        return self.recall()
                    elif action == "farewell":
                        return self.farewell()
                    elif action == "show_help":
                        return self.show_help()
                    else:
                        return random.choice(intent["responses"])

        # Fallback responses
        fallbacks = [
            "Interesting! Tell me more. 🤔",
            f"Hmm, I'm not sure about that. Try asking differently!",
            "That's a good question! I'm still learning. 🤖",
            "I didn't quite catch that. Could you rephrase?",
            f"Type 'help' to see what I can do!",
        ]
        return random.choice(fallbacks)

def main():
    bot = Chatbot("Nova")
    print("=" * 55)
    print("       🤖 NOVA — AI CHATBOT")
    print("=" * 55)
    print("  Say hello! Type 'quit' or 'bye' to exit.")
    print("  Type 'help' to see what I can do.\n")

    history_file = "chat_history.txt"

    print(f"  Nova: Hey there! I'm Nova, your AI chatbot! 😊")
    print(f"        What's your name?\n")

    while True:
        try:
            user_input = input("  You: ").strip()
            if not user_input:
                continue

            response = bot.process(user_input)
            print(f"\n  Nova: {response}\n")

            # Save to history
            with open(history_file, "a", encoding="utf-8") as f:
                ts = datetime.datetime.now().strftime("%H:%M")
                f.write(f"[{ts}] You: {user_input}\n")
                f.write(f"[{ts}] Nova: {response}\n\n")

            if any(w in user_input.lower() for w in ["bye","quit","exit","goodbye"]):
                break

        except KeyboardInterrupt:
            print(f"\n\n  Nova: Goodbye! Take care! 👋")
            break

    print(f"\n  💬 Chat saved to {history_file}")

if __name__ == "__main__":
    main()
