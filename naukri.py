import time
import requests
from bs4 import BeautifulSoup
from config import NAUKRI_SEARCHES, REQUEST_DELAY_SECONDS, MAX_JOBS_PER_SCRAPE

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def scrape_naukri() -> list[dict]:
    """
    Scrapes Naukri job listings from configured search URLs.
    Returns a list of job dicts: {title, company, location, url, source}
    """
    all_jobs = []

    for url in NAUKRI_SEARCHES:
        print(f"[Naukri] Fetching: {url}")
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"[Naukri] Request failed for {url}: {e}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")

        # Naukri job cards (selector may need update if Naukri redesigns)
        job_cards = soup.select("article.jobTuple, div.srp-jobtuple-wrapper")

        if not job_cards:
            # Fallback: try alternate selectors
            job_cards = soup.select("[class*='jobTuple']") or soup.select("[class*='job-card']")

        print(f"[Naukri] Found {len(job_cards)} cards on page.")

        for card in job_cards[:MAX_JOBS_PER_SCRAPE]:
            try:
                title_el   = card.select_one("a.title, a[class*='title'], h2 a")
                company_el = card.select_one("a.subTitle, a[class*='comp-name'], [class*='company']")
                loc_el     = card.select_one("li.fleft.grey-text, [class*='loc'], [class*='location']")

                title   = title_el.get_text(strip=True)   if title_el   else "Unknown Title"
                company = company_el.get_text(strip=True) if company_el else "Unknown Company"
                location = loc_el.get_text(strip=True)    if loc_el     else "India"
                job_url = title_el["href"]                if title_el and title_el.has_attr("href") else url

                # Clean up relative URLs
                if job_url.startswith("/"):
                    job_url = "https://www.naukri.com" + job_url

                all_jobs.append({
                    "title":    title,
                    "company":  company,
                    "location": location,
                    "url":      job_url,
                    "source":   "naukri",
                })
            except Exception as e:
                print(f"[Naukri] Error parsing card: {e}")
                continue

        time.sleep(REQUEST_DELAY_SECONDS)

    print(f"[Naukri] Total jobs collected: {len(all_jobs)}")
    return all_jobs
