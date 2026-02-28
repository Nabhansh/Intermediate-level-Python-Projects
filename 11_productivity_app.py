# ============================================================
# PROJECT 11: Productivity App
# Pomodoro Timer + Habit Tracker + Daily Goals + Focus Stats
# ============================================================

import tkinter as tk
from tkinter import ttk, messagebox
import json, os, datetime, time, threading, math

DB_FILE = "productivity.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE) as f: return json.load(f)
    return {
        "sessions": [],
        "habits": [
            {"id":1,"name":"Exercise 💪","emoji":"💪","streak":0,"last_done":"","color":"#FF6B6B"},
            {"id":2,"name":"Read 📚","emoji":"📚","streak":0,"last_done":"","color":"#4D96FF"},
            {"id":3,"name":"Meditate 🧘","emoji":"🧘","streak":0,"last_done":"","color":"#C77DFF"},
        ],
        "goals": [],
        "settings": {"work_min":25,"short_break":5,"long_break":15,"sessions_before_long":4}
    }

def save_db(db):
    with open(DB_FILE, "w") as f: json.dump(db, f, indent=2)

class ProductivityApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🍅 Productivity Hub")
        self.root.geometry("800x620")
        self.root.configure(bg="#1E1E2E")
        self.db = load_db()

        self.timer_running = False
        self.timer_thread = None
        self.stop_timer = threading.Event()
        self.current_seconds = 0
        self.phase = "work"  # work / short_break / long_break
        self.session_count = 0

        self.build_ui()
        self.reset_timer()

    def build_ui(self):
        # Header
        tk.Label(self.root, text="🍅 PRODUCTIVITY HUB",
                  font=("Arial",18,"bold"), bg="#1E1E2E", fg="#CBA6F7").pack(pady=12)

        # Tab control
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.TNotebook", background="#1E1E2E", borderwidth=0)
        style.configure("Custom.TNotebook.Tab", background="#313244",
                         foreground="white", padding=[15,6], font=("Arial",11))
        style.map("Custom.TNotebook.Tab", background=[("selected","#CBA6F7")],
                   foreground=[("selected","#1E1E2E")])

        self.notebook = ttk.Notebook(self.root, style="Custom.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10)

        self.tab_pomodoro = tk.Frame(self.notebook, bg="#1E1E2E")
        self.tab_habits   = tk.Frame(self.notebook, bg="#1E1E2E")
        self.tab_goals    = tk.Frame(self.notebook, bg="#1E1E2E")
        self.tab_stats    = tk.Frame(self.notebook, bg="#1E1E2E")

        self.notebook.add(self.tab_pomodoro, text="🍅 Pomodoro")
        self.notebook.add(self.tab_habits,   text="🔥 Habits")
        self.notebook.add(self.tab_goals,    text="🎯 Goals")
        self.notebook.add(self.tab_stats,    text="📊 Stats")

        self.build_pomodoro()
        self.build_habits()
        self.build_goals()
        self.build_stats()

    # ── POMODORO ─────────────────────────────────────────────

    def build_pomodoro(self):
        f = self.tab_pomodoro

        # Phase label
        self.phase_label = tk.Label(f, text="Work Session", font=("Arial",14),
                                     bg="#1E1E2E", fg="#89DCEB")
        self.phase_label.pack(pady=(20,5))

        # Session count
        self.session_label = tk.Label(f, text="Session 1/4",
                                       font=("Arial",11), bg="#1E1E2E", fg="#888")
        self.session_label.pack()

        # Canvas timer circle
        self.timer_canvas = tk.Canvas(f, width=220, height=220,
                                       bg="#1E1E2E", highlightthickness=0)
        self.timer_canvas.pack(pady=10)
        self.draw_timer(1.0)

        # Time label (on canvas)
        self.time_display = tk.Label(f, text="25:00",
                                      font=("Consolas",42,"bold"),
                                      bg="#1E1E2E", fg="#CBA6F7")
        self.time_display.place(relx=0.5, rely=0.38, anchor="center")

        # Task label
        self.task_var = tk.StringVar(value="Focus task...")
        tk.Entry(f, textvariable=self.task_var, bg="#313244", fg="#CDD6F4",
                  insertbackground="white", font=("Arial",12), justify=tk.CENTER,
                  width=30).pack(pady=5)

        # Buttons
        btn_frame = tk.Frame(f, bg="#1E1E2E")
        btn_frame.pack(pady=10)
        self.start_btn = tk.Button(btn_frame, text="▶ Start",
                                    command=self.toggle_timer,
                                    bg="#A6E3A1", fg="#1E1E2E",
                                    font=("Arial",13,"bold"), padx=20, pady=8,
                                    relief=tk.FLAT)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="⏮ Reset", command=self.reset_timer,
                   bg="#45475A", fg="white", font=("Arial",11),
                   padx=12, pady=8, relief=tk.FLAT).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="⏭ Skip", command=self.skip_phase,
                   bg="#45475A", fg="white", font=("Arial",11),
                   padx=12, pady=8, relief=tk.FLAT).pack(side=tk.LEFT, padx=5)

        # Settings mini
        settings_frame = tk.Frame(f, bg="#1E1E2E")
        settings_frame.pack(pady=5)
        settings = self.db["settings"]
        tk.Label(settings_frame, text="Work:", bg="#1E1E2E", fg="#888").grid(row=0, column=0)
        self.work_var = tk.IntVar(value=settings["work_min"])
        tk.Spinbox(settings_frame, from_=1, to=90, textvariable=self.work_var,
                    bg="#313244", fg="white", width=4,
                    command=self.update_settings).grid(row=0, column=1, padx=5)
        tk.Label(settings_frame, text="Break:", bg="#1E1E2E", fg="#888").grid(row=0, column=2)
        self.break_var = tk.IntVar(value=settings["short_break"])
        tk.Spinbox(settings_frame, from_=1, to=30, textvariable=self.break_var,
                    bg="#313244", fg="white", width=4,
                    command=self.update_settings).grid(row=0, column=3, padx=5)

    def draw_timer(self, progress):
        """Draw circular progress arc."""
        c = self.timer_canvas
        c.delete("all")
        cx, cy, r = 110, 110, 90
        # Background circle
        c.create_oval(cx-r, cy-r, cx+r, cy+r, outline="#313244", width=8)
        # Progress arc
        if progress > 0:
            extent = -360 * progress
            color = "#A6E3A1" if self.phase == "work" else "#89DCEB"
            c.create_arc(cx-r, cy-r, cx+r, cy+r,
                          start=90, extent=extent,
                          outline=color, width=8, style=tk.ARC)

    def update_timer_display(self):
        m = self.current_seconds // 60
        s = self.current_seconds % 60
        self.time_display.config(text=f"{m:02d}:{s:02d}")
        settings = self.db["settings"]
        total = (settings["work_min"] if self.phase == "work"
                 else settings["short_break"] if self.phase == "short_break"
                 else settings["long_break"]) * 60
        progress = self.current_seconds / total if total > 0 else 0
        self.draw_timer(progress)

    def toggle_timer(self):
        if self.timer_running:
            self.stop_timer.set()
            self.timer_running = False
            self.start_btn.config(text="▶ Start", bg="#A6E3A1")
        else:
            self.stop_timer.clear()
            self.timer_running = True
            self.start_btn.config(text="⏸ Pause", bg="#F9E2AF")
            self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
            self.timer_thread.start()

    def run_timer(self):
        while self.current_seconds > 0 and not self.stop_timer.is_set():
            time.sleep(1)
            if not self.stop_timer.is_set():
                self.current_seconds -= 1
                self.root.after(0, self.update_timer_display)
        if not self.stop_timer.is_set() and self.current_seconds <= 0:
            self.root.after(0, self.phase_complete)

    def phase_complete(self):
        self.timer_running = False
        self.start_btn.config(text="▶ Start", bg="#A6E3A1")
        settings = self.db["settings"]
        if self.phase == "work":
            self.session_count += 1
            # Log session
            self.db["sessions"].append({
                "date": datetime.date.today().isoformat(),
                "task": self.task_var.get(),
                "duration": settings["work_min"]
            })
            save_db(self.db)
            messagebox.showinfo("🍅 Done!", f"Session complete! Take a break! 🎉")
            if self.session_count % settings["sessions_before_long"] == 0:
                self.phase = "long_break"
            else:
                self.phase = "short_break"
        else:
            messagebox.showinfo("⏰ Break done!", "Break over! Time to focus! 💪")
            self.phase = "work"
        self.reset_timer()

    def reset_timer(self):
        if self.timer_running:
            self.stop_timer.set()
            self.timer_running = False
        settings = self.db["settings"]
        if self.phase == "work":
            self.current_seconds = settings["work_min"] * 60
            self.phase_label.config(text="Work Session", fg="#89DCEB")
        elif self.phase == "short_break":
            self.current_seconds = settings["short_break"] * 60
            self.phase_label.config(text="Short Break ☕", fg="#A6E3A1")
        else:
            self.current_seconds = settings["long_break"] * 60
            self.phase_label.config(text="Long Break 🌿", fg="#F9E2AF")

        self.start_btn.config(text="▶ Start", bg="#A6E3A1")
        s_total = self.db["settings"]["sessions_before_long"]
        self.session_label.config(text=f"Session {(self.session_count % s_total)+1}/{s_total}")
        self.update_timer_display()

    def skip_phase(self):
        self.phase = "short_break" if self.phase == "work" else "work"
        self.reset_timer()

    def update_settings(self):
        self.db["settings"]["work_min"] = self.work_var.get()
        self.db["settings"]["short_break"] = self.break_var.get()
        save_db(self.db)
        self.reset_timer()

    # ── HABITS ───────────────────────────────────────────────

    def build_habits(self):
        f = self.tab_habits
        tk.Label(f, text="Daily Habits", font=("Arial",14,"bold"),
                  bg="#1E1E2E", fg="#CBA6F7").pack(pady=15)

        self.habits_container = tk.Frame(f, bg="#1E1E2E")
        self.habits_container.pack(fill=tk.BOTH, expand=True, padx=20)
        self.render_habits()

        # Add habit
        add_frame = tk.Frame(f, bg="#1E1E2E")
        add_frame.pack(pady=10)
        self.new_habit_var = tk.StringVar()
        tk.Entry(add_frame, textvariable=self.new_habit_var, bg="#313244",
                  fg="white", insertbackground="white",
                  font=("Arial",11), width=22).pack(side=tk.LEFT, padx=5)
        tk.Button(add_frame, text="Add Habit", command=self.add_habit,
                   bg="#CBA6F7", fg="#1E1E2E", relief=tk.FLAT, padx=10).pack(side=tk.LEFT)

    def render_habits(self):
        for w in self.habits_container.winfo_children():
            w.destroy()
        today = datetime.date.today().isoformat()
        for habit in self.db["habits"]:
            done_today = habit["last_done"] == today
            row = tk.Frame(self.habits_container, bg="#252535", pady=8, padx=12)
            row.pack(fill=tk.X, pady=4)
            # Check button
            check_text = "✅" if done_today else "⬜"
            tk.Button(row, text=check_text, font=("Arial",16),
                       bg="#252535", relief=tk.FLAT,
                       command=lambda h=habit: self.toggle_habit(h)).pack(side=tk.LEFT)
            # Name
            tk.Label(row, text=habit["name"], font=("Arial",12),
                      bg="#252535", fg="white" if not done_today else "#888").pack(side=tk.LEFT, padx=10)
            # Streak
            streak_color = "#FF6B6B" if habit["streak"] >= 7 else "#FFD93D" if habit["streak"] >= 3 else "#888"
            tk.Label(row, text=f"🔥 {habit['streak']} day streak",
                      bg="#252535", fg=streak_color, font=("Arial",10)).pack(side=tk.RIGHT)
            # Delete
            tk.Button(row, text="🗑", bg="#252535", fg="#888", relief=tk.FLAT,
                       command=lambda h=habit: self.delete_habit(h)).pack(side=tk.RIGHT, padx=5)

    def toggle_habit(self, habit):
        today = datetime.date.today().isoformat()
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        if habit["last_done"] == today:
            # Undo
            habit["last_done"] = yesterday
            habit["streak"] = max(0, habit["streak"] - 1)
        else:
            if habit["last_done"] == yesterday:
                habit["streak"] += 1
            else:
                habit["streak"] = 1
            habit["last_done"] = today
        save_db(self.db)
        self.render_habits()

    def add_habit(self):
        name = self.new_habit_var.get().strip()
        if not name: return
        import random
        colors = ["#FF6B6B","#4D96FF","#C77DFF","#A6E3A1","#F9E2AF"]
        self.db["habits"].append({
            "id": max([h["id"] for h in self.db["habits"]], default=0) + 1,
            "name": name, "emoji": "✨",
            "streak": 0, "last_done": "",
            "color": random.choice(colors)
        })
        self.new_habit_var.set("")
        save_db(self.db)
        self.render_habits()

    def delete_habit(self, habit):
        self.db["habits"] = [h for h in self.db["habits"] if h["id"] != habit["id"]]
        save_db(self.db)
        self.render_habits()

    # ── GOALS ────────────────────────────────────────────────

    def build_goals(self):
        f = self.tab_goals
        tk.Label(f, text="🎯 Daily Goals", font=("Arial",14,"bold"),
                  bg="#1E1E2E", fg="#CBA6F7").pack(pady=15)

        self.goals_container = tk.Frame(f, bg="#1E1E2E")
        self.goals_container.pack(fill=tk.BOTH, expand=True, padx=20)
        self.render_goals()

        add_frame = tk.Frame(f, bg="#1E1E2E")
        add_frame.pack(pady=10)
        self.new_goal_var = tk.StringVar()
        tk.Entry(add_frame, textvariable=self.new_goal_var, bg="#313244",
                  fg="white", insertbackground="white",
                  font=("Arial",11), width=25).pack(side=tk.LEFT, padx=5)
        tk.Button(add_frame, text="Add Goal", command=self.add_goal,
                   bg="#A6E3A1", fg="#1E1E2E", relief=tk.FLAT, padx=10).pack(side=tk.LEFT)
        tk.Button(add_frame, text="Clear Done", command=self.clear_done_goals,
                   bg="#45475A", fg="white", relief=tk.FLAT, padx=8).pack(side=tk.LEFT, padx=5)

    def render_goals(self):
        for w in self.goals_container.winfo_children():
            w.destroy()
        active = [g for g in self.db.get("goals", []) if not g.get("done")]
        done   = [g for g in self.db.get("goals", []) if g.get("done")]
        for goals_list, header in [(active, "Active"), (done, "Completed")]:
            if goals_list:
                tk.Label(self.goals_container, text=header, bg="#1E1E2E",
                          fg="#888", font=("Arial",9)).pack(anchor="w")
                for g in goals_list:
                    row = tk.Frame(self.goals_container, bg="#252535", pady=6, padx=10)
                    row.pack(fill=tk.X, pady=2)
                    done_icon = "✅" if g.get("done") else "⬜"
                    tk.Button(row, text=done_icon, bg="#252535", relief=tk.FLAT,
                               command=lambda goal=g: self.toggle_goal(goal)).pack(side=tk.LEFT)
                    color = "#888" if g.get("done") else "white"
                    tk.Label(row, text=g["title"], bg="#252535", fg=color,
                              font=("Arial",11)).pack(side=tk.LEFT, padx=8)
                    tk.Button(row, text="🗑", bg="#252535", fg="#888", relief=tk.FLAT,
                               command=lambda goal=g: self.delete_goal(goal)).pack(side=tk.RIGHT)

    def toggle_goal(self, goal):
        goal["done"] = not goal.get("done", False)
        save_db(self.db)
        self.render_goals()

    def add_goal(self):
        title = self.new_goal_var.get().strip()
        if not title: return
        self.db.setdefault("goals", []).append({
            "id": len(self.db.get("goals",[])) + 1,
            "title": title, "done": False,
            "date": datetime.date.today().isoformat()
        })
        self.new_goal_var.set("")
        save_db(self.db)
        self.render_goals()

    def delete_goal(self, goal):
        self.db["goals"] = [g for g in self.db.get("goals",[]) if g["id"] != goal["id"]]
        save_db(self.db)
        self.render_goals()

    def clear_done_goals(self):
        self.db["goals"] = [g for g in self.db.get("goals",[]) if not g.get("done")]
        save_db(self.db)
        self.render_goals()

    # ── STATS ────────────────────────────────────────────────

    def build_stats(self):
        f = self.tab_stats
        tk.Label(f, text="📊 Productivity Stats", font=("Arial",14,"bold"),
                  bg="#1E1E2E", fg="#CBA6F7").pack(pady=15)

        self.stats_frame = tk.Frame(f, bg="#1E1E2E")
        self.stats_frame.pack(fill=tk.BOTH, expand=True, padx=20)
        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self.render_stats())
        self.render_stats()

    def render_stats(self):
        if self.notebook.index("current") != 3:
            return
        for w in self.stats_frame.winfo_children():
            w.destroy()
        sessions = self.db.get("sessions", [])
        total_sessions = len(sessions)
        today_sessions = sum(1 for s in sessions if s["date"] == datetime.date.today().isoformat())
        total_minutes = sum(s.get("duration", 25) for s in sessions)
        habits = self.db.get("habits", [])
        max_streak = max((h["streak"] for h in habits), default=0)

        cards = [
            ("🍅 Total Sessions", str(total_sessions), "#FF6B6B"),
            ("📅 Today's Sessions", str(today_sessions), "#4D96FF"),
            ("⏱️  Total Focus Time", f"{total_minutes//60}h {total_minutes%60}m", "#C77DFF"),
            ("🔥 Max Habit Streak", f"{max_streak} days", "#FFD93D"),
        ]
        grid = tk.Frame(self.stats_frame, bg="#1E1E2E")
        grid.pack(pady=10)
        for i, (label, value, color) in enumerate(cards):
            card = tk.Frame(grid, bg=color, padx=20, pady=15, width=160)
            card.grid(row=i//2, column=i%2, padx=8, pady=8)
            tk.Label(card, text=value, font=("Arial",22,"bold"),
                      bg=color, fg="#1E1E2E").pack()
            tk.Label(card, text=label, font=("Arial",9),
                      bg=color, fg="#1E1E2E").pack()

        # Habit streaks
        if habits:
            tk.Label(self.stats_frame, text="Habit Streaks:",
                      bg="#1E1E2E", fg="#888", font=("Arial",10)).pack(anchor="w")
            for h in habits:
                row = tk.Frame(self.stats_frame, bg="#252535", pady=4, padx=10)
                row.pack(fill=tk.X, pady=2)
                tk.Label(row, text=h["name"], bg="#252535", fg="white",
                          font=("Arial",10), width=20, anchor="w").pack(side=tk.LEFT)
                bar_len = min(h["streak"] * 5, 150)
                bar = tk.Frame(row, bg=h.get("color","#CBA6F7"), height=14, width=bar_len)
                bar.pack(side=tk.LEFT, padx=5)
                tk.Label(row, text=f"{h['streak']}d", bg="#252535",
                          fg=h.get("color","#CBA6F7"), font=("Arial",9)).pack(side=tk.LEFT)

if __name__ == "__main__":
    root = tk.Tk()
    app = ProductivityApp(root)
    root.mainloop()
