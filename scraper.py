"""
scraper.py
----------
Web Scraping with requests + BeautifulSoup (and Regex).

Two public web sources are scraped:

1) The Hacker News (thehackernews.com) - cybersecurity news headlines.
   For every quarter of 2020-2025 we open the news index page that lists the
   articles published before the end of that quarter and read the headline
   and the date of each article.  -> data/news_headlines.csv

2) Wikipedia "List of data breaches" - a table of publicly reported
   (news-covered) data breaches with year and method.
   -> data/news_wiki_breaches.csv

The results are saved as CSV files (a cache). The application always reads
the cache, so it also works without internet. Clicking
"Update news from web" in the app runs this scraper again.

Usage from the terminal:  python scraper.py
"""

import os
import re
import time
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HEADLINES_FILE = os.path.join(BASE_DIR, "data", "news_headlines.csv")
WIKI_FILE = os.path.join(BASE_DIR, "data", "news_wiki_breaches.csv")

THN_URL = "https://thehackernews.com/search?updated-max={date}T23:59:59%2B05:30&max-results=25"
WIKI_URL = "https://en.wikipedia.org/wiki/List_of_data_breaches"
HEADERS = {"User-Agent": "Mozilla/5.0 (VisualProgrammingCourseProject; educational use)"}

QUARTER_ENDS = ["03-31", "06-30", "09-30", "12-31"]
DATE_PATTERN = re.compile(r"[A-Z][a-z]{2} \d{1,2}, \d{4}")   # e.g. "Jun 30, 2021"
YEAR_PATTERN = re.compile(r"(19|20)\d{2}")                     # e.g. "2019"


def get_soup(url, timeout=15):
    """Download a page and return it as a BeautifulSoup object."""
    response = requests.get(url, headers=HEADERS, timeout=timeout)
    response.raise_for_status()               # raises an error for 403 / 404 / 500 ...
    return BeautifulSoup(response.text, "html.parser")


# ---------------------------------------------------------------- source 1
def scrape_hacker_news(years=range(2020, 2026), progress=None, delay=0.5):
    """
    Return a DataFrame with columns Date, Year, Headline.
    progress: optional function(text) used by the GUI to show status.
    """
    rows = []
    pages = [(y, q) for y in years for q in QUARTER_ENDS]
    for i, (year, quarter_end) in enumerate(pages, start=1):
        url = THN_URL.format(date=f"{year}-{quarter_end}")
        if progress:
            progress(f"The Hacker News: page {i}/{len(pages)} ({year}-{quarter_end})")
        soup = get_soup(url)

        for post in soup.select("div.body-post"):        # one article box
            title_tag = post.select_one("h2.home-title")
            date_tag = post.select_one(".h-datetime")
            if not title_tag or not date_tag:
                continue                                  # adverts have no date
            match = DATE_PATTERN.search(date_tag.get_text())
            if not match:
                continue
            date = datetime.strptime(match.group(), "%b %d, %Y")
            rows.append({"Date": date.strftime("%Y-%m-%d"), "Year": date.year,
                         "Headline": title_tag.get_text(strip=True)})
        time.sleep(delay)                                 # be polite to the server

    return pd.DataFrame(rows).drop_duplicates()


# ---------------------------------------------------------------- source 2
def scrape_wikipedia_breaches(progress=None):
    """Return a DataFrame with columns Year, Organization Type, Method."""
    if progress:
        progress("Wikipedia: downloading 'List of data breaches'")
    soup = get_soup(WIKI_URL)
    rows = []

    for table in soup.select("table.wikitable"):
        headers = [th.get_text(strip=True) for th in table.select("tr th")]
        if "Year" not in headers or "Method" not in headers:
            continue
        i_year, i_method = headers.index("Year"), headers.index("Method")
        i_org = headers.index("Organization type") if "Organization type" in headers else None

        for tr in table.select("tr")[1:]:
            for sup in tr.select("sup"):                  # remove [1] [2] reference marks
                sup.decompose()
            cells = [td.get_text(" ", strip=True) for td in tr.select("td")]
            if len(cells) <= max(i_year, i_method):
                continue
            year = YEAR_PATTERN.search(cells[i_year])
            if not year:
                continue
            rows.append({"Year": int(year.group()),
                         "Organization Type": cells[i_org] if i_org is not None else "",
                         "Method": cells[i_method]})
    return pd.DataFrame(rows)


def update_all(progress=None):
    """Scrape both sources and overwrite the cache files."""
    headlines = scrape_hacker_news(progress=progress)
    wiki = scrape_wikipedia_breaches(progress=progress)
    if headlines.empty or wiki.empty:
        raise ValueError("No data found - the website layout may have changed.")
    headlines.to_csv(HEADLINES_FILE, index=False)
    wiki.to_csv(WIKI_FILE, index=False)
    return len(headlines), len(wiki)


if __name__ == "__main__":
    n_headlines, n_wiki = update_all(progress=print)
    print(f"Saved {n_headlines} headlines -> {HEADLINES_FILE}")
    print(f"Saved {n_wiki} breach records -> {WIKI_FILE}")
