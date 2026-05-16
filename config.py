import os

# ── Job Search Filters ─────────────────────────────────────────────────────────
LOCATION = "India"

# ── Scraper Settings ───────────────────────────────────────────────────────────
POLL_INTERVAL_MINUTES = 1          # How often to check for new jobs
REQUEST_DELAY_SECONDS = 3           # Delay between requests (be polite)
MAX_JOBS_PER_SCRAPE = 20            # Max jobs to fetch per run per site

# ── Naukri URLs ────────────────────────────────────────────────────────────────
NAUKRI_SEARCHES = [
    "https://www.naukri.com/java-jobs-in-india?experience=0",
    "https://www.naukri.com/full-stack-developer-jobs-in-india?experience=0",
    "https://www.naukri.com/backend-developer-jobs-in-india?experience=0",
]

# ── LinkedIn URLs ──────────────────────────────────────────────────────────────
LINKEDIN_SEARCHES = [
    "https://www.linkedin.com/jobs/search/?keywords=java+fresher&location=India&f_E=1",
    "https://www.linkedin.com/jobs/search/?keywords=full+stack+developer+fresher&location=India&f_E=1",
    "https://www.linkedin.com/jobs/search/?keywords=backend+developer+fresher&location=India&f_E=1",
]

# ── Telegram Bot Credentials (set these in Render environment variables) ────
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")      # Bot token from @BotFather
TELEGRAM_CHAT_ID   = os.environ.get("TELEGRAM_CHAT_ID", "")        # Your Telegram chat ID

# ── Email Configuration (set these in Render environment variables) ────
EMAIL_ENABLED      = os.environ.get("EMAIL_ENABLED", "true").lower() == "true"
EMAIL_SENDER       = os.environ.get("EMAIL_SENDER", "")               # Your email address
EMAIL_PASSWORD     = os.environ.get("EMAIL_PASSWORD", "")             # App password (Gmail) or password
EMAIL_RECIPIENT    = os.environ.get("EMAIL_RECIPIENT", "")            # Where to send alerts
SMTP_SERVER        = os.environ.get("SMTP_SERVER", "smtp.gmail.com") # Gmail: smtp.gmail.com
SMTP_PORT          = int(os.environ.get("SMTP_PORT", "587"))        # Gmail: 587 (TLS) or 465 (SSL)

# ── Database & Settings ─────────────────────────────────────────────────────────
IS_RENDER = os.environ.get("RENDER", "false").lower() == "true"
BASE_DIR = "/data" if IS_RENDER else "."

DB_PATH = os.path.join(BASE_DIR, "jobs.db")
SETTINGS_PATH = os.path.join(BASE_DIR, "settings.json")
