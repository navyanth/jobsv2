from asyncio import exceptions
import time
import requests
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
from db import make_hash, is_new_job, save_job, init_db
from notifier import notify

def get_naukri_headers():
    print("\n[Browser] Opening naukri.com to capture headers...")
    with Stealth().use_sync(sync_playwright()) as p:
        # Advanced anti-bot measures
        browser = p.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-infobars',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--window-size=1920,1080',
            ]
        ) 
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080},
            java_script_enabled=True,
            locale="en-US",
            timezone_id="Asia/Calcutta"
        )
        page = context.new_page()
        
        captured_headers = {}

        def handle_request(request):
            nonlocal captured_headers
            # Log critical requests
            if "jobapi/v3/search" in request.url:
                print(f"[Browser] Match found: {request.url[:80]}...")
                if "nkparam" in request.headers:
                    print(f"[Browser] Captured headers with nkparam!")
                    captured_headers = dict(request.headers)
                else:
                    print(f"[Browser] Found search request but nkparam missing.")
            elif "naukri.com" in request.url and (".js" not in request.url and ".css" not in request.url):
                 # print(f"[Req] {request.url[:80]}...")
                 pass
        
        page.on("request", handle_request)
        
        try:
            print("[Browser] Visiting homepage first...")
            page.goto("https://www.naukri.com/", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(2000)
            
            search_url = "https://www.naukri.com/java-jobs-in-india?experience=0"
            print(f"[Browser] Navigating to {search_url}...")
            page.goto(search_url, wait_until="load", timeout=60000)
            
            print(f"[Browser] Page Title: {page.title()}")
            
            # Wait and scroll to trigger API calls
            timeout = 30
            start_time = time.time()
            while not captured_headers and (time.time() - start_time) < timeout:
                page.mouse.wheel(0, 1000)
                page.wait_for_timeout(2000)
                
            if not captured_headers:
                print("[Browser] API request not captured. Retrying with a click on a filter...")
                try:
                    # Try to find any filter to click
                    page.click("span:has-text('Work from office')", timeout=5000)
                    page.wait_for_timeout(5000)
                except:
                    pass
                
        except Exception as e:
            print(f"[Browser] Error during navigation: {e}")
            
        browser.close()
        return captured_headers

import json
import os

def load_settings():
    settings_path = os.path.join(os.path.dirname(__file__), "settings.json")
    if os.path.exists(settings_path):
        with open(settings_path, "r") as f:
            return json.load(f)
    return {"keyword": "java fresher", "location": "india", "experience": "0"}

def run_app(stop_event=None):
    init_db()
    api_url = "https://www.naukri.com/jobapi/v3/search"
    
    headers = None
    print("--- Naukri API Auto-Refresher Started ---")
    
    while True:
        if stop_event and stop_event.is_set():
            print("[Main] Stopping scraper...")
            break
            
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
                print("[Main] Failed to capture headers. Retrying in 10s...")
                if stop_event:
                    stop_event.wait(10)
                else:
                    time.sleep(10)
                continue
            
            headers = {k: v for k, v in headers.items() if not k.startswith(':')}

        try:
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
            print(f"[{timestamp}] Calling Naukri API for '{keyword}'...", end=" ", flush=True)
            
            response = requests.get(api_url, params=params, headers=headers, timeout=10)

            if response.status_code == 200:
                print(f"Status: {response.status_code}")
                try:
                    data = response.json()
                    jobs = data.get("jobDetails", [])
                    print(f"      -> Found {len(jobs)} jobs.")
                    new_jobs_found = 0
                    for job in jobs:
                        try:
                            title = job.get("title", job.get("jobTitle", "Unknown Title"))
                            company = job.get("companyName", "Unknown Company")
                            location_job = job.get("jobLocation", ["India"])[0] if job.get("jobLocation") else "India"
                            job_id = job.get("jobId", "")
                            job_url = f"https://www.naukri.com/job-listings-{job_id}" if job_id else api_url
                            
                            job_hash = make_hash(title, company, job_url)
                            if is_new_job(job_hash):
                                new_jobs_found += 1
                                job_data = {
                                    "title": title,
                                    "company": company,
                                    "location": location_job,
                                    "url": job_url,
                                    "source": "naukri",
                                    "hash": job_hash
                                }
                                print(f"      -> [New Job] {title} @ {company}")
                                notify(job_data)
                                save_job(job_data)
                        except Exception as inner_e:
                            print(f"      -> Error processing job: {inner_e}")
                            
                    if new_jobs_found == 0:
                        print("      -> No new jobs found in this batch.")

                except Exception as parse_err:
                    print(f"      -> Error parsing JSON: {parse_err}")
            elif response.status_code in [403, 401]:
                print(f"Status: {response.status_code} (Expired/Forbidden)")
                headers = None
                continue
            else:
                print(f"Status: {response.status_code}")
                if "captcha" in response.text.lower():
                    print("[Main] Captcha detected! Refreshing headers...")
                    headers = None
                    continue
        except Exception as e:
            print(f"\n[Main] Request failed: {e}")
            headers = None
            
        if stop_event:
            stop_event.wait(30) # Wait 30s or until stop_event is set
        else:
            time.sleep(30)

if __name__ == "__main__":
    try:
        run_app()
    except KeyboardInterrupt:
        print("\nApp stopped by user.")
