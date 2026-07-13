# 🤖 AI Job Finder & Curation Pipeline

Welcome! This project is an automated job search and curation engine. It crawls major job portals (Indeed, LinkedIn, Naukri, and Internshala) for **AI-first, prompt engineering, agentic development, and low-code/no-code** roles, filters them based on experience and location, scores them according to relevance, and emails a beautiful daily digest directly to your inbox.

This guide is designed to help anyone—even complete beginners—get the project set up and running in minutes.

---

## 📋 What Does This Project Do?

The pipeline operates in three simple steps when run:
1.  **Scrapes & Verifies Jobs (`search_jobs.py`):** Uses search backends to find matching postings, checks if they are less than 24 hours old, and performs a live redirect verification check to ensure the job listing is active and open to applications.
2.  **Crates & Scores Listings (`generate_report.py`):** Automatically scores listings by searching for high-value keywords (like *AI Agent*, *vibe coding*, *no-code*) and penalizes senior roles or traditional software engineering languages (like *C++*, *Java*, *Golang*).
3.  **Mails Your Report (`send_email.py`):** Formats the top-ranked jobs into a responsive, color-coded HTML email and dispatches it straight to your configured inbox.

All of this is tied together by **`run_pipeline.py`**, which executes these steps sequentially.

---

## 🔌 APIs Used

This project runs entirely on free-tier and open-source APIs:
*   **DuckDuckGo Search API (`ddgs`):** Programmatically queries search indexes to locate listings on target job portals without requiring API keys or developer accounts.
*   **Gmail SMTP SSL API (`smtplib`):** Connects securely to Google's SMTP servers to authenticate and deliver the HTML newsletter daily.
*   **HTTP/HTTPS Web APIs (`requests`):** Executes real-time status and redirect checks on job URLs to filter out expired listings dynamically.

---

## 💰 100% Free to Run

There are **no hidden costs or subscriptions** required to run this project:
*   **No Paid Scrapers:** Uses open-source searching rather than paid proxy networks or web scraping platforms.
*   **No Email Costs:** Uses standard Gmail SMTP, which has zero delivery fees for personal automation.
*   **No Hosting Fees:** Runs entirely on your local machine using built-in task schedulers.

---


## 🚀 Step-by-Step Setup Guide

Follow these steps in order to set up and run the project on your machine.

### Step 1: Install Python 3
Make sure you have Python 3 installed on your computer:
*   **macOS / Linux:** Open your Terminal and type `python3 --version`. If it is not installed, download it from [python.org](https://www.python.org/downloads/).
*   **Windows:** Open Command Prompt and type `python --version`. During installation, make sure to check the box that says **"Add Python to PATH"**.

### Step 2: Open the Project Directory
Open your command-line terminal application (Terminal on Mac, Command Prompt or PowerShell on Windows) and navigate to the project directory:
```bash
# On Mac/Linux (if folder is on your Desktop)
cd ~/Desktop/Job\ Seeker\ Project

# On Windows
cd %USERPROFILE%\Desktop\Job Seeker Project
```

### Step 3: Create & Activate a Virtual Environment
A virtual environment ensures that the packages we install do not conflict with other Python software on your computer.
```bash
# 1. Create the virtual environment folder named 'venv'
python3 -m venv venv

# 2. Activate the virtual environment
# On macOS and Linux:
source venv/bin/activate

# On Windows (Command Prompt):
venv\Scripts\activate.bat

# On Windows (PowerShell):
venv\Scripts\Activate.ps1
```
*Note: Once activated, you will see `(venv)` appear at the beginning of your terminal command line.*

### Step 4: Install Dependencies
Install the required external python packages by typing:
```bash
pip install ddgs requests
```

### Step 5: Configure Your Credentials (`.env` File)
For the email dispatcher to send reports, it needs to connect to an email account.
1.  In your folder, locate the file named `.env.example`.
2.  Duplicate or rename this file to **`.env`** (make sure there is a leading dot).
3.  Open `.env` in a text editor (like VS Code, Notepad, or TextEdit).
4.  Configure the variables:
    *   `SENDER_EMAIL`: The Gmail address that will send the digest.
    *   `RECIPIENT_EMAIL`: The email address where you want to receive the job report (can be the same as sender).
    *   `SENDER_APP_PASSWORD`: **(Crucial Step)** Google no longer allows apps to sign in with your regular password. You must generate a secure **App Password**:
        1.  Go to your [Google Account Settings](https://myaccount.google.com/).
        2.  Navigate to **Security** -> Enable **2-Step Verification** (if not already enabled).
        3.  Go back to **Security** -> Click **2-Step Verification** -> Scroll to the bottom and select **App Passwords**.
        4.  Type a custom name (e.g. "Job Finder") and click **Create**.
        5.  Copy the 16-character passcode shown (e.g. `abcd efgh ijkl mnop`) and paste it directly into your `.env` file without spaces.

---

## 🏃 How to Run the Project

Ensure your virtual environment is activated, then run:
```bash
python run_pipeline.py
```
This will launch the orchestrator. You will see terminal output showing:
1.  Probing search engine health (Yahoo vs. Bing).
2.  Searching Indeed, LinkedIn, Naukri, and Internshala.
3.  Weeding out expired, duplicated, or foreign listings.
4.  Scoring the listings and compiling [daily_job_report.md](daily_job_report.md).
5.  Dispatched verification log confirming SMTP email delivery.

---

## ⏰ Automating Daily Runs

To run this automatically every morning without manually entering terminal commands:

### For macOS Users (LaunchAgent Daemon)
macOS uses LaunchDaemons for scheduled runs, which automatically bypass folder permissions.

1.  Copy the file `com.vinayaksahu.aijobfinder.plist` template.
2.  Create a file named `com.user.aijobfinder.plist` in your local `~/Library/LaunchAgents/` directory.
3.  Open the file and paste the configuration below (replace `/path/to/project/` with your folder's absolute path):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.user.aijobfinder</string>
    <key>ProgramArguments</key>
    <array>
        <string>/path/to/project/venv/bin/python</string>
        <string>/path/to/project/run_pipeline.py</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>11</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>/path/to/project/pipeline_cron.log</string>
    <key>StandardErrorPath</key>
    <string>/path/to/project/pipeline_cron.log</string>
    <key>WorkingDirectory</key>
    <string>/path/to/project</string>
</dict>
</plist>
```
4.  Load the daemon by running:
    ```bash
    launchctl load ~/Library/LaunchAgents/com.user.aijobfinder.plist
    ```

### For Windows Users (Task Scheduler)
1.  Open the Start Menu, search for **Task Scheduler**, and open it.
2.  Click **Create Basic Task** in the right-side panel.
3.  Name it "AI Job Finder" and click Next.
4.  Select **Daily**, choose your trigger time (e.g. 11:00 AM), and click Next.
5.  Select **Start a Program** and click Next.
6.  Configure:
    *   **Program/script:** Path to your virtualenv python: `C:\Users\YourName\Desktop\Job Seeker Project\venv\Scripts\python.exe`
    *   **Add arguments:** `run_pipeline.py`
    *   **Start in:** The absolute path to this folder: `C:\Users\YourName\Desktop\Job Seeker Project`
7.  Click Finish.

---

## 🛠️ Troubleshooting

*   **Error: `ModuleNotFoundError: No module named 'ddgs'`:**
    Your virtual environment is not activated. Run `source venv/bin/activate` (Mac/Linux) or `venv\Scripts\activate` (Windows) before executing.
*   **Error: `SMTPAuthenticationError`:**
    Your email or App Password in `.env` is incorrect. Verify that 2-Step Verification is active, generate a new App Password, and copy it precisely.
*   **Zero jobs found:**
    Portals might be rate-limiting your IP. The scraper automatically probes and switches backends (Yahoo/Bing) to recover. If still empty, try running the script again in a few minutes.
