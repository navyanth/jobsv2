import json
import os
import time
import threading
import sqlite3
import requests
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn
from playwright.sync_api import sync_playwright
from playwright_stealth import stealth_sync

# Import shared modules
from config import DB_PATH, SETTINGS_PATH
from db import make_hash, is_new_job, save_job, init_db, clear_db
from notifier import notify

app = FastAPI()

# ── Scraper Logic (Inline) ─────────────────────────────────────────────────────

def get_naukri_headers():
    print("\n[Browser] Opening naukri.com to capture headers...")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            ) 
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            )
            page = context.new_page()
            stealth_sync(page)
            captured_headers = {}

            def handle_request(request):
                nonlocal captured_headers
                if "jobapi/v3/search" in request.url:
                    if "nkparam" in request.headers:
                        captured_headers = dict(request.headers)
            
            page.on("request", handle_request)
            page.goto("https://www.naukri.com/", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(2000)
            
            # Use default search to trigger headers
            search_url = "https://www.naukri.com/java-jobs-in-india?experience=0"
            page.goto(search_url, wait_until="load", timeout=60000)
            
            # Wait for headers
            start_time = time.time()
            while not captured_headers and (time.time() - start_time) < 30:
                page.mouse.wheel(0, 500)
                page.wait_for_timeout(2000)
                
            browser.close()
            return captured_headers
    except Exception as e:
        print(f"[Browser] Error: {e}")
        return None

def load_settings():
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r") as f:
                return json.load(f)
        except:
            pass
    return {"keyword": "java fresher", "location": "india", "experience": "0"}

def run_scraper(stop_event):
    init_db()
    api_url = "https://www.naukri.com/jobapi/v3/search"
    headers = None
    
    print("--- Background Scraper Started ---")
    
    while not stop_event.is_set():
        settings = load_settings()
        keyword = settings.get("keyword", "java fresher")
        location = settings.get("location", "india")
        experience = settings.get("experience", "0")
        
        params = {
            "noOfResults": "50",
            "urlType": "search_by_key_loc",
            "searchType": "adv",
            "location": location,
            "keyword": keyword,
            "sort": "f",
            "pageNo": "1",
            "experience": experience,
            "k": keyword,
            "l": location,
            "nignbevent_src": "jobsearchDeskGNB",
            "seoKey": f"{keyword.replace(' ', '-')}-jobs-in-{location}",
            "src": "sortby",
            "latLong": ""
        }

        if not headers:
            headers = get_naukri_headers()
            if not headers:
                print("[Scraper] Failed to capture headers. Retrying in 30s...")
                stop_event.wait(30)
                continue
            headers = {k: v for k, v in headers.items() if not k.startswith(':')}

        try:
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
            print(f"[{timestamp}] Polling for '{keyword}'...")
            response = requests.get(api_url, params=params, headers=headers, timeout=15)

            if response.status_code == 200:
                data = response.json()
                jobs = data.get("jobDetails", [])
                for job in jobs:
                    title = job.get("title", job.get("jobTitle", "Unknown"))
                    company = job.get("companyName", "Unknown")
                    loc = job.get("jobLocation", ["India"])[0] if job.get("jobLocation") else "India"
                    job_id = job.get("jobId", "")
                    job_url = f"https://www.naukri.com/job-listings-{job_id}" if job_id else api_url
                    
                    job_hash = make_hash(title, company, job_url)
                    if is_new_job(job_hash):
                        job_data = {"title": title, "company": company, "location": loc, "url": job_url, "source": "naukri", "hash": job_hash}
                        print(f"      -> NEW: {title} @ {company}")
                        notify(job_data)
                        save_job(job_data)
            elif response.status_code in [403, 401]:
                headers = None # Force header refresh
        except Exception as e:
            print(f"[Scraper] Error: {e}")
            headers = None
            
        stop_event.wait(60) # Poll every 60 seconds

# ── Web App State ──────────────────────────────────────────────────────────────

stop_event = threading.Event()
scraper_thread = None

class Settings(BaseModel):
    keyword: str
    location: str
    experience: str

# ── API Endpoints ──────────────────────────────────────────────────────────────

@app.get("/api/settings")
def get_settings():
    return load_settings()

@app.post("/api/settings")
def save_settings(settings: Settings):
    # Ensure directory exists for Render persistent disk
    os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
    with open(SETTINGS_PATH, "w") as f:
        json.dump(settings.dict(), f, indent=4)
    return {"status": "success"}

@app.get("/api/jobs")
def get_jobs():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM seen_jobs ORDER BY seen_at DESC LIMIT 50")
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jobs

@app.get("/api/status")
def get_status():
    is_running = scraper_thread is not None and scraper_thread.is_alive()
    return {"status": "running" if is_running else "stopped"}

@app.post("/api/start")
def start():
    global scraper_thread, stop_event
    if scraper_thread and scraper_thread.is_alive(): return {"status": "running"}
    stop_event.clear()
    scraper_thread = threading.Thread(target=run_scraper, args=(stop_event,), daemon=True)
    scraper_thread.start()
    return {"status": "started"}

@app.post("/api/stop")
def stop():
    stop_event.set()
    return {"status": "stopped"}

@app.post("/api/clear-db")
def clear():
    clear_db()
    return {"status": "cleared"}

@app.get("/", response_class=HTMLResponse)
def index():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except:
        return "<h1>Job Dashboard</h1><p>Error loading index.html</p>"

# ── Lifecycle ──────────────────────────────────────────────────────────────────

@app.on_event("startup")
def startup_event():
    # Start scraper on app start
    start()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
