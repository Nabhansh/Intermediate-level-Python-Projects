# ============================================================
# PROJECT 6: Markdown Editor (Tkinter GUI)
# Live preview, syntax highlighting, file save/open
# Requires: pip install markdown
# ============================================================

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font
import subprocess, sys, os

def ensure(pkg):
    try: __import__(pkg)
    except ImportError:
        subprocess.run([sys.executable,"-m","pip","install",pkg], capture_output=True)

ensure("markdown")
import markdown

class MarkdownEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("Markdown Editor")
        self.root.geometry("1100x700")
        self.current_file = None
        self.modified = False
        self.build_ui()
        self.bind_shortcuts()
        self.load_sample()
        self.update_preview()

    def build_ui(self):
        self.root.configure(bg="#1E1E2E")

        # Toolbar
        toolbar = tk.Frame(self.root, bg="#2A2A3E", pady=4)
        toolbar.pack(fill=tk.X)

        btn_style = {"bg":"#3A3A5E","fg":"white","relief":tk.FLAT,
                      "padx":10,"pady":4,"font":("Arial",10),"cursor":"hand2"}

        for text, cmd in [
            ("📂 Open",   self.open_file),
            ("💾 Save",   self.save_file),
            ("💾 Save As",self.save_as),
            ("📄 New",    self.new_file),
            ("📤 Export HTML", self.export_html),
        ]:
            tk.Button(toolbar, text=text, command=cmd, **btn_style).pack(side=tk.LEFT, padx=2)

        # Insert buttons
        sep = tk.Frame(toolbar, width=2, bg="#555", height=28)
        sep.pack(side=tk.LEFT, padx=6, pady=2)
        for text, insert_text in [
            ("B",   "**bold**"),
            ("I",   "_italic_"),
            ("H1",  "# "),
            ("H2",  "## "),
            ("```", "```\ncode\n```"),
            ("🔗",  "[text](url)"),
            ("📷",  "![alt](image.png)"),
            ("─",   "---\n"),
        ]:
            tk.Button(toolbar, text=text, command=lambda t=insert_text: self.insert_text(t),
                       **btn_style, width=3).pack(side=tk.LEFT, padx=1)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status = tk.Label(self.root, textvariable=self.status_var,
                           bg="#2A2A3E", fg="#888", font=("Arial", 9),
                           anchor="w", padx=10)
        status.pack(fill=tk.X, side=tk.BOTTOM)

        # Main paned area
        paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL,
                                sashrelief=tk.RAISED, bg="#1E1E2E", sashwidth=5)
        paned.pack(fill=tk.BOTH, expand=True)

        # Left: Editor
        left_frame = tk.Frame(paned, bg="#1E1E2E")
        tk.Label(left_frame, text="✍️  EDITOR", bg="#2A2A3E", fg="#AAB",
                  font=("Arial", 10, "bold"), anchor="w", padx=10).pack(fill=tk.X)

        editor_scroll = tk.Scrollbar(left_frame)
        editor_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.editor = tk.Text(
            left_frame, wrap=tk.WORD,
            bg="#1E1E2E", fg="#CDD6F4", insertbackground="#F5C2E7",
            font=("Consolas", 13), undo=True, maxundo=50,
            yscrollcommand=editor_scroll.set,
            padx=15, pady=10, selectbackground="#45475A"
        )
        self.editor.pack(fill=tk.BOTH, expand=True)
        editor_scroll.config(command=self.editor.yview)

        # Right: Preview
        right_frame = tk.Frame(paned, bg="#1E1E2E")
        tk.Label(right_frame, text="👁️  PREVIEW", bg="#2A2A3E", fg="#AAB",
                  font=("Arial", 10, "bold"), anchor="w", padx=10).pack(fill=tk.X)

        preview_scroll = tk.Scrollbar(right_frame)
        preview_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.preview = tk.Text(
            right_frame, wrap=tk.WORD,
            bg="#313244", fg="#CDD6F4",
            font=("Georgia", 13), state=tk.DISABLED,
            yscrollcommand=preview_scroll.set,
            padx=20, pady=10
        )
        self.preview.pack(fill=tk.BOTH, expand=True)
        preview_scroll.config(command=self.preview.yview)

        paned.add(left_frame, minsize=300)
        paned.add(right_frame, minsize=300)
        paned.sash_place(0, 540, 0)

        # Configure preview tags
        self.setup_preview_tags()

        # Bind editor changes
        self.editor.bind("<<Modified>>", self.on_edit)

    def setup_preview_tags(self):
        """Configure text tags for rendered markdown appearance."""
        self.preview.tag_configure("h1", font=("Georgia", 22, "bold"), foreground="#CBA6F7", spacing3=10)
        self.preview.tag_configure("h2", font=("Georgia", 18, "bold"), foreground="#89DCEB", spacing3=8)
        self.preview.tag_configure("h3", font=("Georgia", 15, "bold"), foreground="#A6E3A1", spacing3=6)
        self.preview.tag_configure("bold", font=("Georgia", 13, "bold"), foreground="#F9E2AF")
        self.preview.tag_configure("italic", font=("Georgia", 13, "italic"))
        self.preview.tag_configure("code", font=("Consolas", 11), background="#45475A",
                                    foreground="#F38BA8", relief=tk.RAISED)
        self.preview.tag_configure("blockquote", foreground="#9399B2", lmargin1=20, lmargin2=20)
        self.preview.tag_configure("hr", foreground="#45475A")
        self.preview.tag_configure("link", foreground="#89B4FA", underline=True)
        self.preview.tag_configure("list_item", lmargin1=20, lmargin2=30)

    def on_edit(self, event=None):
        if self.editor.edit_modified():
            self.modified = True
            self.update_title()
            self.update_status()
            self.editor.edit_modified(False)
            self.root.after(300, self.update_preview)

    def update_preview(self):
        """Render markdown to preview pane."""
        text = self.editor.get("1.0", tk.END)
        html = markdown.markdown(text, extensions=["extra", "codehilite", "toc"])

        self.preview.config(state=tk.NORMAL)
        self.preview.delete("1.0", tk.END)

        # Simple rendering using text tags
        import re
        lines = text.split("\n")
        for line in lines:
            if line.startswith("### "):
                self.preview.insert(tk.END, line[4:] + "\n", "h3")
            elif line.startswith("## "):
                self.preview.insert(tk.END, line[3:] + "\n", "h2")
            elif line.startswith("# "):
                self.preview.insert(tk.END, line[2:] + "\n", "h1")
            elif line.startswith("> "):
                self.preview.insert(tk.END, "│ " + line[2:] + "\n", "blockquote")
            elif line.startswith("---") or line.startswith("***"):
                self.preview.insert(tk.END, "─" * 60 + "\n", "hr")
            elif re.match(r'^[-*+] ', line) or re.match(r'^\d+\. ', line):
                clean = re.sub(r'^[-*+\d.]+\s', '', line)
                self.preview.insert(tk.END, "  • " + clean + "\n", "list_item")
            elif line.startswith("```"):
                pass
            else:
                # Inline bold/italic/code
                self.render_inline(line + "\n")

        self.preview.config(state=tk.DISABLED)

    def render_inline(self, text):
        import re
        patterns = [
            (r'\*\*(.+?)\*\*', "bold"),
            (r'`(.+?)`', "code"),
            (r'\*(.+?)\*', "italic"),
            (r'_(.+?)_', "italic"),
        ]
        remaining = text
        pos = 0
        result = []

        # Simple approach: find first match, render before it plain, render match styled
        while remaining:
            earliest = None
            earliest_tag = None
            earliest_match = None

            for pattern, tag in patterns:
                m = re.search(pattern, remaining)
                if m and (earliest is None or m.start() < earliest):
                    earliest = m.start()
                    earliest_tag = tag
                    earliest_match = m

            if earliest_match:
                before = remaining[:earliest_match.start()]
                if before:
                    self.preview.insert(tk.END, before)
                self.preview.insert(tk.END, earliest_match.group(1), earliest_tag)
                remaining = remaining[earliest_match.end():]
            else:
                self.preview.insert(tk.END, remaining)
                break

    def insert_text(self, text):
        try:
            sel_start = self.editor.index(tk.SEL_FIRST)
            sel_end = self.editor.index(tk.SEL_LAST)
            selected = self.editor.get(sel_start, sel_end)
            self.editor.delete(sel_start, sel_end)
            if "text" in text and selected:
                text = text.replace("text", selected)
        except tk.TclError:
            pass
        self.editor.insert(tk.INSERT, text)
        self.editor.focus()

    def load_sample(self):
        sample = """# Welcome to Markdown Editor 📝

## Features
- **Live preview** as you type
- Syntax highlighting
- File open/save support
- Export to HTML

## Code Example

```python
def greet(name):
    print(f"Hello, {name}!")

greet("World")
```

## Formatting

**Bold text** and _italic text_ are supported.

> This is a blockquote

---

### Links & Images
[Visit GitHub](https://github.com)

1. First item
2. Second item
3. Third item
"""
        self.editor.insert("1.0", sample)
        self.editor.edit_modified(False)

    def update_title(self):
        fname = os.path.basename(self.current_file) if self.current_file else "Untitled"
        mod = " *" if self.modified else ""
        self.root.title(f"Markdown Editor — {fname}{mod}")

    def update_status(self):
        content = self.editor.get("1.0", tk.END)
        words = len(content.split())
        lines = int(self.editor.index(tk.END).split(".")[0]) - 1
        chars = len(content)
        self.status_var.set(f"  Words: {words}  |  Lines: {lines}  |  Chars: {chars}  |  "
                             + (self.current_file or "Untitled"))

    def new_file(self):
        if self.modified and not messagebox.askyesno("Unsaved", "Discard changes?"):
            return
        self.editor.delete("1.0", tk.END)
        self.current_file = None
        self.modified = False
        self.update_title()

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Markdown","*.md *.markdown"),("All","*.*")])
        if path:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.editor.delete("1.0", tk.END)
            self.editor.insert("1.0", content)
            self.current_file = path
            self.modified = False
            self.update_title()
            self.update_preview()

    def save_file(self):
        if self.current_file:
            with open(self.current_file, "w", encoding="utf-8") as f:
                f.write(self.editor.get("1.0", tk.END))
            self.modified = False
            self.update_title()
            self.status_var.set(f"  ✅ Saved: {self.current_file}")
        else:
            self.save_as()

    def save_as(self):
        path = filedialog.asksaveasfilename(defaultextension=".md",
            filetypes=[("Markdown","*.md"),("Text","*.txt"),("All","*.*")])
        if path:
            self.current_file = path
            self.save_file()

    def export_html(self):
        text = self.editor.get("1.0", tk.END)
        html_content = markdown.markdown(text, extensions=["extra", "toc"])
        full_html = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<style>
  body {{ font-family: Georgia, serif; max-width: 800px; margin: 40px auto;
          background: #1e1e2e; color: #cdd6f4; padding: 20px; }}
  h1,h2,h3 {{ color: #cba6f7; }}
  code {{ background: #313244; padding: 2px 5px; border-radius: 3px; }}
  pre {{ background: #313244; padding: 15px; border-radius: 8px; overflow-x: auto; }}
  blockquote {{ border-left: 3px solid #cba6f7; margin-left: 0; padding-left: 20px; color: #9399b2; }}
  a {{ color: #89b4fa; }}
  hr {{ border-color: #45475a; }}
</style>
</head><body>{html_content}</body></html>"""
        path = filedialog.asksaveasfilename(defaultextension=".html",
            filetypes=[("HTML","*.html"),("All","*.*")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(full_html)
            self.status_var.set(f"  ✅ Exported: {path}")

    def bind_shortcuts(self):
        self.root.bind("<Control-s>", lambda e: self.save_file())
        self.root.bind("<Control-o>", lambda e: self.open_file())
        self.root.bind("<Control-n>", lambda e: self.new_file())

if __name__ == "__main__":
    root = tk.Tk()
    app = MarkdownEditor(root)
    root.mainloop()
