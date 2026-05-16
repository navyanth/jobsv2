import time
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from config import NAUKRI_SEARCHES, REQUEST_DELAY_SECONDS, MAX_JOBS_PER_SCRAPE


def scrape_naukri() -> list[dict]:
    """
    Scrapes Naukri job listings using Playwright (handles JavaScript).
    Returns a list of job dicts: {title, company, location, url, source}
    """
    all_jobs = []

    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        page = context.new_page()
        
        # Add stealth scripts to bypass detection
        stealth_script = """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => false,
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
            window.chrome = {
                runtime: {}
            };
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """
        page.add_init_script(stealth_script)

        for url in NAUKRI_SEARCHES:
            print(f"\n[Naukri] ====== DEBUG MODE ======")
            print(f"[Naukri] Fetching with Playwright: {url}")
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                print(f"[Naukri] ✓ Page loaded successfully")
                time.sleep(REQUEST_DELAY_SECONDS)
                
                # Wait for job cards to load
                try:
                    page.wait_for_selector("article.jobTuple, div.srp-jobtuple-wrapper", timeout=5000)
                    print(f"[Naukri] ✓ Job cards selector found!")
                except:
                    print(f"[Naukri] ✗ Job cards selector NOT found, trying alternative selectors...")

                # Get page HTML after JavaScript renders
                html = page.content()
                print(f"[Naukri] Page HTML length: {len(html)} characters")
                
                # Save HTML to file for inspection
                with open("naukri_debug.html", "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"[Naukri] ✓ Saved full HTML to naukri_debug.html")
                
                soup = BeautifulSoup(html, "html.parser")

                # Try multiple selectors for Naukri job cards
                selectors = [
                    "article.jobTuple",
                    "div.srp-jobtuple-wrapper",
                    "div[data-job-id]",
                    "li[data-job-id]",
                    "article[data-job-id]",
                    "div.jobCard",
                    "li.jobCard"
                ]
                
                job_cards = []
                for selector in selectors:
                    found = soup.select(selector)
                    if found:
                        print(f"[Naukri] ✓ Found {len(found)} cards with selector: {selector}")
                        job_cards = found
                        break
                    else:
                        print(f"[Naukri] ✗ No cards found with selector: {selector}")

                print(f"[Naukri] Total cards found: {len(job_cards)}")
                
                if len(job_cards) == 0:
                    # Debug: print page structure
                    print(f"[Naukri] ✗ NO JOBS FOUND! Printing first 1000 chars of HTML:")
                    print(html[:1000])
                    print("\n[Naukri] Looking for all 'a' tags on page:")
                    all_links = soup.find_all("a", limit=10)
                    for i, link in enumerate(all_links):
                        print(f"  Link {i}: {link.get('href')} - {link.get_text(strip=True)[:50]}")

                for i, card in enumerate(job_cards[:MAX_JOBS_PER_SCRAPE]):
                    try:
                        print(f"\n[Naukri] Processing card {i+1}...")
                        
                        title_el = (
                            card.select_one("a.title") or
                            card.select_one("a.jobTitle") or
                            card.select_one("h2 a") or
                            card.select_one("a[class*='title']")
                        )

                        company_el = (
                            card.select_one("a.subTitle") or
                            card.select_one("a.companyName") or
                            card.select_one("a[class*='comp']")
                        )

                        loc_el = (
                            card.select_one("li.fleft.grey-text") or
                            card.select_one("span.locLabel") or
                            card.select_one("span[class*='location']")
                        )

                        if not title_el:
                            print(f"[Naukri] ✗ No title found in card {i+1}")
                            continue

                        title = title_el.get_text(strip=True)
                        company = company_el.get_text(strip=True) if company_el else "Unknown Company"
                        location = loc_el.get_text(strip=True) if loc_el else "India"
                        job_url = title_el.get("href", url)

                        print(f"[Naukri] ✓ Card {i+1}: {title} @ {company} ({location})")

                        # Clean up relative URLs
                        if job_url.startswith("/"):
                            job_url = "https://www.naukri.com" + job_url

                        if title and len(title) > 3:
                            all_jobs.append({
                                "title": title,
                                "company": company,
                                "location": location,
                                "url": job_url,
                                "source": "naukri",
                            })
                    except Exception as e:
                        print(f"[Naukri] ✗ Error parsing card {i+1}: {e}")
                        continue

            except Exception as e:
                print(f"[Naukri] ✗ Failed to fetch {url}: {e}")
                import traceback
                traceback.print_exc()
                continue

        browser.close()

    print(f"\n[Naukri] ====== SUMMARY ======")
    print(f"[Naukri] Total jobs collected: {len(all_jobs)}")
    return all_jobs
