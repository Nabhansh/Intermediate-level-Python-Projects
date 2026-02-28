# ============================================================
# PROJECT 4: Instagram / Social Media Notifier
# Monitors RSS feeds, subreddits, or any custom source
# and sends desktop notifications
# Requires: pip install feedparser plyer requests
# ============================================================

import time
import json
import os
import threading
import sys
import subprocess

def ensure(pkg):
    try: __import__(pkg.replace("-","_"))
    except ImportError:
        print(f"  📦 Installing {pkg}...")
        subprocess.run([sys.executable, "-m", "pip", "install", pkg], capture_output=True)

for pkg in ["feedparser", "plyer", "requests"]:
    ensure(pkg)

import feedparser
import requests
from plyer import notification

CONFIG_FILE = "notifier_config.json"

DEFAULT_CONFIG = {
    "feeds": [
        {"name": "Reddit Python", "url": "https://www.reddit.com/r/Python/.rss", "type": "rss"},
        {"name": "Hacker News", "url": "https://news.ycombinator.com/rss", "type": "rss"},
        {"name": "Dev.to Python", "url": "https://dev.to/feed/tag/python", "type": "rss"},
    ],
    "check_interval": 300,  # seconds
    "max_notifications": 3,
    "keywords": [],  # filter by keywords (empty = all)
    "seen_ids": []
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            cfg = json.load(f)
            # ensure seen_ids is a list
            cfg.setdefault("seen_ids", [])
            return cfg
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

def send_notification(title, message, app_name="Notifier"):
    try:
        notification.notify(
            title=title[:50],
            message=message[:200],
            app_name=app_name,
            timeout=8
        )
    except Exception as e:
        print(f"  [Notification fallback] {title}: {message[:80]}")

def check_rss_feed(feed_info, seen_ids, keywords=None):
    """Check an RSS feed and return new items."""
    try:
        d = feedparser.parse(feed_info["url"])
        new_items = []
        for entry in d.entries[:10]:
            item_id = entry.get("id") or entry.get("link", "")
            if item_id in seen_ids:
                continue
            title = entry.get("title", "No title")
            # Keyword filter
            if keywords:
                combined = (title + entry.get("summary", "")).lower()
                if not any(kw.lower() in combined for kw in keywords):
                    continue
            new_items.append({
                "id": item_id,
                "title": title,
                "link": entry.get("link", ""),
                "source": feed_info["name"]
            })
        return new_items
    except Exception as e:
        print(f"  ⚠️ Error checking {feed_info['name']}: {e}")
        return []

def monitor_loop(cfg, stop_event):
    print(f"\n  🔄 Monitoring {len(cfg['feeds'])} feeds every {cfg['check_interval']}s...")
    print(f"  Press Ctrl+C to stop.\n")

    # Initial check
    for feed in cfg["feeds"]:
        items = check_rss_feed(feed, [], cfg.get("keywords", []))
        for item in items:
            cfg["seen_ids"].append(item["id"])
    save_config(cfg)
    print(f"  ✅ Initialized. Watching for NEW items...\n")

    while not stop_event.is_set():
        notified = 0
        for feed in cfg["feeds"]:
            items = check_rss_feed(feed, cfg["seen_ids"], cfg.get("keywords", []))
            for item in items[:cfg.get("max_notifications", 3)]:
                print(f"  🔔 [{item['source']}] {item['title'][:70]}")
                send_notification(
                    f"🔔 {item['source']}",
                    item['title'][:150]
                )
                cfg["seen_ids"].append(item["id"])
                notified += 1
                time.sleep(1)

        if notified == 0:
            print(f"  ⏰ [{time.strftime('%H:%M:%S')}] No new items. Checking again in {cfg['check_interval']}s...")

        # Keep seen_ids manageable
        if len(cfg["seen_ids"]) > 1000:
            cfg["seen_ids"] = cfg["seen_ids"][-500:]
        save_config(cfg)
        stop_event.wait(cfg["check_interval"])

def manage_feeds(cfg):
    while True:
        print(f"\n  Current feeds ({len(cfg['feeds'])}):")
        for i, f in enumerate(cfg["feeds"], 1):
            print(f"  {i}. {f['name']:25s} {f['url'][:50]}")
        print("\n  a) Add feed  r) Remove feed  b) Back")
        choice = input("  > ").strip().lower()
        if choice == "a":
            name = input("  Feed name: ").strip()
            url = input("  RSS URL: ").strip()
            if name and url:
                cfg["feeds"].append({"name": name, "url": url, "type": "rss"})
                save_config(cfg)
                print(f"  ✅ Added: {name}")
        elif choice == "r":
            try:
                idx = int(input("  Remove feed #: ")) - 1
                removed = cfg["feeds"].pop(idx)
                save_config(cfg)
                print(f"  ✅ Removed: {removed['name']}")
            except (ValueError, IndexError):
                print("  Invalid!")
        elif choice == "b":
            break

def main():
    cfg = load_config()
    print("=" * 55)
    print("    🔔 SOCIAL MEDIA / RSS NOTIFIER")
    print("=" * 55)
    print("  Monitors RSS feeds and sends desktop notifications.")
    print("  Works with Reddit, Hacker News, Dev.to, YouTube, etc.\n")

    while True:
        print("  1. ▶️  Start monitoring")
        print("  2. 📋 Manage feeds")
        print("  3. 🔍 Add keyword filter")
        print("  4. ⏱️  Set check interval")
        print("  5. 🧪 Test notification")
        print("  6. 🧹 Clear seen history")
        print("  7. 🚪 Quit")
        choice = input("\n  Choose: ").strip()

        if choice == "1":
            stop_event = threading.Event()
            t = threading.Thread(target=monitor_loop, args=(cfg, stop_event), daemon=True)
            t.start()
            try:
                while t.is_alive():
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n  ⏹ Stopping monitor...")
                stop_event.set()
                t.join(timeout=3)

        elif choice == "2":
            manage_feeds(cfg)

        elif choice == "3":
            print(f"  Current keywords: {cfg.get('keywords', []) or 'None (showing all)'}")
            kw = input("  Add keyword (blank to clear all): ").strip()
            if kw:
                cfg.setdefault("keywords", []).append(kw)
                print(f"  ✅ Added: {kw}")
            else:
                cfg["keywords"] = []
                print("  ✅ Cleared all keyword filters.")
            save_config(cfg)

        elif choice == "4":
            try:
                interval = int(input("  Interval in seconds (e.g. 60, 300, 600): "))
                cfg["check_interval"] = max(30, interval)
                save_config(cfg)
                print(f"  ✅ Interval set to {cfg['check_interval']}s")
            except ValueError:
                print("  Invalid!")

        elif choice == "5":
            send_notification("🔔 Test Notification", "Your notifier is working correctly!")
            print("  ✅ Test notification sent!")

        elif choice == "6":
            cfg["seen_ids"] = []
            save_config(cfg)
            print("  ✅ History cleared. All items will be re-notified.")

        elif choice == "7":
            print("\n  👋 Bye!"); break

if __name__ == "__main__":
    main()
