# ============================================================
# PROJECT 15: Job Scraper
# Scrapes job listings from multiple free sources
# Requires: pip install requests beautifulsoup4 lxml
# ============================================================

import sys, os, subprocess, time, json, csv, re
from datetime import datetime
from urllib.parse import urlencode, quote_plus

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
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

DATA_FILE = "jobs.json"

def load_jobs():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f: return json.load(f)
    return []

def save_jobs(jobs):
    with open(DATA_FILE, "w") as f: json.dump(jobs, f, indent=2, ensure_ascii=False)

def scrape_remotive(keyword="python developer", limit=20):
    """Scrape remote jobs from Remotive API (free, no key needed)."""
    jobs = []
    try:
        url = f"https://remotive.com/api/remote-jobs?search={quote_plus(keyword)}&limit={limit}"
        r = requests.get(url, headers=HEADERS, timeout=15)
        data = r.json()
        for job in data.get("jobs", [])[:limit]:
            jobs.append({
                "id": str(job.get("id","")),
                "title": job.get("job_type","") + " — " + job.get("title",""),
                "company": job.get("company_name",""),
                "location": job.get("candidate_required_location","Remote"),
                "salary": job.get("salary","N/A"),
                "type": job.get("job_type",""),
                "url": job.get("url",""),
                "tags": ", ".join(job.get("tags",[])),
                "posted": job.get("publication_date","")[:10],
                "source": "Remotive",
                "description": job.get("description","")[:300] if job.get("description") else ""
            })
        print(f"  ✅ Remotive: found {len(jobs)} jobs")
    except Exception as e:
        print(f"  ⚠️  Remotive error: {e}")
    return jobs

def scrape_adzuna(keyword="python", location="UK", limit=20):
    """Scrape from Adzuna (free API, requires registration but is generous)."""
    # Using their public search page as fallback
    jobs = []
    try:
        url = f"https://www.adzuna.co.uk/search?q={quote_plus(keyword)}&loc={quote_plus(location)}"
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "lxml")

        # Parse Adzuna listings
        listings = soup.find_all("div", class_=re.compile("job_list_item|result"))[:limit]
        for item in listings:
            try:
                title_tag = item.find(["h2","h3","a"], class_=re.compile("title|job-title"))
                title = title_tag.get_text(strip=True) if title_tag else "N/A"
                comp_tag = item.find(class_=re.compile("company|employer"))
                company = comp_tag.get_text(strip=True) if comp_tag else "N/A"
                loc_tag = item.find(class_=re.compile("location|loc"))
                location_text = loc_tag.get_text(strip=True) if loc_tag else location
                link = title_tag.get("href","") if title_tag else ""
                if link and not link.startswith("http"):
                    link = "https://www.adzuna.co.uk" + link
                if title != "N/A":
                    jobs.append({
                        "id": link[-10:] if link else str(len(jobs)),
                        "title": title, "company": company,
                        "location": location_text, "salary": "N/A",
                        "url": link, "posted": "", "source": "Adzuna",
                        "tags": keyword, "type": "Full-time",
                        "description": ""
                    })
            except: pass

        print(f"  ✅ Adzuna: found {len(jobs)} jobs")
    except Exception as e:
        print(f"  ⚠️  Adzuna error: {e}")
    return jobs

def scrape_arbeitnow(keyword="python", limit=20):
    """Scrape from Arbeitnow (free API, no key needed)."""
    jobs = []
    try:
        url = f"https://www.arbeitnow.com/api/job-board-api?search={quote_plus(keyword)}"
        r = requests.get(url, headers=HEADERS, timeout=15)
        data = r.json()
        for job in data.get("data", [])[:limit]:
            jobs.append({
                "id": str(job.get("slug","")),
                "title": job.get("title",""),
                "company": job.get("company_name",""),
                "location": job.get("location",""),
                "salary": "",
                "type": "Full-time" if job.get("employment_type_extras") else "Unknown",
                "url": job.get("url",""),
                "tags": ", ".join(job.get("tags",[])),
                "posted": str(job.get("created_at",""))[:10],
                "source": "Arbeitnow",
                "description": job.get("description","")[:300]
            })
        print(f"  ✅ Arbeitnow: found {len(jobs)} jobs")
    except Exception as e:
        print(f"  ⚠️  Arbeitnow error: {e}")
    return jobs

def search_jobs(keyword="python developer", location="", sources=None, limit=20):
    """Search across multiple sources."""
    all_jobs = []
    sources = sources or ["remotive", "arbeitnow"]

    print(f"\n  🔍 Searching: '{keyword}'" + (f" in {location}" if location else ""))
    print(f"  Sources: {', '.join(sources)}\n")

    if "remotive" in sources:
        all_jobs.extend(scrape_remotive(keyword, limit))
    if "arbeitnow" in sources:
        all_jobs.extend(scrape_arbeitnow(keyword, limit))
    if "adzuna" in sources and location:
        all_jobs.extend(scrape_adzuna(keyword, location, limit))

    # Deduplicate by URL
    seen = set()
    unique = []
    for job in all_jobs:
        if job["url"] not in seen:
            seen.add(job["url"])
            job["scraped_at"] = datetime.now().isoformat()
            unique.append(job)

    print(f"\n  📊 Total unique jobs: {len(unique)}")
    return unique

def display_jobs(jobs, limit=None):
    """Pretty print job listings."""
    if not jobs:
        print("  No jobs to display."); return
    display = jobs[:limit] if limit else jobs
    print(f"\n  {'='*70}")
    print(f"  {'#':>3}  {'Title':30} {'Company':20} {'Location':15}")
    print(f"  {'─'*70}")
    for i, job in enumerate(display, 1):
        title = job["title"][:30]
        company = job["company"][:20]
        location = job["location"][:15]
        print(f"  {i:>3}  {title:30} {company:20} {location:15}")
        if job.get("salary") and job["salary"] != "N/A":
            print(f"       💰 {job['salary']}")
        if job.get("tags"):
            print(f"       🏷️  {job['tags'][:60]}")
        print(f"       🔗 {job['url'][:70]}")
        print(f"       📅 {job.get('posted','N/A')}  [{job.get('source','?')}]")
        print()
    if limit and len(jobs) > limit:
        print(f"  ... and {len(jobs)-limit} more jobs.")

def filter_jobs(jobs, keyword=None, location=None, job_type=None, source=None):
    filtered = jobs
    if keyword:
        kw = keyword.lower()
        filtered = [j for j in filtered if kw in j["title"].lower()
                      or kw in j.get("tags","").lower()
                      or kw in j.get("description","").lower()]
    if location:
        loc = location.lower()
        filtered = [j for j in filtered if loc in j["location"].lower()]
    if job_type:
        filtered = [j for j in filtered if job_type.lower() in j.get("type","").lower()]
    if source:
        filtered = [j for j in filtered if j.get("source","").lower() == source.lower()]
    return filtered

def export_csv(jobs, filename=None):
    if not filename:
        filename = f"jobs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with open(filename, "w", newline="", encoding="utf-8") as f:
        fields = ["title","company","location","salary","type","url","posted","source","tags"]
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(jobs)
    print(f"  ✅ Exported {len(jobs)} jobs to {filename}")
    return filename

def show_stats(jobs):
    from collections import Counter
    if not jobs:
        print("  No jobs loaded."); return
    sources = Counter(j.get("source","?") for j in jobs)
    locations = Counter(j.get("location","?") for j in jobs)
    print(f"\n  📊 Job Stats ({len(jobs)} total)")
    print(f"  {'─'*40}")
    print(f"  By source:")
    for src, cnt in sources.most_common():
        print(f"    {src:15s} {cnt:3d}")
    print(f"  Top locations:")
    for loc, cnt in locations.most_common(5):
        print(f"    {loc[:20]:20s} {cnt:3d}")
    remote_count = sum(1 for j in jobs if "remote" in j.get("location","").lower())
    print(f"  Remote jobs:     {remote_count}")

def main():
    all_jobs = load_jobs()
    print("=" * 55)
    print("       💼 JOB SCRAPER")
    print("=" * 55)
    if all_jobs:
        print(f"  📂 Loaded {len(all_jobs)} saved jobs\n")

    while True:
        print("  1. 🔍 Search for jobs")
        print("  2. 📋 View loaded jobs")
        print("  3. 🔎 Filter jobs")
        print("  4. 📊 View stats")
        print("  5. 💾 Export to CSV")
        print("  6. 💾 Save to JSON")
        print("  7. 📄 View job details")
        print("  8. 🗑️  Clear jobs")
        print("  9. 🚪 Quit")
        choice = input("\n  Choose: ").strip()

        if choice == "1":
            keyword = input("  Job keyword (e.g. 'python developer'): ").strip() or "python developer"
            location = input("  Location (optional, leave blank for remote): ").strip()
            print("  Sources: 1=All  2=Remotive only  3=Arbeitnow only")
            src_choice = input("  Choose (default=1): ").strip()
            if src_choice == "2":   sources = ["remotive"]
            elif src_choice == "3": sources = ["arbeitnow"]
            else:                   sources = ["remotive", "arbeitnow"]

            try:
                limit = int(input("  Max results per source (default=15): ") or "15")
            except ValueError:
                limit = 15

            new_jobs = search_jobs(keyword, location, sources, limit)
            if new_jobs:
                all_jobs.extend(new_jobs)
                # Deduplicate
                seen = set()
                deduped = []
                for j in all_jobs:
                    if j["url"] not in seen:
                        seen.add(j["url"])
                        deduped.append(j)
                all_jobs = deduped
                save_jobs(all_jobs)
                display_jobs(new_jobs, limit=10)

        elif choice == "2":
            if not all_jobs: print("  No jobs. Search first (option 1)."); continue
            try:
                n = int(input(f"  Show how many? (total={len(all_jobs)}, default=20): ") or "20")
            except ValueError:
                n = 20
            display_jobs(all_jobs, n)

        elif choice == "3":
            if not all_jobs: print("  No jobs loaded."); continue
            kw = input("  Keyword filter (blank=skip): ").strip() or None
            loc = input("  Location filter (blank=skip): ").strip() or None
            src = input("  Source filter (Remotive/Arbeitnow, blank=all): ").strip() or None
            filtered = filter_jobs(all_jobs, keyword=kw, location=loc, source=src)
            print(f"  Filtered: {len(filtered)} jobs")
            display_jobs(filtered, 15)

        elif choice == "4":
            show_stats(all_jobs)

        elif choice == "5":
            if all_jobs: export_csv(all_jobs)
            else: print("  No jobs to export.")

        elif choice == "6":
            save_jobs(all_jobs)
            print(f"  ✅ Saved {len(all_jobs)} jobs to {DATA_FILE}")

        elif choice == "7":
            if not all_jobs: print("  No jobs."); continue
            try:
                idx = int(input(f"  Job # (1-{len(all_jobs)}): ")) - 1
                if 0 <= idx < len(all_jobs):
                    j = all_jobs[idx]
                    print(f"\n  {'─'*60}")
                    print(f"  📌 {j['title']}")
                    print(f"  🏢 {j['company']}")
                    print(f"  📍 {j['location']}")
                    print(f"  💰 {j.get('salary','N/A')}")
                    print(f"  🗓️  {j.get('posted','N/A')}")
                    print(f"  🏷️  {j.get('tags','')}")
                    print(f"  🔗 {j['url']}")
                    if j.get("description"):
                        print(f"\n  Description:")
                        print(f"  {j['description'][:500]}")
                    print(f"  {'─'*60}")
            except (ValueError, IndexError):
                print("  Invalid number!")

        elif choice == "8":
            if input("  Clear all jobs? (y/n): ").lower() == "y":
                all_jobs = []
                save_jobs(all_jobs)
                print("  ✅ Cleared.")

        elif choice == "9":
            print("\n  👋 Happy job hunting!"); break

if __name__ == "__main__":
    main()
