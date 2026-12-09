"""
comparison.py
-------------
The core idea of the project: put THREE sources on the same time axis and
compare them (Pandas + NumPy + Regex).

  Source 1  Kaggle "Cyber Security Attacks" dataset (synthetic, extended to 2025)
  Source 2  Official FBI IC3 statistics (complaints + losses per year)
  Source 3  News scraped from the web with BeautifulSoup
              a) The Hacker News headlines  -> attack-type share in the news
              b) Wikipedia "List of data breaches" -> news-reported breaches per year
"""

import os
import re
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OFFICIAL_FILE = os.path.join(BASE_DIR, "data", "official_ic3_stats.csv")
HEADLINES_FILE = os.path.join(BASE_DIR, "data", "news_headlines.csv")
WIKI_FILE = os.path.join(BASE_DIR, "data", "news_wiki_breaches.csv")

YEARS = list(range(2020, 2026))          # years covered by all three sources
ATTACK_TYPES = ["Malware", "DDoS", "Intrusion"]

# ---------------------------------------------------------------- Regex rules
# A headline is put into the FIRST category whose pattern matches.
HEADLINE_RULES = [
    ("DDoS", re.compile(r"\bddos\b|denial[- ]of[- ]service|\bdos\b|botnet", re.I)),
    ("Malware", re.compile(r"malware|ransomware|trojan|spyware|rootkit|backdoor|stealer|"
                           r"\brat\b|loader|worm|virus|crypto-?min|miner|cryptojack", re.I)),
    ("Intrusion", re.compile(r"hack|breach|exploit|zero-day|0-day|vulnerab|flaw|\bbugs?\b|\brce\b|"
                             r"phishing|attack|\bapt\b|espionage|credential|brute|leak|"
                             r"compromis|hijack|injection|takeover|spoof", re.I)),
]

BREACH_RULES = [
    ("Malware", re.compile(r"ransomware|malware|trojan|javascript", re.I)),
    ("Hacking / Intrusion", re.compile(r"hack|cyber|credential|brute|phish|social engineering|"
                                       r"unauthori[sz]ed|zero-day|vulnerab|stuffing|compromis|"
                                       r"scraping|attack|alphv|lulzsec", re.I)),
    ("Poor security / Accidental", re.compile(r"poor security|misconfig|unsecured|unprotected|"
                                              r"accident|expos|publish|leak|\bapi\b|bucket|"
                                              r"aws|improper|deficiency|upload", re.I)),
    ("Lost device / Insider", re.compile(r"lost|stolen|inside|internal|theft|rogue|disc|tape|"
                                         r"whistle|selling|misuse", re.I)),
]


def classify(text, rules, default):
    for name, pattern in rules:
        if pattern.search(str(text)):
            return name
    return default


# ---------------------------------------------------------------- loading
def load_official():
    return pd.read_csv(OFFICIAL_FILE)


def load_headlines():
    df = pd.read_csv(HEADLINES_FILE)
    df["Category"] = df["Headline"].apply(lambda t: classify(t, HEADLINE_RULES, "Other"))
    return df


def load_wiki():
    df = pd.read_csv(WIKI_FILE).fillna("")
    df["Category"] = df["Method"].apply(lambda t: classify(t, BREACH_RULES, "Unknown"))
    return df


class Comparison:
    """Builds the yearly comparison table and the findings."""

    def __init__(self, attacks_df):
        self.attacks = attacks_df            # full dataset from DataManager
        self.reload()

    def reload(self):
        self.official = load_official()
        self.headlines = load_headlines()
        self.wiki = load_wiki()
        self.table = self.yearly_table()

    # ------------------------------------------------------------ tables
    def yearly_table(self):
        years = pd.Index(YEARS, name="Year")
        attacks = self.attacks[self.attacks["Year"].isin(YEARS)]

        table = pd.DataFrame(index=years)
        table["Dataset Attacks"] = attacks.groupby("Year").size()
        official = self.official.set_index("Year")
        table["IC3 Complaints"] = official["IC3 Complaints"]
        table["IC3 Losses (B$)"] = official["IC3 Losses (Billion USD)"]
        table["News Breaches (Wikipedia)"] = self.wiki.groupby("Year").size()
        table["Headlines Scraped"] = self.headlines.groupby("Year").size()

        # share of each attack type (percent) in the dataset and in the news
        dataset_share = pd.crosstab(attacks["Year"], attacks["Attack Type"], normalize="index") * 100
        news = self.headlines[self.headlines["Category"].isin(ATTACK_TYPES)]
        news_share = pd.crosstab(news["Year"], news["Category"], normalize="index") * 100
        for attack in ATTACK_TYPES:
            table[f"Dataset {attack} %"] = dataset_share.get(attack)
            table[f"News {attack} %"] = news_share.get(attack)
        return table.fillna(0).round(2)

    def index_table(self, base_year=2020):
        """Every series divided by its base-year value x 100 (makes units comparable)."""
        cols = ["Dataset Attacks", "IC3 Complaints", "IC3 Losses (B$)", "News Breaches (Wikipedia)"]
        data = self.table[cols].astype(float)
        return (data / data.loc[base_year] * 100).round(1)

    def correlations(self):
        """Pearson correlation between the yearly series (NumPy corrcoef)."""
        cols = ["Dataset Attacks", "IC3 Complaints", "IC3 Losses (B$)", "News Breaches (Wikipedia)"]
        matrix = np.corrcoef(self.table[cols].to_numpy(dtype=float).T)
        return pd.DataFrame(matrix, index=cols, columns=cols).round(2)

    def share_comparison(self, year=None):
        """Attack-type share (%) in the dataset vs. in the news, for one year or 2020-2025."""
        attacks = self.attacks[self.attacks["Year"].isin(YEARS)]
        news = self.headlines[self.headlines["Category"].isin(ATTACK_TYPES)]
        if year is not None:
            attacks = attacks[attacks["Year"] == year]
            news = news[news["Year"] == year]
        result = pd.DataFrame({
            "Dataset %": attacks["Attack Type"].value_counts(normalize=True) * 100,
            "News %": news["Category"].value_counts(normalize=True) * 100,
        }).reindex(ATTACK_TYPES).fillna(0)
        return result.round(1)

    @staticmethod
    def growth(series):
        """Compound annual growth rate (CAGR) in percent, first to last value."""
        first, last = float(series.iloc[0]), float(series.iloc[-1])
        n = len(series) - 1
        if first <= 0 or n <= 0:
            return 0.0
        return ((last / first) ** (1 / n) - 1) * 100

    def _breach_share(self, start, end, category):
        """Percent of Wikipedia breaches in [start, end] that belong to a category."""
        part = self.wiki[(self.wiki["Year"] >= start) & (self.wiki["Year"] <= end)]
        return (part["Category"] == category).mean() * 100 if len(part) else 0.0

    # ------------------------------------------------------------ findings
    def findings(self):
        """Plain-English conclusions generated from the numbers."""
        t = self.table
        idx = self.index_table()
        corr = self.correlations()
        share = self.share_comparison()
        cv = np.std(t["Dataset Attacks"]) / np.mean(t["Dataset Attacks"]) * 100
        first, last = YEARS[0], YEARS[-1]

        lines = [
            f"PERIOD: {first}-{last} (years covered by all three sources)",
            "",
            "1) VOLUME TREND",
            f"   - Official FBI IC3 complaints: {t.loc[first, 'IC3 Complaints']:,.0f} -> "
            f"{t.loc[last, 'IC3 Complaints']:,.0f}  (index {idx.loc[last, 'IC3 Complaints']:.0f}, "
            f"CAGR {self.growth(t['IC3 Complaints']):.1f}%/year)",
            f"   - Official losses: ${t.loc[first, 'IC3 Losses (B$)']:.1f}B -> "
            f"${t.loc[last, 'IC3 Losses (B$)']:.1f}B  (x{t.loc[last, 'IC3 Losses (B$)'] / t.loc[first, 'IC3 Losses (B$)']:.1f}, "
            f"CAGR {self.growth(t['IC3 Losses (B$)']):.1f}%/year)",
            f"   - Dataset attacks per year stay almost flat "
            f"(coefficient of variation {cv:.1f}%): the synthetic data does NOT show the real growth.",
            "",
            "2) CORRELATION WITH OFFICIAL DATA (Pearson r, yearly)",
            f"   - Dataset vs IC3 complaints : r = {corr.loc['Dataset Attacks', 'IC3 Complaints']:+.2f}",
            f"   - Dataset vs IC3 losses     : r = {corr.loc['Dataset Attacks', 'IC3 Losses (B$)']:+.2f}",
            f"   - News breaches vs IC3 compl.: r = {corr.loc['News Breaches (Wikipedia)', 'IC3 Complaints']:+.2f}",
            f"   - IC3 complaints vs losses  : r = {corr.loc['IC3 Complaints', 'IC3 Losses (B$)']:+.2f}",
            "",
            "3) ATTACK-TYPE MIX: DATASET vs NEWS (2020-2025)",
        ]
        for attack in ATTACK_TYPES:
            d, n = share.loc[attack, "Dataset %"], share.loc[attack, "News %"]
            lines.append(f"   - {attack:<9}: dataset {d:5.1f}%   news {n:5.1f}%   difference {n - d:+5.1f} pts")
        top_news = share["News %"].idxmax()
        lines += [
            f"   - The news is dominated by {top_news}; the dataset splits the three types ~33% each.",
            f"   - DDoS is {share.loc['DDoS', 'Dataset %'] / max(share.loc['DDoS', 'News %'], 0.1):.0f}x more "
            f"common in the dataset than in the news.",
            "",
            "4) HOW BREACHES HAPPEN (Wikipedia, long term)",
            f"   - 2004-2010: hacking {self._breach_share(2004, 2010, 'Hacking / Intrusion'):.0f}% , "
            f"lost device / insider {self._breach_share(2004, 2010, 'Lost device / Insider'):.0f}%",
            f"   - 2011-2025: hacking {self._breach_share(2011, 2025, 'Hacking / Intrusion'):.0f}% , "
            f"lost device / insider {self._breach_share(2011, 2025, 'Lost device / Insider'):.0f}%",
            "   - Breaches moved from physical loss (laptops, tapes) to remote hacking.",
            "",
            "CONCLUSION",
            "   Real-world cybercrime (official statistics) grew strongly after 2020, especially in",
            "   financial losses, while the synthetic dataset keeps a constant volume and an equal",
            "   attack-type mix. News coverage confirms the real picture: malware and intrusion",
            "   stories dominate and DDoS is rare. The dataset is useful for practising analysis",
            "   and building tools, but it should not be used to estimate real attack trends.",
            "",
            "NOTE: headline counts are a sample (~25 articles per quarter); Wikipedia lists only",
            "notable breaches, so recent years may still be incomplete.",
        ]
        return "\n".join(lines)
