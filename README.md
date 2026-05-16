# 🔍 Job Monitor — Naukri + LinkedIn → Telegram & Email

Monitors Naukri and LinkedIn every 30 minutes for **fresher Java / Full Stack / Backend** jobs in India and sends real-time **Telegram & Email alerts**.

---

## 📁 Project Structure

```
job-monitor/
├── main.py              # Flask app + scheduler (entry point)
├── config.py            # All settings & search URLs
├── db.py                # SQLite storage + deduplication
├── notifier.py          # Twilio WhatsApp sender
├── scrapers/
│   ├── naukri.py        # Naukri scraper
│   └── linkedin.py      # LinkedIn scraper
├── requirements.txt
├── render.yaml          # Render deployment config
└── README.md
```

---

## ⚙️ Setup Guide

### Step 1 — Telegram Bot Setup (Free)

1. Open Telegram and search for **@BotFather**
2. Send `/newbot` and follow the prompts to create a new bot
3. You'll receive a **Bot Token** (save this)
4. Find your **Chat ID**:
   - Search for **@userinfobot** in Telegram
   - Send `/start` to get your Chat ID (save this)
5. Start a conversation with your new bot

---

### Step 2 — Email Setup (Gmail Example)

1. Enable **2-Step Verification** on your Google Account
2. Go to [Google App Passwords](https://myaccount.google.com/apppasswords)
3. Select **Mail** and **Windows** (or your device)
4. Google generates a 16-character password (save this)
5. Note down your email address

For other email providers (Outlook, Yahoo, etc.), use their SMTP settings:
- **Outlook**: smtp-mail.outlook.com:587
- **Yahoo**: smtp.mail.yahoo.com:587

---

### Step 3 — Deploy to Render

1. Push this folder to a **GitHub repository**
2. Go to [https://render.com](https://render.com) → New → Web Service
3. Connect your GitHub repo
4. Render will auto-detect `render.yaml`
5. In the Render dashboard → Environment → Add these variables:

| Variable            | Value                          |
|---------------------|-------------------------------|
| `TELEGRAM_BOT_TOKEN`| From @BotFather                |
| `TELEGRAM_CHAT_ID`  | Your Chat ID (from @userinfobot)|
| `EMAIL_ENABLED`     | `true` or `false`              |
| `EMAIL_SENDER`      | Your email address (gmail.com) |
| `EMAIL_PASSWORD`    | App password (16 chars)        |
| `EMAIL_RECIPIENT`   | Where to send alerts           |
| `SMTP_SERVER`       | smtp.gmail.com (Gmail) or other|
| `SMTP_PORT`         | 587 (Gmail) or 465 (others)    |

6. Deploy! The service starts, runs a scrape immediately, then every 30 mins.

---

### Step 4 — Test It

Visit `https://your-render-url.onrender.com/trigger` in a browser to manually fire a scrape and check Telegram and email for alerts.

Visit `https://your-render-url.onrender.com/` to see live stats.

---

## 🔧 Customization (config.py)

| Setting                  | Default                        | Description                    |
|--------------------------|--------------------------------|--------------------------------|
| `KEYWORDS`               | java, full stack, backend...   | Job title keywords to match    |
| `POLL_INTERVAL_MINUTES`  | 30                             | How often to scrape            |
| `MAX_JOBS_PER_SCRAPE`    | 20                             | Max jobs fetched per URL       |
| `LOCATION`               | India                          | Target location                |

---

## 📲 Notification Format

**Telegram Message:**
```
🆕 New Job Alert! 🟠

💼 Java Developer - Fresher
🏢 Infosys
📍 Bangalore, India
🔗 [View Job](link)

Powered by Job Monitor
```

**Email Subject:**
```
🆕 New Job: Java Developer - Fresher @ Infosys
```

---

## ⚠️ Notes

- **Telegram**: Completely free, no rate limits. The bot must be started with `/start` command to receive messages.
- **Email**: Works with Gmail (requires app password), Outlook, Yahoo, etc. Each provider has different SMTP settings.
- **LinkedIn anti-bot**: LinkedIn may occasionally block scraping. The scraper uses polite delays. If alerts stop, check Render logs.
- **Naukri selectors**: If Naukri redesigns their site, CSS selectors in `scrapers/naukri.py` may need updating.
- **Render free tier**: Free services spin down after inactivity. Use a paid plan or add a keep-alive ping service to prevent downtime.

---

## 🛠️ Local Development

### On Linux/macOS (Bash):

```bash
pip install -r requirements.txt

# Set env vars
export TELEGRAM_BOT_TOKEN="your_bot_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"
export EMAIL_ENABLED="true"
export EMAIL_SENDER="your_email@gmail.com"
export EMAIL_PASSWORD="your_app_password"
export EMAIL_RECIPIENT="recipient@email.com"
export SMTP_SERVER="smtp.gmail.com"
export SMTP_PORT="587"

python main.py
# Visit http://localhost:5000/trigger to test
```

### On Windows (PowerShell):

```powershell
pip install -r requirements.txt

# Set env vars
$env:TELEGRAM_BOT_TOKEN="8576778182:AAE576w6J55hbXFfU41QdGUXjuQzkDMxFUg"
$env:TELEGRAM_CHAT_ID="996347385"
$env:EMAIL_ENABLED="true"
$env:EMAIL_SENDER="oneplusdashsale7@gmail.com"
$env:EMAIL_PASSWORD="vgtf pwvg bddd fcoz"
$env:EMAIL_RECIPIENT="navyanthbalu@gmail.com"
$env:SMTP_SERVER="smtp.gmail.com"
$env:SMTP_PORT="587"

python main.py
# Visit http://localhost:5000/trigger to test
```
pyt