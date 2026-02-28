# ============================================================
# PROJECT 7: URL Shortener App
# Uses multiple backends: custom in-memory + pyshorteners
# Requires: pip install pyshorteners requests qrcode pillow
# ============================================================

import sys, os, json, hashlib, time, subprocess, threading, socket
import urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

def ensure(pkg, imp=None):
    try: __import__(imp or pkg)
    except ImportError:
        subprocess.run([sys.executable,"-m","pip","install",pkg], capture_output=True)

for p,i in [("pyshorteners","pyshorteners"),("qrcode","qrcode"),("Pillow","PIL")]:
    ensure(p, i)

DB_FILE = "url_db.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE) as f: return json.load(f)
    return {"urls": {}, "stats": {}}

def save_db(db):
    with open(DB_FILE, "w") as f: json.dump(db, f, indent=2)

def generate_code(url, length=6):
    h = hashlib.md5(url.encode()).hexdigest()
    return h[:length]

def shorten_local(long_url, db, custom_code=None):
    code = custom_code or generate_code(long_url)
    # Avoid collision
    if code in db["urls"] and db["urls"][code] != long_url:
        code = generate_code(long_url + str(time.time()))[:6]
    db["urls"][code] = long_url
    db["stats"][code] = db["stats"].get(code, {"clicks": 0, "created": time.strftime("%Y-%m-%d %H:%M")})
    save_db(db)
    return f"http://localhost:8080/{code}"

def shorten_tinyurl(long_url):
    try:
        import pyshorteners
        s = pyshorteners.Shortener()
        return s.tinyurl.short(long_url)
    except Exception as e:
        return f"Error: {e}"

def shorten_dagd(long_url):
    try:
        import pyshorteners
        s = pyshorteners.Shortener()
        return s.dagd.short(long_url)
    except Exception as e:
        return f"Error: {e}"

def expand_url(short_url):
    """Follow redirects to find the original URL."""
    try:
        import urllib.request
        req = urllib.request.Request(short_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.url
    except Exception as e:
        return f"Could not expand: {e}"

def generate_qr(url, filename="qrcode.png"):
    try:
        import qrcode
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img.save(filename)
        return filename
    except Exception as e:
        return f"Error: {e}"

# ── Mini redirect server ──────────────────────────────────

class RedirectHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, db=None, **kwargs):
        self.db = db
        super().__init__(*args, **kwargs)

    def do_GET(self):
        code = self.path.lstrip("/")
        if code in self.db["urls"]:
            self.db["stats"][code]["clicks"] += 1
            save_db(self.db)
            self.send_response(302)
            self.send_header("Location", self.db["urls"][code])
            self.end_headers()
        else:
            self.send_response(404)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Short URL not found!</h1>")

    def log_message(self, format, *args):
        pass  # Suppress log

def start_server(db, port=8080):
    handler = lambda *args, **kwargs: RedirectHandler(*args, db=db, **kwargs)
    server = HTTPServer(("", port), handler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server

def main():
    db = load_db()
    print("=" * 55)
    print("      🔗 URL SHORTENER APP")
    print("=" * 55)

    # Start local server
    try:
        server = start_server(db)
        print("  ✅ Local server running on http://localhost:8080")
    except:
        server = None
        print("  ⚠️  Could not start local server (port 8080 in use)")

    while True:
        print("\n  1. ✂️  Shorten URL (local)")
        print("  2. 🌐 Shorten with TinyURL")
        print("  3. 🌐 Shorten with dag.gd")
        print("  4. 🔍 Expand short URL")
        print("  5. 📊 View stats & history")
        print("  6. 📷 Generate QR code")
        print("  7. 🗑️  Delete short URL")
        print("  8. 🚪 Quit")
        choice = input("\n  Choose: ").strip()

        if choice == "1":
            url = input("  Enter long URL: ").strip()
            if not url.startswith("http"):
                url = "https://" + url
            custom = input("  Custom code (leave blank for auto): ").strip() or None
            short = shorten_local(url, db, custom)
            print(f"\n  ✅ Short URL: {short}")
            print(f"  📋 Original: {url}")
            gen_qr = input("  Generate QR code? (y/n): ").strip().lower()
            if gen_qr == "y":
                fname = generate_qr(short)
                print(f"  ✅ QR saved: {fname}")

        elif choice == "2":
            url = input("  Enter long URL: ").strip()
            print("  ⏳ Shortening...")
            short = shorten_tinyurl(url)
            print(f"\n  ✅ TinyURL: {short}")

        elif choice == "3":
            url = input("  Enter long URL: ").strip()
            print("  ⏳ Shortening...")
            short = shorten_dagd(url)
            print(f"\n  ✅ dag.gd: {short}")

        elif choice == "4":
            url = input("  Enter short URL: ").strip()
            print("  ⏳ Expanding...")
            expanded = expand_url(url)
            print(f"\n  ✅ Original: {expanded}")

        elif choice == "5":
            if not db["urls"]:
                print("  No URLs stored yet."); continue
            print(f"\n  {'Code':8} {'Clicks':6} {'Created':18} {'URL'}")
            print(f"  {'─'*75}")
            for code, url in db["urls"].items():
                stats = db["stats"].get(code, {})
                clicks = stats.get("clicks", 0)
                created = stats.get("created", "N/A")
                short = f"http://localhost:8080/{code}"
                print(f"  {code:8} {clicks:6} {created:18} {url[:50]}")
            print(f"\n  Total: {len(db['urls'])} URLs")

        elif choice == "6":
            url = input("  URL for QR code: ").strip()
            fname = input("  Save as (default: qrcode.png): ").strip() or "qrcode.png"
            result = generate_qr(url, fname)
            if result.endswith(".png"):
                print(f"  ✅ QR code saved: {result}")
            else:
                print(f"  ❌ {result}")

        elif choice == "7":
            code = input("  Short code to delete: ").strip()
            if code in db["urls"]:
                del db["urls"][code]
                db["stats"].pop(code, None)
                save_db(db)
                print(f"  ✅ Deleted: {code}")
            else:
                print(f"  ❌ Code '{code}' not found")

        elif choice == "8":
            if server: server.shutdown()
            print("\n  👋 Bye!"); break

if __name__ == "__main__":
    main()
