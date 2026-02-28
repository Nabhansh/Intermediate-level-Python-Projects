# ============================================================
# PROJECT 10: Task Manager (Full UI - Tkinter)
# Kanban-style board: Todo → In Progress → Done
# ============================================================

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, colorchooser
import json, os, datetime, random

DB_FILE = "taskmanager.json"

COLUMNS = ["📋 Todo", "🔄 In Progress", "✅ Done"]

PRIORITIES = {"🔴 High": "#FF6B6B", "🟡 Medium": "#FFD93D", "🟢 Low": "#6BCB77"}

COLORS = ["#FF6B6B","#FFD93D","#6BCB77","#4D96FF","#C77DFF","#F4A261","#2EC4B6"]

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE) as f: return json.load(f)
    # Seed with sample tasks
    return {
        "tasks": [
            {"id": 1, "title": "Plan project requirements", "desc": "List all features needed",
             "priority": "🔴 High", "column": "📋 Todo",
             "color": "#4D96FF", "tags": ["planning"],
             "created": datetime.date.today().isoformat(), "due": ""},
            {"id": 2, "title": "Design database schema", "desc": "ERD and table design",
             "priority": "🟡 Medium", "column": "🔄 In Progress",
             "color": "#C77DFF", "tags": ["design"],
             "created": datetime.date.today().isoformat(), "due": ""},
            {"id": 3, "title": "Write unit tests", "desc": "Cover all major functions",
             "priority": "🟢 Low", "column": "✅ Done",
             "color": "#6BCB77", "tags": ["testing"],
             "created": datetime.date.today().isoformat(), "due": ""},
        ],
        "next_id": 4
    }

def save_db(db):
    with open(DB_FILE, "w") as f: json.dump(db, f, indent=2)

class TaskCard(tk.Frame):
    def __init__(self, parent, task, app, **kwargs):
        super().__init__(parent, bg=task["color"], bd=0, cursor="hand2", **kwargs)
        self.task = task
        self.app = app
        self.build()
        self.bind_events()

    def build(self):
        # Header: color bar
        header = tk.Frame(self, bg=self.task["color"], height=4)
        header.pack(fill=tk.X)

        # Card body
        body = tk.Frame(self, bg="#2A2A3E", padx=10, pady=8)
        body.pack(fill=tk.X, padx=2, pady=(0,2))

        # Title
        tk.Label(body, text=self.task["title"], font=("Arial",11,"bold"),
                  bg="#2A2A3E", fg="white", anchor="w",
                  wraplength=200, justify=tk.LEFT).pack(fill=tk.X)

        # Description
        if self.task.get("desc"):
            tk.Label(body, text=self.task["desc"][:60], font=("Arial",9),
                      bg="#2A2A3E", fg="#888", anchor="w",
                      wraplength=200, justify=tk.LEFT).pack(fill=tk.X)

        # Footer: priority + date
        footer = tk.Frame(body, bg="#2A2A3E")
        footer.pack(fill=tk.X, pady=(4,0))

        prio = self.task.get("priority","🟡 Medium")
        pcolor = PRIORITIES.get(prio, "#FFD93D")
        tk.Label(footer, text=prio, font=("Arial",8), bg=pcolor,
                  fg="#1E1E2E", padx=4, pady=1).pack(side=tk.LEFT)

        if self.task.get("due"):
            tk.Label(footer, text=f"📅{self.task['due']}", font=("Arial",8),
                      bg="#2A2A3E", fg="#888").pack(side=tk.RIGHT)

        if self.task.get("tags"):
            tags_str = " ".join(f"#{t}" for t in self.task["tags"])
            tk.Label(body, text=tags_str, font=("Arial",8),
                      bg="#2A2A3E", fg="#89B4FA").pack(anchor="w")

        # Action buttons
        btn_frame = tk.Frame(body, bg="#2A2A3E")
        btn_frame.pack(fill=tk.X, pady=(4,0))
        for symbol, cmd in [("✏️", self.edit), ("🗑️", self.delete), ("→", self.move_right), ("←", self.move_left)]:
            tk.Button(btn_frame, text=symbol, command=cmd,
                       bg="#313244", fg="white", relief=tk.FLAT,
                       padx=4, font=("Arial",9)).pack(side=tk.LEFT, padx=1)

    def bind_events(self):
        self.bind("<Double-Button-1>", lambda e: self.edit())

    def edit(self):
        self.app.open_task_dialog(self.task)

    def delete(self):
        if messagebox.askyesno("Delete", f"Delete '{self.task['title']}'?"):
            self.app.db["tasks"] = [t for t in self.app.db["tasks"] if t["id"] != self.task["id"]]
            save_db(self.app.db)
            self.app.refresh_board()

    def move_right(self):
        idx = COLUMNS.index(self.task["column"])
        if idx < len(COLUMNS) - 1:
            self.task["column"] = COLUMNS[idx + 1]
            save_db(self.app.db)
            self.app.refresh_board()

    def move_left(self):
        idx = COLUMNS.index(self.task["column"])
        if idx > 0:
            self.task["column"] = COLUMNS[idx - 1]
            save_db(self.app.db)
            self.app.refresh_board()

class TaskManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Task Manager — Kanban Board")
        self.root.geometry("1000x700")
        self.root.configure(bg="#1E1E2E")
        self.db = load_db()
        self.search_var = tk.StringVar()
        self.filter_priority = tk.StringVar(value="All")
        self.build_ui()
        self.refresh_board()

    def build_ui(self):
        # Top bar
        topbar = tk.Frame(self.root, bg="#2A2A3E", pady=8)
        topbar.pack(fill=tk.X)

        tk.Label(topbar, text="📋 KANBAN TASK MANAGER",
                  font=("Arial",16,"bold"), bg="#2A2A3E",
                  fg="#CBA6F7").pack(side=tk.LEFT, padx=20)

        tk.Button(topbar, text="➕ Add Task",
                   command=lambda: self.open_task_dialog(None),
                   bg="#A6E3A1", fg="#1E1E2E",
                   font=("Arial",11), padx=12, pady=4,
                   relief=tk.FLAT).pack(side=tk.LEFT, padx=10)

        # Search
        tk.Entry(topbar, textvariable=self.search_var, bg="#313244",
                  fg="white", font=("Arial",10), insertbackground="white",
                  width=20).pack(side=tk.LEFT, padx=5)
        tk.Button(topbar, text="🔍", command=self.refresh_board,
                   bg="#313244", fg="white", relief=tk.FLAT).pack(side=tk.LEFT)

        # Priority filter
        prio_options = ["All"] + list(PRIORITIES.keys())
        ttk.Combobox(topbar, values=prio_options,
                      textvariable=self.filter_priority,
                      width=14, state="readonly").pack(side=tk.LEFT, padx=5)
        self.filter_priority.trace("w", lambda *a: self.refresh_board())

        # Stats
        self.stats_label = tk.Label(topbar, text="", bg="#2A2A3E",
                                     fg="#888", font=("Arial",10))
        self.stats_label.pack(side=tk.RIGHT, padx=20)

        # Board
        self.board_frame = tk.Frame(self.root, bg="#1E1E2E")
        self.board_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.column_frames = {}
        self.column_lists = {}

        for i, col in enumerate(COLUMNS):
            col_frame = tk.Frame(self.board_frame, bg="#252535", bd=0)
            col_frame.grid(row=0, column=i, sticky="nsew", padx=5)
            self.board_frame.columnconfigure(i, weight=1)
            self.board_frame.rowconfigure(0, weight=1)

            # Header
            col_color = ["#CBA6F7","#89DCEB","#A6E3A1"][i]
            tk.Label(col_frame, text=col, font=("Arial",13,"bold"),
                      bg=col_color, fg="#1E1E2E",
                      pady=8).pack(fill=tk.X)

            # Scrollable list
            canvas = tk.Canvas(col_frame, bg="#252535", highlightthickness=0)
            scroll = tk.Scrollbar(col_frame, command=canvas.yview)
            scroll.pack(side=tk.RIGHT, fill=tk.Y)
            canvas.pack(fill=tk.BOTH, expand=True)
            canvas.configure(yscrollcommand=scroll.set)

            inner = tk.Frame(canvas, bg="#252535")
            canvas_window = canvas.create_window((0,0), window=inner, anchor="nw")
            inner.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
            canvas.bind("<Configure>", lambda e, cw=canvas_window, c=canvas: c.itemconfig(cw, width=c.winfo_width()))
            canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

            self.column_frames[col] = inner

    def refresh_board(self):
        # Clear existing cards
        for col_frame in self.column_frames.values():
            for w in col_frame.winfo_children():
                w.destroy()

        search = self.search_var.get().strip().lower()
        prio_filter = self.filter_priority.get()

        counts = {col: 0 for col in COLUMNS}

        for task in self.db["tasks"]:
            if search and search not in task["title"].lower() and search not in task.get("desc","").lower():
                continue
            if prio_filter != "All" and task.get("priority") != prio_filter:
                continue

            col = task["column"]
            if col in self.column_frames:
                card = TaskCard(self.column_frames[col], task, self, width=230)
                card.pack(fill=tk.X, padx=5, pady=4)
                counts[col] += 1

        total = sum(counts.values())
        done = counts.get("✅ Done", 0)
        pct = int(done/total*100) if total else 0
        self.stats_label.config(text=f"Total: {total}  |  Done: {done}  |  Progress: {pct}%")

    def open_task_dialog(self, task=None):
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Task" if task is None else "Edit Task")
        dialog.geometry("400x450")
        dialog.configure(bg="#1E1E2E")
        dialog.grab_set()

        fields = {}
        labels_entries = [
            ("Title *", "title", task["title"] if task else ""),
            ("Description", "desc", task.get("desc","") if task else ""),
            ("Due Date (YYYY-MM-DD)", "due", task.get("due","") if task else ""),
            ("Tags (comma separated)", "tags", ",".join(task.get("tags",[])) if task else ""),
        ]
        for label, key, default in labels_entries:
            tk.Label(dialog, text=label, bg="#1E1E2E", fg="#888", font=("Arial",9)).pack(anchor="w", padx=15)
            e = tk.Entry(dialog, bg="#313244", fg="white", insertbackground="white", font=("Arial",11))
            e.insert(0, default)
            e.pack(fill=tk.X, padx=15, pady=(0,8))
            fields[key] = e

        # Priority
        tk.Label(dialog, text="Priority", bg="#1E1E2E", fg="#888", font=("Arial",9)).pack(anchor="w", padx=15)
        prio_var = tk.StringVar(value=task.get("priority","🟡 Medium") if task else "🟡 Medium")
        prio_menu = ttk.Combobox(dialog, values=list(PRIORITIES.keys()), textvariable=prio_var,
                                   state="readonly")
        prio_menu.pack(fill=tk.X, padx=15, pady=(0,8))

        # Column
        tk.Label(dialog, text="Column", bg="#1E1E2E", fg="#888", font=("Arial",9)).pack(anchor="w", padx=15)
        col_var = tk.StringVar(value=task["column"] if task else "📋 Todo")
        col_menu = ttk.Combobox(dialog, values=COLUMNS, textvariable=col_var, state="readonly")
        col_menu.pack(fill=tk.X, padx=15, pady=(0,8))

        # Color
        chosen_color = [task.get("color", random.choice(COLORS)) if task else random.choice(COLORS)]
        color_btn = tk.Button(dialog, text=f"🎨 Card Color: {chosen_color[0]}",
                               bg=chosen_color[0], fg="white", relief=tk.FLAT)
        color_btn.pack(fill=tk.X, padx=15, pady=(0,8))
        def pick_color():
            c = colorchooser.askcolor(title="Card Color", color=chosen_color[0])
            if c[1]:
                chosen_color[0] = c[1]
                color_btn.config(bg=c[1], text=f"🎨 Card Color: {c[1]}")
        color_btn.config(command=pick_color)

        def save():
            title = fields["title"].get().strip()
            if not title:
                messagebox.showwarning("Required", "Title is required!")
                return
            tags = [t.strip() for t in fields["tags"].get().split(",") if t.strip()]
            if task:
                task.update({
                    "title": title, "desc": fields["desc"].get().strip(),
                    "due": fields["due"].get().strip(), "tags": tags,
                    "priority": prio_var.get(), "column": col_var.get(),
                    "color": chosen_color[0]
                })
            else:
                new_task = {
                    "id": self.db["next_id"],
                    "title": title, "desc": fields["desc"].get().strip(),
                    "due": fields["due"].get().strip(), "tags": tags,
                    "priority": prio_var.get(), "column": col_var.get(),
                    "color": chosen_color[0],
                    "created": datetime.date.today().isoformat()
                }
                self.db["tasks"].append(new_task)
                self.db["next_id"] += 1
            save_db(self.db)
            dialog.destroy()
            self.refresh_board()

        tk.Button(dialog, text="💾 Save Task", command=save,
                   bg="#A6E3A1", fg="#1E1E2E",
                   font=("Arial",12,"bold"), pady=8,
                   relief=tk.FLAT).pack(fill=tk.X, padx=15, pady=10)

if __name__ == "__main__":
    root = tk.Tk()
    app = TaskManagerApp(root)
    root.mainloop()
