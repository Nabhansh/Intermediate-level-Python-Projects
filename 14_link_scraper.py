# ============================================================
# PROJECT 14: Link Scraper
# Extracts, analyzes, and validates links from any webpage
# Requires: pip install requests beautifulsoup4 lxml
# ============================================================

import sys, os, subprocess, time, json, re, csv
from urllib.parse import urljoin, urlparse, urlencode
from datetime import datetime
from collections import defaultdict

def ensure(pkg, imp=None):
    try: __import__(imp or pkg)
    except ImportError:
        print(f"  📦 Installing {pkg}...")
        subprocess.run([sys.executable,"-m","pip","install",pkg], capture_output=True)

ensure("requests")
ensure("beautifulsoup4","bs4")
ensure("lxml")

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def fetch_page(url, timeout=10):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        return r.text, r.status_code, r.headers.get("content-type","")
    except requests.exceptions.ConnectionError:
        return None, 0, ""
    except requests.exceptions.Timeout:
        return None, -1, ""
    except requests.exceptions.HTTPError as e:
        return None, e.response.status_code, ""
    except Exception as e:
        return None, -2, str(e)

def extract_links(html, base_url):
    """Extract all links from HTML content."""
    soup = BeautifulSoup(html, "lxml")
    links = []

    # <a href>
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("#","javascript:","mailto:tel:")):
            continue
        full_url = urljoin(base_url, href)
        links.append({
            "url": full_url,
            "text": tag.get_text(strip=True)[:80],
            "type": "hyperlink",
            "tag": "a"
        })

    # <img src>
    for tag in soup.find_all("img", src=True):
        src = tag["src"].strip()
        if src:
            links.append({
                "url": urljoin(base_url, src),
                "text": tag.get("alt","")[:50],
                "type": "image",
                "tag": "img"
            })

    # <script src>
    for tag in soup.find_all("script", src=True):
        links.append({
            "url": urljoin(base_url, tag["src"]),
            "text": "JavaScript",
            "type": "script",
            "tag": "script"
        })

    # <link href> (CSS)
    for tag in soup.find_all("link", href=True):
        links.append({
            "url": urljoin(base_url, tag["href"]),
            "text": tag.get("rel",["css"])[0],
            "type": "stylesheet",
            "tag": "link"
        })

    return links

def check_link_status(url, timeout=5):
    """Check if a link is alive."""
    try:
        r = requests.head(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        return r.status_code, r.url
    except requests.exceptions.ConnectionError:
        return 0, url
    except requests.exceptions.Timeout:
        return -1, url
    except Exception:
        return -2, url

def categorize_url(url, base_domain):
    """Categorize as internal/external."""
    try:
        parsed_base = urlparse(base_domain)
        parsed_url  = urlparse(url)
        if parsed_url.netloc == "" or parsed_url.netloc == parsed_base.netloc:
            return "internal"
        return "external"
    except:
        return "unknown"

def scrape_links(url, check_status=False, filter_type=None):
    """Main function to scrape all links from a URL."""
    print(f"\n  🔍 Scraping: {url}")
    html, status, content_type = fetch_page(url)
    if html is None:
        print(f"  ❌ Failed (status: {status})")
        return []

    print(f"  ✅ Page loaded ({status}) — {len(html):,} chars")
    links = extract_links(html, url)
    print(f"  📎 Found {len(links)} links")

    # Add metadata
    parsed_base = urlparse(url)
    base_domain = f"{parsed_base.scheme}://{parsed_base.netloc}"

    for link in links:
        link["category"] = categorize_url(link["url"], url)
        link["domain"] = urlparse(link["url"]).netloc
        link["status"] = None
        link["final_url"] = link["url"]

    # Filter
    if filter_type:
        links = [l for l in links if l["type"] == filter_type]
        print(f"  Filtered to {len(links)} '{filter_type}' links")

    # Check status
    if check_status and links:
        print(f"\n  🔄 Checking link status ({len(links)} links)...")
        for i, link in enumerate(links):
            status_code, final_url = check_link_status(link["url"])
            link["status"] = status_code
            link["final_url"] = final_url
            icon = "✅" if 200 <= status_code < 400 else "❌" if status_code > 0 else "⚠️"
            print(f"  {i+1:3}/{len(links)} {icon} [{status_code:3}] {link['url'][:70]}")
            time.sleep(0.1)  # Be polite

    return links

def display_results(links, url):
    """Display formatted results."""
    if not links:
        print("  No links found."); return

    # Stats
    by_type = defaultdict(int)
    by_category = defaultdict(int)
    broken = []
    for l in links:
        by_type[l["type"]] += 1
        by_category[l["category"]] += 1
        if l["status"] is not None and l["status"] not in range(200,400):
            broken.append(l)

    print(f"\n  {'='*60}")
    print(f"  📊 RESULTS for {url[:50]}")
    print(f"  {'='*60}")
    print(f"  Total links: {len(links)}")
    print(f"\n  By Type:")
    for t, count in sorted(by_type.items(), key=lambda x:-x[1]):
        bar = "█" * min(count, 30)
        print(f"    {t:12s} {count:4d} {bar}")
    print(f"\n  By Category:")
    for c, count in by_category.items():
        print(f"    {c:12s} {count:4d}")
    if broken:
        print(f"\n  ❌ Broken links ({len(broken)}):")
        for b in broken:
            print(f"    [{b['status']}] {b['url'][:80]}")

def export_results(links, filename, format="csv"):
    """Export links to CSV or JSON."""
    if format == "json":
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(links, f, indent=2, ensure_ascii=False)
    else:
        with open(filename, "w", newline="", encoding="utf-8") as f:
            if links:
                writer = csv.DictWriter(f, fieldnames=links[0].keys())
                writer.writeheader()
                writer.writerows(links)
    print(f"  ✅ Exported {len(links)} links to {filename}")

def crawl_site(start_url, max_pages=10, depth=2):
    """Crawl multiple pages of a site."""
    visited = set()
    to_visit = [(start_url, 0)]
    all_links = []
    parsed_base = urlparse(start_url)
    base = f"{parsed_base.scheme}://{parsed_base.netloc}"

    print(f"\n  🕷️  Crawling {base} (max {max_pages} pages, depth {depth})")

    while to_visit and len(visited) < max_pages:
        url, current_depth = to_visit.pop(0)
        if url in visited or current_depth > depth:
            continue
        visited.add(url)

        print(f"  [{len(visited)}/{max_pages}] {url[:70]}")
        html, status, _ = fetch_page(url)
        if not html: continue

        page_links = extract_links(html, url)
        for link in page_links:
            link["found_on"] = url
            link["crawl_depth"] = current_depth
        all_links.extend(page_links)

        # Add internal links for further crawling
        if current_depth < depth:
            for link in page_links:
                if link["type"] == "hyperlink" and link["url"].startswith(base):
                    if link["url"] not in visited:
                        to_visit.append((link["url"], current_depth + 1))

        time.sleep(0.5)  # Polite crawling

    print(f"\n  ✅ Crawled {len(visited)} pages, found {len(all_links)} total links")
    return all_links

def find_emails_phones(url):
    """Extract emails and phone numbers from a page."""
    html, _, _ = fetch_page(url)
    if not html:
        print("  ❌ Could not fetch page."); return
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    phone_pattern = r'(\+?[\d\s\-().]{7,15})'
    emails = list(set(re.findall(email_pattern, html)))
    print(f"\n  📧 Emails found: {len(emails)}")
    for e in emails[:20]: print(f"    • {e}")

def main():
    all_links = []
    current_url = ""

    print("=" * 55)
    print("       🔗 LINK SCRAPER")
    print("=" * 55)

    while True:
        print("\n  1. 🔍 Scrape links from URL")
        print("  2. ✅ Check broken links")
        print("  3. 🕷️  Crawl website (multi-page)")
        print("  4. 📧 Find emails on page")
        print("  5. 📊 Display stats")
        print("  6. 💾 Export to CSV")
        print("  7. 💾 Export to JSON")
        print("  8. 🔎 Filter/search links")
        print("  9. 🚪 Quit")
        choice = input("\n  Choose: ").strip()

        if choice == "1":
            url = input("  Enter URL (e.g. https://example.com): ").strip()
            if not url.startswith("http"): url = "https://" + url
            current_url = url
            all_links = scrape_links(url, check_status=False)
            display_results(all_links, url)

        elif choice == "2":
            if not all_links:
                url = input("  Enter URL: ").strip()
                if not url.startswith("http"): url = "https://" + url
                current_url = url
            all_links = scrape_links(current_url or input("  URL: "), check_status=True)
            display_results(all_links, current_url)

        elif choice == "3":
            url = input("  Start URL: ").strip()
            if not url.startswith("http"): url = "https://" + url
            try:
                pages = int(input("  Max pages (default=5): ") or "5")
                depth = int(input("  Depth (default=2): ") or "2")
            except ValueError:
                pages, depth = 5, 2
            all_links = crawl_site(url, max_pages=pages, depth=depth)
            current_url = url
            display_results(all_links, url)

        elif choice == "4":
            url = input("  Enter URL: ").strip()
            if not url.startswith("http"): url = "https://" + url
            find_emails_phones(url)

        elif choice == "5":
            if all_links: display_results(all_links, current_url)
            else: print("  No data. Scrape a URL first (option 1).")

        elif choice == "6":
            if all_links:
                fname = f"links_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                export_results(all_links, fname, "csv")
            else: print("  No data.")

        elif choice == "7":
            if all_links:
                fname = f"links_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                export_results(all_links, fname, "json")
            else: print("  No data.")

        elif choice == "8":
            if not all_links: print("  No data."); continue
            keyword = input("  Search in URLs (blank for all): ").strip().lower()
            link_type = input("  Filter type (hyperlink/image/script, blank=all): ").strip()
            filtered = [l for l in all_links
                         if (not keyword or keyword in l["url"].lower() or keyword in l["text"].lower())
                         and (not link_type or l["type"] == link_type)]
            print(f"\n  Found {len(filtered)} matching links:")
            for i, l in enumerate(filtered[:30], 1):
                print(f"  {i:3}. [{l['type']:10}] {l['url'][:70]}")
            if len(filtered) > 30:
                print(f"  ... and {len(filtered)-30} more")

        elif choice == "9":
            print("\n  👋 Bye!"); break

if __name__ == "__main__":
    main()
