import requests
import json
from config import KEYWORDS, REQUEST_DELAY_SECONDS, MAX_JOBS_PER_SCRAPE
import time


def scrape_naukri() -> list[dict]:
    """
    Scrapes Naukri jobs using their official API (no browser needed).
    Returns a list of job dicts: {title, company, location, url, source}
    """
    all_jobs = []

    # API Parameters
    search_params = [
        {"keyword": "java", "location": "india"},
        {"keyword": "full stack developer", "location": "india"},
        {"keyword": "backend developer", "location": "india"},
    ]

    headers = {
        "accept": "application/json",
        "accept-language": "en-US,en;q=0.9",
        "appid": "109",
        "clientid": "d3skt0p",
        "content-type": "application/json",
        "gid": "LOCATION,INDUSTRY,EDUCATION,FAREA_ROLE",
        "priority": "u=1, i",
        "referer": "https://www.naukri.com/",
        "sec-ch-ua": '"Google Chrome";v="147", "Not.A/Brand";v="8", "Chromium";v="147"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "systemid": "Naukri",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36"
    }

    api_url = "https://www.naukri.com/jobapi/v3/search"

    for param in search_params:
        keyword = param["keyword"]
        location = param["location"]

        print(f"[Naukri API] Fetching jobs for: {keyword} in {location}")

        try:
            # Build query params
            query_params = {
                "noOfResults": MAX_JOBS_PER_SCRAPE,
                "urlType": "search_by_key_loc",
                "searchType": "adv",
                "location": location,
                "keyword": keyword,
                "pageNo": 1,
                "experience": 0,
                "seoKey": f"{keyword.replace(' ', '-')}-jobs-in-{location}",
                "src": "directSearch",
                "latLong": "",
            }

            time.sleep(REQUEST_DELAY_SECONDS)
            response = requests.get(api_url, params=query_params, headers=headers, timeout=15)
            response.raise_for_status()

            data = response.json()
            print(f"[Naukri API] Response status: {response.status_code}")

            # Parse job listings
            if "jobDetails" in data:
                jobs = data["jobDetails"]
                print(f"[Naukri API] Found {len(jobs)} jobs for '{keyword}'")

                for job in jobs[:MAX_JOBS_PER_SCRAPE]:
                    try:
                        title = job.get("jobTitle", "Unknown Title")
                        company = job.get("companyName", "Unknown Company")
                        location = job.get("jobLocation", ["India"])[0] if job.get("jobLocation") else "India"
                        job_id = job.get("jobId", "")
                        job_url = f"https://www.naukri.com/job-listings-{job_id}" if job_id else api_url

                        # Filter by keywords
                        title_lower = title.lower()
                        if not any(kw in title_lower for kw in KEYWORDS):
                            continue

                        all_jobs.append({
                            "title": title,
                            "company": company,
                            "location": location,
                            "url": job_url,
                            "source": "naukri",
                        })
                        print(f"[Naukri API] ✓ {title} @ {company}")

                    except Exception as e:
                        print(f"[Naukri API] Error parsing job: {e}")
                        continue
            else:
                print(f"[Naukri API] No jobDetails in response")

        except Exception as e:
            print(f"[Naukri API] Failed to fetch {keyword}: {e}")
            continue

    print(f"[Naukri API] Total jobs collected: {len(all_jobs)}")
    return all_jobs
