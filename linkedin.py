import time
import requests
from bs4 import BeautifulSoup
from config import LINKEDIN_SEARCHES, REQUEST_DELAY_SECONDS, MAX_JOBS_PER_SCRAPE

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://www.linkedin.com/",
}


def scrape_linkedin() -> list[dict]:
    """
    Scrapes LinkedIn public job search pages (no login needed).
    Returns a list of job dicts: {title, company, location, url, source}

    NOTE: LinkedIn's public search has anti-bot measures. This uses
    polite delays and standard headers. If blocked, reduce POLL_INTERVAL_MINUTES.
    """
    all_jobs = []

    for url in LINKEDIN_SEARCHES:
        print(f"[LinkedIn] Fetching: {url}")
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"[LinkedIn] Request failed for {url}: {e}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")

        # LinkedIn public job cards
        job_cards = soup.select("div.base-card, li.jobs-search__results-list > div")

        if not job_cards:
            job_cards = soup.select("[class*='job-search-card']") or \
                        soup.select("[data-entity-urn]")

        print(f"[LinkedIn] Found {len(job_cards)} cards on page.")

        for card in job_cards[:MAX_JOBS_PER_SCRAPE]:
            try:
                title_el   = card.select_one("h3.base-search-card__title, h3[class*='title']")
                company_el = card.select_one("h4.base-search-card__subtitle, a[class*='company']")
                loc_el     = card.select_one("span.job-search-card__location, [class*='location']")
                link_el    = card.select_one("a.base-card__full-link, a[class*='base-card']")

                title    = title_el.get_text(strip=True)   if title_el   else "Unknown Title"
                company  = company_el.get_text(strip=True) if company_el else "Unknown Company"
                location = loc_el.get_text(strip=True)     if loc_el     else "India"
                job_url  = link_el["href"]                 if link_el and link_el.has_attr("href") else url

                # Strip tracking params from URL for cleaner dedup hash
                job_url = job_url.split("?")[0] if "?" in job_url else job_url

                all_jobs.append({
                    "title":    title,
                    "company":  company,
                    "location": location,
                    "url":      job_url,
                    "source":   "linkedin",
                })
            except Exception as e:
                print(f"[LinkedIn] Error parsing card: {e}")
                continue

        time.sleep(REQUEST_DELAY_SECONDS)

    print(f"[LinkedIn] Total jobs collected: {len(all_jobs)}")
    return all_jobs
