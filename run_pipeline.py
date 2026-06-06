"""
run_pipeline.py
───────────────
Orchestrator script to execute the entire AI Job Finder pipeline:
1. Scrape fresh job candidates (search_jobs.py)
2. Score and curate the top listings (generate_report.py)
3. Dispatch the HTML report via email (send_email.py)
"""

import sys
import os
from datetime import datetime

# Add the directory to the path so we can import the scripts
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from search_jobs import run_job_search
    from generate_report import generate_report
    from send_email import send_email
except ImportError as e:
    print(f"Error importing pipeline components: {e}")
    sys.exit(1)


def main():
    print(f"\n🚀 Starting daily AI Job Finder pipeline: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}")
    
    # Step 1: Scrape & verify jobs
    print("\n--- STEP 1: Searching and verifying job listings ---")
    try:
        run_job_search()
        print("✓ Step 1 completed successfully.")
    except Exception as e:
        print(f"✗ Step 1 failed: {e}", file=sys.stderr)
        sys.exit(1)

    # Step 2: Score & curate top jobs
    print("\n--- STEP 2: Scoring and curating jobs ---")
    try:
        generate_report()
        print("✓ Step 2 completed successfully.")
    except Exception as e:
        print(f"✗ Step 2 failed: {e}", file=sys.stderr)
        sys.exit(1)

    # Step 3: Dispatch email
    print("\n--- STEP 3: Dispatching curated email report ---")
    try:
        send_email()
        print("✓ Step 3 completed successfully.")
    except Exception as e:
        print(f"✗ Step 3 failed: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"\n🎉 Daily AI Job Finder pipeline completed successfully at {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}!\n")


if __name__ == "__main__":
    main()
