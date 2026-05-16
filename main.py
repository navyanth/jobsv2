"""
Job Monitor — Main entry point
Runs a Flask web server (required by Render) + APScheduler background job.
"""

import os
from flask import Flask, jsonify
from apscheduler.schedulers.background import BackgroundScheduler

from config import POLL_INTERVAL_MINUTES, KEYWORDS
from db import init_db, is_new_job, save_job, make_hash
from notifier import notify
from scrapers.naukri_api import scrape_naukri
from scrapers.linkedin import scrape_linkedin

app = Flask(__name__)

# ── Stats tracker (in-memory, resets on restart) ──────────────────────────────
stats = {"total_new": 0, "last_run": "Never", "runs": 0}


def keyword_matches(job: dict) -> bool:
    """Return True if the job title contains any of our target keywords."""
    title_lower = job.get("title", "").lower()
    return any(kw in title_lower for kw in KEYWORDS)


def run_monitor():
    """Core monitoring task — scrape, deduplicate, notify."""
    import datetime
    print(f"\n[Monitor] ── Starting run at {datetime.datetime.now()} ──")
    stats["runs"] += 1
    stats["last_run"] = str(datetime.datetime.now())

    all_jobs = []
    all_jobs.extend(scrape_naukri())
    all_jobs.extend(scrape_linkedin())

    new_count = 0
    for job in all_jobs:
        # 1. Keyword filter
        if not keyword_matches(job):
            continue

        # 2. Deduplication
        job_hash = make_hash(job["title"], job["company"], job["url"])
        if not is_new_job(job_hash):
            continue

        # 3. It's new — save + notify
        job["hash"] = job_hash
        save_job(job)
        notify(job)
        new_count += 1
        print(f"[Monitor] NEW → {job['title']} @ {job['company']} ({job['source']})")

    stats["total_new"] += new_count
    print(f"[Monitor] ── Done. {new_count} new job(s) found. ──\n")


# ── Flask Routes ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return jsonify({
        "status": "running",
        "last_run": stats["last_run"],
        "total_runs": stats["runs"],
        "total_new_jobs_notified": stats["total_new"],
        "poll_interval_minutes": POLL_INTERVAL_MINUTES,
        "keywords": KEYWORDS,
    })


@app.route("/trigger", methods=["GET"])
def trigger():
    """Manually trigger a scrape run (useful for testing)."""
    run_monitor()
    return jsonify({"status": "triggered", "stats": stats})


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# ── Scheduler ─────────────────────────────────────────────────────────────────

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_monitor,
        trigger="interval",
        minutes=POLL_INTERVAL_MINUTES,
        id="job_monitor",
        replace_existing=True,
    )
    scheduler.start()
    print(f"[Scheduler] Running every {POLL_INTERVAL_MINUTES} minutes.")
    return scheduler


# ── Startup ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    scheduler = start_scheduler()

    # Run once immediately on startup
    run_monitor()

    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
