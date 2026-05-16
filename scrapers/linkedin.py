import time
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from config import LINKEDIN_SEARCHES, REQUEST_DELAY_SECONDS, MAX_JOBS_PER_SCRAPE


def scrape_linkedin() -> list[dict]:
    """
    Scrapes LinkedIn public job search pages using Playwright (handles JavaScript).
    Returns a list of job dicts: {title, company, location, url, source}
    """
    all_jobs = []

    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        page = context.new_page()

        for url in LINKEDIN_SEARCHES:
            print(f"[LinkedIn] Fetching with Playwright: {url}")
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                time.sleep(REQUEST_DELAY_SECONDS)  # Be polite
                
                # Scroll to load more jobs
                page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
                time.sleep(2)
                
                # Wait for job cards to load
                try:
                    page.wait_for_selector("div.base-card, ul.jobs-search__results-list li", timeout=5000)
                except:
                    print(f"[LinkedIn] Job cards not found, checking page content...")

                # Get page HTML after JavaScript renders
                html = page.content()
                soup = BeautifulSoup(html, "html.parser")

                # Try multiple selectors for LinkedIn job cards
                job_cards = soup.select(
                    "div.base-card, "
                    "ul.jobs-search__results-list li, "
                    "li[data-job-id], "
                    "article[data-job-id]"
                )

                print(f"[LinkedIn] Found {len(job_cards)} cards on page.")

                for card in job_cards[:MAX_JOBS_PER_SCRAPE]:
                    try:
                        title_el = (
                            card.select_one("h3.base-search-card__title") or
                            card.select_one("h3") or
                            card.select_one("a[href*='linkedin.com/jobs']")
                        )

                        company_el = (
                            card.select_one("h4.base-search-card__subtitle") or
                            card.select_one("a[class*='company']") or
                            card.select_one("span[class*='company']")
                        )

                        loc_el = (
                            card.select_one("span.job-search-card__location") or
                            card.select_one("span[class*='location']")
                        )

                        link_el = card.select_one("a[href*='linkedin.com/jobs']")

                        if not title_el:
                            continue

                        title = title_el.get_text(strip=True)
                        company = company_el.get_text(strip=True) if company_el else "Unknown Company"
                        location = loc_el.get_text(strip=True) if loc_el else "India"
                        job_url = link_el.get("href", url) if link_el else url

                        # Strip tracking params
                        if "?" in job_url:
                            job_url = job_url.split("?")[0]

                        if title and len(title) > 3:
                            all_jobs.append({
                                "title": title,
                                "company": company,
                                "location": location,
                                "url": job_url,
                                "source": "linkedin",
                            })
                    except Exception as e:
                        print(f"[LinkedIn] Error parsing card: {e}")
                        continue

            except Exception as e:
                print(f"[LinkedIn] Failed to fetch {url}: {e}")
                continue

        browser.close()

    print(f"[LinkedIn] Total jobs collected: {len(all_jobs)}")
    return all_jobs
