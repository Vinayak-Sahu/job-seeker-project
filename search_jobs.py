import json
import os
import sys
import requests
import time
from datetime import datetime
import re

try:
    from ddgs import DDGS
except ImportError:
    print("ERROR: ddgs not installed. Run: pip install ddgs", file=sys.stderr)
    sys.exit(1)
# Resolve database path relative to this script directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(SCRIPT_DIR, "raw_jobs.json")

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/124.0.0.0 Safari/537.36'
    ),
    'Accept-Language': 'en-US,en;q=0.9',
}

# ─────────────────────────────────────────────
# FLEXIBLE FILTERS & REJECTION (Python-level)
# ─────────────────────────────────────────────

# Target locations (Remote or Delhi NCR)
TARGET_LOCATIONS = [
    "remote", "wfh", "work from home", "delhi", "gurgaon", "noida", 
    "ncr", "faridabad", "ghaziabad", "gurugram"
]

# Other cities we strictly reject if no target location is matched
REJECTED_LOCATIONS = [
    "bangalore", "bengaluru", "mumbai", "hyderabad", "pune", "chennai", 
    "kolkata", "ahmedabad", "jaipur", "kochi", "coimbatore", "chandigarh",
    "usa", "united states", "uk", "london", "san francisco", "sf", "germany",
    "europe", "singapore", "dubai", "australia", "canada"
]

# Senior indicators we hard-reject
SENIOR_INDICATORS = [
    "senior", "lead", "principal", "staff engineer", "manager", "director",
    "3+ years", "4+ years", "5+ years", "6+ years", "7+ years", "8+ years", "10+ years"
]

# Explicit older indicators
OLDER_INDICATORS = [
    "2 days ago", "3 days ago", "4 days ago", "5 days ago", 
    "6 days ago", "7 days ago", "8 days ago", "9 days ago", 
    "10 days ago", "11 days ago", "12 days ago", "13 days ago", 
    "14 days ago", "15 days ago", "30+ days ago", "30 days ago",
    "week ago", "weeks ago", "month ago", "months ago"
]


def is_naukri_fresh(url: str) -> bool:
    """Naukri date extraction from DDMMYY ID at the end of the URL."""
    match = re.search(r'-(\d{2})(\d{2})(\d{2})\d{6}$', url)
    if match:
        d, m, y = match.groups()
        try:
            posted_date = datetime.strptime(f"{d}{m}{y}", "%d%m%y")
            # Dynamic current date check
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            difference = today - posted_date
            # Allow only today or yesterday
            if difference.days <= 1:
                return True
            else:
                print(f"  ✗ Naukri URL date is {posted_date.strftime('%Y-%m-%d')} (Older than 24h) — skipping")
                return False
        except Exception:
            pass
    return True


def satisfies_flexible_filters(title: str, snippet: str, url: str, platform: str) -> bool:
    text = (title + " " + snippet).lower()
    url_l = url.lower()

    # 1. Expiry Rejection: Hard reject if snippet contains older indicators
    for indicator in OLDER_INDICATORS:
        if indicator in text:
            print(f"  ✗ Snippet contains older indicator '{indicator}' — skipping")
            return False

    # 2. Naukri ID Date Rejection
    if platform == "Naukri":
        if not is_naukri_fresh(url):
            return False

    # 3. Senior Rejection
    for senior in SENIOR_INDICATORS:
        if senior in text:
            print(f"  ✗ Experience mismatch (Explicitly requires {senior}) — skipping")
            return False

    # 4. Indeed / LinkedIn international domain filter and structure validation
    if "indeed.com" in url_l:
        if not (url_l.startswith("https://in.indeed.com") or url_l.startswith("https://www.indeed.com")):
            print(f"  ✗ Indeed international domain mismatch ({url}) — skipping")
            return False
        if not ("/viewjob" in url_l or "/rc/clk" in url_l or "jk=" in url_l):
            print(f"  ✗ Indeed URL is not a direct job listing detail page ({url}) — skipping")
            return False

    if "linkedin.com" in url_l:
        if not (url_l.startswith("https://in.linkedin.com") or url_l.startswith("https://www.linkedin.com")):
            print(f"  ✗ LinkedIn international domain mismatch ({url}) — skipping")
            return False
        if "/jobs/view/" not in url_l:
            print(f"  ✗ LinkedIn URL is not a direct job listing detail page ({url}) — skipping")
            return False

    if "naukri.com" in url_l:
        if "/job-listings-" not in url_l:
            print(f"  ✗ Naukri URL is not a direct job listing detail page ({url}) — skipping")
            return False

    if "internshala.com" in url_l:
        if not ("/detail" in url_l or "/jobs/" in url_l or "/internship/" in url_l):
            print(f"  ✗ Internshala URL is not a direct job detail page ({url}) — skipping")
            return False

    # 5. Strict Non-Target Location Rejection
    has_target = any(loc in text or loc in url_l for loc in TARGET_LOCATIONS)
    has_rejected = any(rej in text or rej in url_l for rej in REJECTED_LOCATIONS)

    if has_rejected and not has_target:
        print(f"  ✗ Location mismatch (Explicitly in non-target city and not remote/Delhi NCR) — skipping")
        return False

    return True


def verify_linkedin_active(url: str) -> bool:
    """Performs a live HTTP redirect check on a LinkedIn job URL."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
        final = resp.url.lower()
        if "expired_jd_redirect" in final:
            return False
        if "/jobs/view/" not in final:
            return False
        return True
    except Exception:
        return True


def verify_naukri_active(url: str) -> bool:
    """Performs a live HTTP redirect check on a Naukri job-listings URL."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
        final = resp.url.lower()
        if resp.status_code == 404:
            return False
        if "job-listings" not in final:
            return False
        return True
    except Exception:
        return True


def is_job_active(url: str, snippet: str, platform: str) -> bool:
    """Platform-specific live HTTP active checks."""
    if platform == "LinkedIn":
        active = verify_linkedin_active(url)
        if not active:
            print(f"  ✗ LinkedIn redirect detected EXPIRED: {url[:80]}")
        return active

    if platform == "Naukri":
        active = verify_naukri_active(url)
        if not active:
            print(f"  ✗ Naukri redirect detected EXPIRED: {url[:80]}")
        return active

    return True


# ─────────────────────────────────────────────
# AD / JUNK FILTER
# ─────────────────────────────────────────────

AD_DOMAINS = [
    "bing.com/aclick", "doubleclick.net", "ad.doubleclick",
    "googleadservices", "adservice.google", "aclick", "aclk",
]

JUNK_DOMAINS = [
    "coursera.org", "udemy.com", "skillshare.com", "simplilearn.com",
    "techgig.com", "aaai.org", "theiia.org", "guidehouse.com",
    "servicenow.com", "swimlane.com", "rafay.co", "coderjohnson",
    "codyjohnsonmusic", "rbchs.com", "ollisauction",
]


def is_ad_or_junk(url: str) -> bool:
    u = url.lower()
    return any(d in u for d in AD_DOMAINS + JUNK_DOMAINS)


# ─────────────────────────────────────────────
# PLATFORM CONFIGS
# ─────────────────────────────────────────────

PLATFORMS = {
    "Indeed": {
        "queries": [
            "site:indeed.com \"viewjob\"",
            "site:indeed.com \"rc/clk\"",
        ],
        "domain_filter": "indeed.com",
    },
    "LinkedIn": {
        "queries": [
            "site:linkedin.com \"/jobs/view\"",
        ],
        "domain_filter": "linkedin.com",
    },
    "Naukri": {
        "queries": [
            "site:naukri.com \"job-listings\"",
        ],
        "domain_filter": "naukri.com",
    },
    "Internshala": {
        "queries": [
            "site:internshala.com \"/detail\"",
        ],
        "domain_filter": "internshala.com",
    },
}

KEYWORDS = [
    "AI automation",
    "Prompt Engineer",
    "AI agent",
    "no code AI",
    "low code AI",
    "AI workflow",
    "vibe coding",
    "generative AI",
]


# ─────────────────────────────────────────────
# SEARCH WITH DYNAMIC HEALTHY BACKEND
# ─────────────────────────────────────────────

# Global placeholder for detected healthy search engine
HEALTHY_BACKEND = "yahoo"


def detect_healthy_backend(ddgs):
    """Detect which backend is currently healthy and fast to prevent rate-limiting delays."""
    global HEALTHY_BACKEND
    print("\n🔍 Checking search backend health...")
    test_query = 'site:linkedin.com "AI"'
    
    # Try Yahoo first (highly stable for site: queries), then fall back to Bing
    for backend in ['yahoo', 'bing']:
        try:
            res = list(ddgs.text(test_query, max_results=2, backend=backend))
            if res:
                HEALTHY_BACKEND = backend
                print(f"✓ Active healthy backend detected: '{backend}'")
                return
        except Exception:
            pass
    print("! Warning: No backend responded. Defaulting to 'yahoo'.")


def query_ddg_safe(ddgs, query: str) -> list:
    """Queries only the detected healthy backend directly to prevent timeout cascades."""
    global HEALTHY_BACKEND
    try:
        res = list(ddgs.text(query, max_results=35, backend=HEALTHY_BACKEND))
        if res:
            return res
    except Exception as e:
        print(f"    ! {HEALTHY_BACKEND} failed: {e}", file=sys.stderr)
    return []


def search_platform(ddgs, platform: str, cfg: dict) -> list:
    results_out = []
    seen_urls = set()

    for query_base in cfg["queries"]:
        for keyword in KEYWORDS:
            query = f'{query_base} "{keyword}"'
            print(f"  → {platform}: {query}")
            
            raw = query_ddg_safe(ddgs, query)
            for r in raw:
                url = r.get("href", "")
                title = r.get("title", "")
                snippet = r.get("body", "")

                # Domain guard
                if cfg["domain_filter"] not in url.lower():
                    continue

                # Ad / junk guard
                if is_ad_or_junk(url):
                    continue

                # Dedup
                if url in seen_urls:
                    continue

                # FLEXIBLE FILTERS PASS
                if not satisfies_flexible_filters(title, snippet, url, platform):
                    continue

                seen_urls.add(url)
                results_out.append({
                    "platform": platform,
                    "title": title,
                    "url": url,
                    "snippet": snippet,
                })

    return results_out


# ─────────────────────────────────────────────
# LIVE VERIFY PASS
# ─────────────────────────────────────────────

def verify_all(raw_list: list) -> list:
    verified = []
    for job in raw_list:
        platform = job["platform"]
        url = job["url"]
        snippet = job["snippet"]

        # Throttle to avoid rate limits
        time.sleep(0.3)

        if is_job_active(url, snippet, platform):
            verified.append(job)

    return verified


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def run_job_search():
    all_raw = {}

    with DDGS() as ddgs:
        # Detect healthy backend before searching
        detect_healthy_backend(ddgs)

        for platform, cfg in PLATFORMS.items():
            print(f"\n{'='*50}")
            print(f"  Searching {platform} ...")
            print(f"{'='*50}")
            raw = search_platform(ddgs, platform, cfg)
            print(f"  → Collected {len(raw)} candidate fresher/location jobs for {platform}.")

            print(f"\n  Running live verification pass for {platform}...")
            verified = verify_all(raw)
            print(f"  → {len(verified)} verified ACTIVE jobs for {platform}.")

            all_raw[platform] = verified

    with open(OUTPUT_PATH, "w") as f:
        json.dump(all_raw, f, indent=2)

    print(f"\n\n✅  Saved verified raw job results to {OUTPUT_PATH}")
    totals = {p: len(v) for p, v in all_raw.items()}
    print(f"  Totals: {totals}")


if __name__ == "__main__":
    run_job_search()
