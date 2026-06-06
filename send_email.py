"""
send_email.py
─────────────
Reads daily_job_report.md and sends it as a nicely formatted HTML email.
"""

import os
import re
import smtplib
import sys
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

# ─────────────────────────────────────────────
# CONFIG — loaded from environment / .env file
# ─────────────────────────────────────────────

def load_env(path=".env"):
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())

# Resolve paths relative to this script directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

ENV_PATH = os.path.join(SCRIPT_DIR, ".env")
load_env(ENV_PATH)

SENDER_EMAIL    = os.environ.get("SENDER_EMAIL", "your_sender_account@gmail.com")
SENDER_PASSWORD = os.environ.get("SENDER_APP_PASSWORD", "")
RECIPIENT_EMAIL = os.environ.get("RECIPIENT_EMAIL", "your_recipient_account@gmail.com")
REPORT_PATH     = os.path.join(SCRIPT_DIR, "daily_job_report.md")

PLATFORM_COLORS = {
    "Indeed":       "#0072B1",
    "LinkedIn":     "#2867B2",
    "Naukri":       "#f26522",
    "Internshala":  "#007bff",
}

# ─────────────────────────────────────────────
# MARKDOWN → HTML CONVERTER (minimal)
# ─────────────────────────────────────────────

def md_to_html(md: str) -> str:
    """Very lightweight Markdown → HTML converter (no dependencies)."""
    lines = md.split("\n")
    html_parts = []

    for line in lines:
        # H1
        if line.startswith("# "):
            html_parts.append(
                f'<h1 style="color:#1a1a2e;font-size:26px;margin-bottom:4px;">'
                f'{line[2:]}</h1>'
            )
        # H2 (platform header)
        elif line.startswith("## "):
            text = line[3:]
            match = re.search(r'(Indeed|LinkedIn|Naukri|Internshala)', text)
            color = PLATFORM_COLORS.get(match.group(1), "#333") if match else "#333"
            html_parts.append(
                f'<h2 style="color:{color};font-size:20px;border-bottom:2px solid {color};'
                f'padding-bottom:6px;margin-top:28px;">{text}</h2>'
            )
        # H3 (job title)
        elif line.startswith("### "):
            text = line[4:]
            html_parts.append(
                f'<h3 style="color:#1a1a2e;font-size:16px;margin:14px 0 4px;">{text}</h3>'
            )
        # Bullet with Link
        elif line.startswith("- **Link:**"):
            url = line.replace("- **Link:**", "").strip()
            html_parts.append(
                f'<p style="margin:2px 0;"><strong>🔗 Link:</strong> '
                f'<a href="{url}" style="color:#0066cc;text-decoration:none;">{url}</a></p>'
            )
        # Bullet with Score
        elif line.startswith("- **Relevance Score:**"):
            score = line.replace("- **Relevance Score:**", "").strip()
            html_parts.append(
                f'<p style="margin:2px 0;"><strong>⭐ Relevance Score:</strong> {score}</p>'
            )
        # Bullet with Preview
        elif line.startswith("- **Preview:**"):
            preview = line.replace("- **Preview:**", "").strip()
            html_parts.append(
                f'<p style="margin:2px 0 10px;color:#555;font-size:13px;'
                f'font-style:italic;border-left:3px solid #ccc;padding-left:8px;">'
                f'{preview}</p>'
            )
        # Horizontal rule
        elif line.strip() == "---":
            html_parts.append('<hr style="border:none;border-top:1px solid #e0e0e0;margin:20px 0;">')
        # Italics line (metadata at the bottom)
        elif line.startswith("_") and line.endswith("_"):
            text = line.strip("_")
            html_parts.append(f'<p style="color:#666;font-size:13px;font-style:italic;line-height:1.5;">{text}</p>')
        # Blank line
        elif line.strip() == "":
            pass
        else:
            html_parts.append(f'<p style="margin:4px 0;color:#333;">{line}</p>')

    body_html = "\n".join(html_parts)
    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Daily Fresher AI Jobs</title>
</head>
<body style="font-family:'Segoe UI',Arial,sans-serif;background:#f5f7fa;margin:0;padding:20px;">
  <div style="max-width:700px;margin:0 auto;background:#fff;border-radius:12px;
              padding:32px;box-shadow:0 2px 16px rgba(0,0,0,0.08);">
    {body_html}
  </div>
  <p style="text-align:center;color:#aaa;font-size:11px;margin-top:16px;">
    Sent by your AI Job Seeker Agent &bull; Strictly Fresh & Entry-Level
  </p>
</body>
</html>
"""


# ─────────────────────────────────────────────
# EMAIL SEND
# ─────────────────────────────────────────────

def send_email():
    if not SENDER_PASSWORD:
        print("ERROR: SENDER_APP_PASSWORD not set in .env", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(REPORT_PATH):
        print(f"ERROR: Report file not found at {REPORT_PATH}", file=sys.stderr)
        sys.exit(1)

    md_content = Path(REPORT_PATH).read_text()
    html_content = md_to_html(md_content)

    today = datetime.now().strftime("%d %b %Y")
    subject = f"🎯 Your Fresh Fresher AI Jobs Digest — {today}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = SENDER_EMAIL
    msg["To"]      = RECIPIENT_EMAIL

    plain_text = re.sub(r'<[^>]+>', '', html_content)
    msg.attach(MIMEText(plain_text, "plain"))
    msg.attach(MIMEText(html_content, "html"))

    print(f"Sending email to {RECIPIENT_EMAIL} ...")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())

    print(f"✅  Email sent successfully to {RECIPIENT_EMAIL}")


if __name__ == "__main__":
    send_email()
