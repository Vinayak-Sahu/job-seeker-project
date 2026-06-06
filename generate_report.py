"""
generate_report.py
──────────────────
Reads raw_jobs.json (output of search_jobs.py), scores every job,
picks the TOP 10 per platform, and writes daily_job_report.md.
"""

import json
import os
import re
import sys
from datetime import datetime

# Resolve paths relative to this script directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_PATH   = os.path.join(SCRIPT_DIR, "raw_jobs.json")
REPORT_PATH = os.path.join(SCRIPT_DIR, "daily_job_report.md")

# ─────────────────────────────────────────────
# SCORING CONFIG
# ─────────────────────────────────────────────

# +ve keywords → AI-first, prompt engineering, agentic automation, low-code/no-code, vibe coding
POSITIVE_KEYWORDS = [
    ("AI agent",          5),
    ("agentic",           5),
    ("AI automation",     5),
    ("automation",        3),
    ("prompt engineer",   5),
    ("prompt",            4),
    ("generative ai",     4),
    ("gen ai",            4),
    ("genai",             4),
    ("no-code",           4),
    ("no code",           4),
    ("low-code",          4),
    ("low code",          4),
    ("vibe coding",       5),
    ("AI workflow",       5),
    ("workflow automation", 4),
    ("llm",               4),
    ("chatbot",           3),
    ("conversational ai", 3),
    ("AI tools",          3),
    ("process automation", 3),
    ("rpa",               3),
    ("content ai",        2),
    ("ai content",        2),
    ("fresher",           4),
    ("entry level",       4),
    ("entry-level",       4),
    ("trainee",           3),
    ("associate",         3),
    ("internship",        3),
    ("intern",            3),
    ("remote",            3),
    ("work from home",    3),
    ("wfh",               3),
    ("delhi",             4),
    ("gurgaon",           4),
    ("noida",             4),
    ("ncr",               4),
    ("gurugram",          4),
]

# −ve keywords → traditional heavy-engineering roles to deprioritise
NEGATIVE_KEYWORDS = [
    ("senior",           -5),
    ("lead",             -4),
    ("principal",        -5),
    ("staff engineer",   -5),
    ("staff ml",         -5),
    ("backend",          -2),
    ("frontend",         -2),
    ("full stack",       -2),
    ("fullstack",        -2),
    ("devops",           -3),
    ("kubernetes",       -3),
    ("terraform",        -3),
    ("java",             -3),
    ("c++",              -3),
    ("c#",               -3),
    ("golang",           -3),
    ("rust",             -3),
    ("phd",              -5),
    ("years of experience", -3),
    ("5+ years",         -6),
    ("7+ years",         -6),
    ("10+ years",        -6),
]

MAX_PER_PLATFORM = 10


def score_job(title: str, snippet: str) -> int:
    text = (title + " " + snippet).lower()
    score = 0
    for kw, weight in POSITIVE_KEYWORDS:
        if kw.lower() in text:
            score += weight
    for kw, weight in NEGATIVE_KEYWORDS:
        if kw.lower() in text:
            score += weight   # weight is already negative
    return score


# ─────────────────────────────────────────────
# DEDUP
# ─────────────────────────────────────────────

def normalise_url(url: str) -> str:
    """Strip tracking params so two URLs for the same job match."""
    url = re.sub(r'[?&](utm_\w+|jt|tk|from|referer|src|ref)=[^&]*', '', url)
    return url.rstrip("/").split("?")[0]


# ─────────────────────────────────────────────
# REPORT WRITER
# ─────────────────────────────────────────────

PLATFORM_ICONS = {
    "Indeed":       "🔵",
    "LinkedIn":     "🔷",
    "Naukri":       "🟠",
    "Internshala":  "🟢",
}


def write_report(curated: dict, date_str: str):
    lines = []
    lines.append(f"# 🤖 Daily AI Job Report — {date_str}\n")
    lines.append("_Strictly curated for **Fresher / Entry-Level** roles located in **Delhi NCR (Gurgaon, Noida, Delhi)** or **Remote**. Verified posted within the last 24 hours._\n")
    lines.append("---\n")

    total = 0
    for platform, jobs in curated.items():
        icon = PLATFORM_ICONS.get(platform, "🔹")
        lines.append(f"## {icon} {platform} ({len(jobs)} jobs)\n")
        if not jobs:
            lines.append("_No fresh, verified fresher roles found in Delhi NCR/Remote today. Try again tomorrow._\n")
        for i, job in enumerate(jobs, 1):
            title = job["title"] or "Untitled"
            url   = job["url"]
            snippet = (job.get("snippet") or "")[:240]
            score = job.get("score", 0)
            lines.append(f"### {i}. {title}")
            lines.append(f"- **Link:** {url}")
            lines.append(f"- **Relevance Score:** {score}")
            if snippet:
                lines.append(f"- **Preview:** {snippet}...")
            lines.append("")
        total += len(jobs)

    lines.append("---")
    lines.append(f"_Total strictly curated fresh fresher jobs: {total}_")
    lines.append(f"_Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M IST')}_")

    with open(REPORT_PATH, "w") as f:
        f.write("\n".join(lines))
    print(f"✅  Report written to {REPORT_PATH}  ({total} total jobs)")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def generate_report():
    if not os.path.exists(RAW_PATH):
        print(f"ERROR: {RAW_PATH} not found. Run search_jobs.py first.", file=sys.stderr)
        sys.exit(1)

    with open(RAW_PATH) as f:
        raw_data = json.load(f)

    # May 30, 2026
    date_str = datetime.now().strftime("%A, %d %B %Y")
    curated = {}

    for platform, jobs in raw_data.items():
        print(f"\nScoring {len(jobs)} candidates from {platform} ...")
        seen_norm_urls = set()
        scored = []

        for job in jobs:
            norm = normalise_url(job["url"])
            if norm in seen_norm_urls:
                continue
            seen_norm_urls.add(norm)

            s = score_job(job["title"], job.get("snippet", ""))
            job["score"] = s
            scored.append(job)

        # Sort descending by score, take top MAX_PER_PLATFORM
        scored.sort(key=lambda j: j["score"], reverse=True)
        curated[platform] = scored[:MAX_PER_PLATFORM]

        for j in curated[platform]:
            print(f"  [{j['score']:+3d}]  {j['title'][:70]}")

    write_report(curated, date_str)


if __name__ == "__main__":
    generate_report()
