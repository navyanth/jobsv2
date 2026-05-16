import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    EMAIL_ENABLED,
    EMAIL_SENDER,
    EMAIL_PASSWORD,
    EMAIL_RECIPIENT,
    SMTP_SERVER,
    SMTP_PORT,
)


def send_telegram(job: dict):
    """Send a Telegram message for a new job posting."""
    if not all([TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID]):
        print("[Notifier] Telegram credentials not set — skipping Telegram notification.")
        return

    emoji_map = {
        "naukri": "🟠",
        "linkedin": "🔵",
    }
    source_emoji = emoji_map.get(job.get("source", "").lower(), "💼")

    message = (
        f"🆕 <b>New Job Alert!</b> {source_emoji}\n\n"
        f"💼 <b>{job['title']}</b>\n"
        f"🏢 {job['company']}\n"
        f"📍 {job['location']}\n"
        f"🔗 <a href=\"{job['url']}\">View Job</a>\n\n"
        f"<i>Powered by Job Monitor</i>"
    )

    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
        }
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print(f"[Notifier] Telegram sent → {job['title']} @ {job['company']}")
        else:
            print(f"[Notifier] Telegram failed with status {response.status_code}: {response.text}")
    except Exception as e:
        print(f"[Notifier] Failed to send Telegram: {e}")


def send_email(job: dict):
    """Send an email notification for a new job posting."""
    if not EMAIL_ENABLED:
        return

    if not all([EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECIPIENT]):
        print("[Notifier] Email credentials not set — skipping email notification.")
        return

    emoji_map = {
        "naukri": "🟠",
        "linkedin": "🔵",
    }
    source_emoji = emoji_map.get(job.get("source", "").lower(), "💼")

    subject = f"🆕 New Job: {job['title']} @ {job['company']}"

    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6;">
            <h2>🆕 New Job Alert! {source_emoji}</h2>
            <p><strong>Position:</strong> {job['title']}</p>
            <p><strong>Company:</strong> {job['company']}</p>
            <p><strong>Location:</strong> {job['location']}</p>
            <p><strong>Source:</strong> {job['source']}</p>
            <p><a href="{job['url']}" style="background-color: #0A7EC0; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block;">View Job</a></p>
            <hr>
            <p><em>Powered by Job Monitor</em></p>
        </body>
    </html>
    """

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = EMAIL_SENDER
        msg["To"] = EMAIL_RECIPIENT

        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, EMAIL_RECIPIENT, msg.as_string())

        print(f"[Notifier] Email sent → {job['title']} @ {job['company']}")
    except Exception as e:
        print(f"[Notifier] Failed to send email: {e}")


def notify(job: dict):
    """Send notifications via all configured channels."""
    send_telegram(job)
    send_email(job)
