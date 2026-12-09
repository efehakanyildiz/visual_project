"""
scraper.py
----------
Web scraping of 10 news websites (requests + BeautifulSoup + Regex).

Question: did the number of CYBERCRIME news articles grow between 2020 and 2025?

All 10 sites run on WordPress. WordPress publishes the list of articles of a
site at the public address  https://<site>/wp-json/wp/v2/posts  - we ask it
for all articles of one year, 100 per page, and read every headline.
The headlines arrive as small pieces of HTML (e.g. "Hackers&#8217; new tool"),
which we parse with BeautifulSoup to get clean text. Each headline is then
classified with Regex:

  * Cybercrime article : ransomware, hack, breach, malware, phishing, scam ...
  * AI article         : AI, artificial intelligence, ChatGPT, LLM, deepfake ...

Output (cache files read by the application):
  data/news_site_counts.csv   - per site and year: total / cybercrime / AI / both
  data/news_titles.csv        - every cybercrime or AI headline (for searching)

It also contains scrape_live_headlines(): classic HTML scraping of today's
headlines from The Hacker News home page with BeautifulSoup (a few seconds).

Usage:  python scraper.py          (about 1,300 pages - may take 10-15 minutes)
        python scraper.py live     (today's headlines only, a few seconds)
"""

import os
import re
import time

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COUNTS_FILE = os.path.join(BASE_DIR, "data", "news_site_counts.csv")
TITLES_FILE = os.path.join(BASE_DIR, "data", "news_titles.csv")

YEARS = range(2020, 2026)
HEADERS = {"User-Agent": "Mozilla/5.0 (VisualProgrammingCourseProject; educational use)"}
API = "https://{host}/wp-json/wp/v2/posts?per_page=100&page={page}&_fields=date,title,link" \
      "&after={year}-01-01T00:00:00&before={next_year}-01-01T00:00:00"

# name -> (host, type of site)
SITES = {
    "CyberScoop":       ("cyberscoop.com", "Security"),
    "DataBreaches.net": ("databreaches.net", "Security"),
    "HackRead":         ("hackread.com", "Security"),
    "Security Affairs": ("securityaffairs.com", "Security"),
    "SecurityWeek":     ("www.securityweek.com", "Security"),
    "IT Security Guru": ("www.itsecurityguru.org", "Security"),
    "CSO Online":       ("www.csoonline.com", "Security"),
    "HIPAA Journal":    ("www.hipaajournal.com", "Healthcare security"),
    "TechCrunch":       ("techcrunch.com", "General tech"),
    "SiliconANGLE":     ("siliconangle.com", "General tech"),
}

# ------------------------------------------------------------------ Regex
CYBER_PATTERN = re.compile(
    r"cyber ?crime|cyber-?criminal|cyber-?attack|ransomware|\bhack(?!athon)|breach|malware|"
    r"phishing|scam|fraud|\bddos\b|extortion|data leak|leaked|botnet|spyware|trojan|exploit|"
    r"zero-day|0-day|stolen|stealer|backdoor|threat actor", re.I)
# note: the same rules are used for the yearly counts and the live headlines
AI_PATTERN = re.compile(
    r"\bAI\b|artificial intelligence|\bLLMs?\b|ChatGPT|\bGPT|generative|deepfake|"
    r"machine learning|chatbot|agentic|Copilot|Gemini|OpenAI", re.I)


def clean_title(html_fragment):
    """'Hackers&#8217; <em>new</em> tool' -> "Hackers' new tool" (BeautifulSoup)."""
    return BeautifulSoup(html_fragment, "html.parser").get_text(" ", strip=True)


def get_page(host, year, page, retries=3):
    url = API.format(host=host, page=page, year=year, next_year=year + 1)
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=30)
            if response.status_code == 200:
                return response.json(), int(response.headers.get("X-WP-TotalPages", 1))
            if response.status_code == 400:          # page number beyond the last page
                return [], 0
        except requests.RequestException:
            pass
        time.sleep(2 * (attempt + 1))
    raise ConnectionError(f"Could not download {url}")


def scrape_site(name, host, site_type, progress=None, delay=0.2):
    """Return (yearly counts, list of interesting headlines) for one site."""
    counts, titles = [], []
    for year in YEARS:
        c = {"Site": name, "Type": site_type, "Year": year, "Total Articles": 0,
             "Cybercrime Articles": 0, "AI Articles": 0, "Cybercrime + AI Articles": 0}
        page, pages = 1, 1
        while page <= pages:
            if progress:
                progress(f"{name}: {year}, page {page}/{pages}")
            items, total_pages = get_page(host, year, page)
            if page == 1:
                pages = total_pages
            for item in items:
                title = clean_title(item["title"]["rendered"])
                is_cyber = bool(CYBER_PATTERN.search(title))
                is_ai = bool(AI_PATTERN.search(title))
                c["Total Articles"] += 1
                c["Cybercrime Articles"] += is_cyber
                c["AI Articles"] += is_ai
                c["Cybercrime + AI Articles"] += is_cyber and is_ai
                if is_cyber or is_ai:
                    titles.append({"Site": name, "Date": item["date"][:10], "Year": year,
                                   "Cybercrime": is_cyber, "AI": is_ai, "Headline": title,
                                   "Link": item.get("link", "")})
            page += 1
            time.sleep(delay)                          # be polite to the server
        counts.append(c)
    return counts, titles


# ------------------------------------------------------------------
# CLASSIC HTML SCRAPING with BeautifulSoup (live headlines of today)
# ------------------------------------------------------------------
LIVE_URL = "https://thehackernews.com/"
DATE_PATTERN = re.compile(r"[A-Z][a-z]{2} \d{1,2}, \d{4}")        # e.g. "Dec 09, 2026"


def scrape_live_headlines(url=LIVE_URL):
    """
    Download the HTML home page of The Hacker News and read the newest articles:
      requests      -> download the page
      BeautifulSoup -> find every article box (div.body-post), its headline
                       (h2.home-title) and its date (.h-datetime)
      Regex         -> cut the date out of the text and classify the headline
    """
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    rows = []
    for post in soup.select("div.body-post"):
        title_tag = post.select_one("h2.home-title")
        date_tag = post.select_one(".h-datetime")
        if title_tag is None or date_tag is None:        # adverts have no date
            continue
        date = DATE_PATTERN.search(date_tag.get_text())
        title = title_tag.get_text(strip=True)
        link = post.select_one("a.story-link")
        rows.append({"Site": "The Hacker News (live)", "Date": date.group() if date else "",
                     "Cybercrime": bool(CYBER_PATTERN.search(title)), "AI": bool(AI_PATTERN.search(title)),
                     "Headline": title, "Link": link["href"] if link else ""})
    return pd.DataFrame(rows)


def update_all(progress=None):
    """Scrape all 10 sites and overwrite the cache files."""
    all_counts, all_titles = [], []
    for name, (host, site_type) in SITES.items():
        counts, titles = scrape_site(name, host, site_type, progress)
        all_counts += counts
        all_titles += titles
    counts_df = pd.DataFrame(all_counts)
    if counts_df["Total Articles"].sum() == 0:
        raise ValueError("No articles found - the websites may be blocking the requests.")
    counts_df.to_csv(COUNTS_FILE, index=False)
    pd.DataFrame(all_titles).to_csv(TITLES_FILE, index=False)
    return len(counts_df), len(all_titles)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "live":
        live = scrape_live_headlines()
        for _, r in live.iterrows():
            tags = ("CYBER " if r["Cybercrime"] else "") + ("AI" if r["AI"] else "")
            print(f"{r['Date']:13} {tags:9} {r['Headline']}")
        sys.exit()
    n_rows, n_titles = update_all(progress=print)
    print(f"Saved {n_rows} site-year rows -> {COUNTS_FILE}")
    print(f"Saved {n_titles} cybercrime/AI headlines -> {TITLES_FILE}")
