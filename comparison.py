"""
comparison.py
-------------
The analysis core of the project (Pandas + NumPy).

Four sources on the same time axis:
  1) HHS Breach Portal   - real U.S. healthcare data breaches (main dataset)
  2) FBI IC3             - official internet-crime complaints and losses
  3) 10 news websites    - cybercrime / AI headlines per year (scraper.py)
  4) McKinsey survey     - % of organisations using AI

Main questions
  Q1  Did cybercrime news grow between 2020 and 2025 on the 10 sites?
  Q2  Does the news trend match real attacks (HHS) and official statistics (IC3)?
  Q3  How is the growth of cybercrime connected with the spread of AI?
"""

import os
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OFFICIAL_FILE = os.path.join(BASE_DIR, "data", "official_ic3_stats.csv")
AI_FILE = os.path.join(BASE_DIR, "data", "ai_adoption.csv")
NEWS_COUNTS_FILE = os.path.join(BASE_DIR, "data", "news_site_counts.csv")
NEWS_TITLES_FILE = os.path.join(BASE_DIR, "data", "news_titles.csv")

YEARS = list(range(2020, 2026))          # period covered by ALL sources
LONG_YEARS = list(range(2010, 2026))     # long view (HHS + IC3)


def pearson(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = ~(np.isnan(x) | np.isnan(y))
    if ok.sum() < 3:
        return np.nan
    return float(np.corrcoef(x[ok], y[ok])[0, 1])


def cagr(first, last, years):
    if first <= 0 or years <= 0:
        return 0.0
    return ((last / first) ** (1 / years) - 1) * 100


def min_max(series):
    """Scale a series to 0-100: 0 = its lowest year, 100 = its highest year.
    Used only to compare the SHAPE (timing of rises and falls) of series that
    have very different units; it hides how big each change was."""
    s = series.astype(float)
    return (s - s.min()) / (s.max() - s.min()) * 100


class Comparison:
    def __init__(self, data_manager):
        self.dm = data_manager
        self.reload()

    def reload(self):
        self.__dict__.pop("_monthly", None)
        self.official = pd.read_csv(OFFICIAL_FILE)
        self.ai = pd.read_csv(AI_FILE)
        self.news = pd.read_csv(NEWS_COUNTS_FILE)
        self.news["Cybercrime Share %"] = (self.news["Cybercrime Articles"] /
                                           self.news["Total Articles"] * 100).round(2)
        self.titles = pd.read_csv(NEWS_TITLES_FILE) if os.path.exists(NEWS_TITLES_FILE) else None
        self.table = self.yearly_table()

    # ------------------------------------------------------------ tables
    def news_by_year(self):
        """Sum over the 10 sites per year."""
        g = self.news.groupby("Year")[["Total Articles", "Cybercrime Articles", "AI Articles",
                                       "Cybercrime + AI Articles"]].sum()
        g["Cybercrime Share %"] = (g["Cybercrime Articles"] / g["Total Articles"] * 100).round(1)
        g["AI in Cyber News %"] = (g["Cybercrime + AI Articles"] / g["Cybercrime Articles"] * 100).round(1)
        return g

    def site_pivot(self, value="Cybercrime Articles"):
        """Sites x years table."""
        return self.news.pivot_table(index="Site", columns="Year", values=value, aggfunc="sum")

    def site_growth(self):
        """Cybercrime articles 2020 vs 2025 for every site."""
        p = self.site_pivot()
        out = pd.DataFrame({"2020": p[2020], "2025": p[2025]})
        out["Change %"] = ((out["2025"] / out["2020"] - 1) * 100).round(1)
        out["Trend slope / year"] = [np.polyfit(YEARS, p.loc[s, YEARS].to_numpy(float), 1)[0].round(1)
                                     for s in p.index]
        share = self.site_pivot("Cybercrime Share %")
        out["Share 2020 %"] = share[2020].round(1)
        out["Share 2025 %"] = share[2025].round(1)
        out["Share change (pts)"] = (share[2025] - share[2020]).round(1)
        types = self.news.drop_duplicates("Site").set_index("Site")["Type"]
        out["Type"] = types
        return out.sort_values("Change %", ascending=False)

    def yearly_table(self):
        t = pd.DataFrame(index=pd.Index(LONG_YEARS, name="Year"))
        hhs = self.dm.yearly()
        t["HHS Hacking Breaches"] = hhs["Cyber_Breaches"]
        t["HHS Hacking Share %"] = hhs["Cyber_Share_%"]
        t["HHS People Affected (M)"] = (hhs["Individuals_Affected"] / 1e6).round(1)
        off = self.official.set_index("Year")
        t["IC3 Complaints"] = off["IC3 Complaints"]
        t["IC3 Losses (B$)"] = off["IC3 Losses (Billion USD)"]
        ai = self.ai.set_index("Year")
        t["AI Adoption %"] = ai["AI Adoption (% of organizations)"]
        t["GenAI Adoption %"] = ai["GenAI Adoption (% of organizations)"]
        news = self.news_by_year()
        t["News Cybercrime Articles"] = news["Cybercrime Articles"]
        t["News Cybercrime Share %"] = news["Cybercrime Share %"]
        t["AI in Cyber News %"] = news["AI in Cyber News %"]
        return t

    def percent_table(self):
        """The series that are real percentages (shown without rescaling)."""
        cols = ["AI Adoption %", "GenAI Adoption %", "HHS Hacking Share %",
                "News Cybercrime Share %", "AI in Cyber News %"]
        return self.table.loc[YEARS, cols]

    def scaled_table(self):
        """Every series scaled to 0-100 over 2020-2025 (shape comparison)."""
        cols = ["AI Adoption %", "AI in Cyber News %", "News Cybercrime Share %",
                "HHS Hacking Breaches", "IC3 Complaints", "IC3 Losses (B$)"]
        return self.table.loc[YEARS, cols].apply(min_max).round(1)

    def growth_table(self, base_year=2020):
        """Count series as growth index (base year = 100)."""
        cols = ["News Cybercrime Articles", "HHS Hacking Breaches", "IC3 Complaints", "IC3 Losses (B$)"]
        data = self.table.loc[YEARS, cols].astype(float)
        return (data / data.loc[base_year] * 100).round(0)

    # ---------------------------------------------------------- forecast
    FORECAST_SERIES = ["AI Adoption %", "News Cybercrime Share %", "AI in Cyber News %",
                       "HHS Hacking Share %", "HHS Hacking Breaches", "IC3 Complaints", "IC3 Losses (B$)"]

    def forecast(self):
        """scikit-learn LinearRegression forecast for 2026-2028 (see forecast.py).
        Returns (None, None) if scikit-learn is not installed, so the app still works."""
        try:
            from forecast import forecast_table
        except ImportError:
            return None, None
        return forecast_table(self.table, self.FORECAST_SERIES)

    def monthly_forecast(self):
        """Random Forest monthly forecast of HHS hacking breaches (cached, see forecast.py)."""
        if not hasattr(self, "_monthly"):
            try:
                from forecast import monthly_forecast
            except ImportError:
                return None
            self._monthly = monthly_forecast(self.dm.df)
        return self._monthly

    # ------------------------------------------------------ correlations
    def correlation_matrix(self):
        cols = ["AI Adoption %", "AI in Cyber News %", "News Cybercrime Share %",
                "HHS Hacking Breaches", "IC3 Complaints", "IC3 Losses (B$)"]
        return self.table.loc[YEARS, cols].astype(float).corr().round(2)

    def ai_correlations(self):
        """AI adoption vs each series, on levels and on year-over-year changes (2020-2025)."""
        t = self.table.loc[YEARS]
        ai = t["AI Adoption %"].to_numpy(float)
        rows = []
        for col in ["News Cybercrime Share %", "AI in Cyber News %", "HHS Hacking Breaches",
                    "IC3 Complaints", "IC3 Losses (B$)"]:
            y = t[col].to_numpy(float)
            rows.append({"Series": col, "r (levels)": round(pearson(ai, y), 2),
                         "r (yearly changes)": round(pearson(np.diff(ai), np.diff(y)), 2)})
        return pd.DataFrame(rows).set_index("Series")

    # ---------------------------------------------------------- findings
    def findings(self):
        t, news, growth = self.table, self.news_by_year(), self.site_growth()
        corr = self.correlation_matrix()
        aic = self.ai_correlations()
        first, last = YEARS[0], YEARS[-1]
        count_change = (news.loc[last, "Cybercrime Articles"] / news.loc[first, "Cybercrime Articles"] - 1) * 100
        total_change = (news.loc[last, "Total Articles"] / news.loc[first, "Total Articles"] - 1) * 100
        share_first, share_last = news.loc[first, "Cybercrime Share %"], news.loc[last, "Cybercrime Share %"]
        up_count = int((growth["Change %"] > 0).sum())
        up_share = int((growth["Share change (pts)"] > 0).sum())
        ai_first, ai_last = news.loc[first, "AI in Cyber News %"], news.loc[last, "AI in Cyber News %"]
        r_ns = corr.loc["News Cybercrime Share %"]

        lines = [
            "Q1) DID CYBERCRIME NEWS GROW 2020 -> 2025? (10 news sites)",
            f"   - Cybercrime articles (all sites): {news.loc[first, 'Cybercrime Articles']:,} -> "
            f"{news.loc[last, 'Cybercrime Articles']:,} ({count_change:+.0f}%)",
            f"   - But ALL articles of the 10 sites: {news.loc[first, 'Total Articles']:,} -> "
            f"{news.loc[last, 'Total Articles']:,} ({total_change:+.0f}%)",
            f"   - Cybercrime share of all news: {share_first:.1f}% -> {share_last:.1f}% "
            f"({share_last - share_first:+.1f} points)",
            f"   - Sites with more cybercrime articles: {up_count}/10;  with a higher cybercrime share: {up_share}/10",
            f"   - Biggest growth: {growth.index[0]} ({growth['Change %'].iloc[0]:+.0f}%),"
            f"  biggest fall: {growth.index[-1]} ({growth['Change %'].iloc[-1]:+.0f}%)",
            "   -> " + ("Sites publish fewer articles overall, but a LARGER part of them is about cybercrime."
                     if share_last > share_first and total_change < 0 else
                     "Cybercrime coverage grew." if share_last > share_first else
                     "Cybercrime coverage did not grow."),
            "",
            "Q2) DOES THE NEWS MATCH REAL ATTACKS? (Pearson r, 2020-2025, news = share %)",
            f"   - News cybercrime share vs HHS hacking breaches: r = {r_ns['HHS Hacking Breaches']:+.2f}",
            f"   - News cybercrime share vs IC3 complaints:       r = {r_ns['IC3 Complaints']:+.2f}",
            f"   - News cybercrime share vs IC3 losses:           r = {r_ns['IC3 Losses (B$)']:+.2f}",
            f"   - Real attacks: HHS hacking {t.loc[first, 'HHS Hacking Breaches']:.0f} -> {t.loc[last, 'HHS Hacking Breaches']:.0f},"
            f"  IC3 losses ${t.loc[first, 'IC3 Losses (B$)']:.1f}B -> ${t.loc[last, 'IC3 Losses (B$)']:.1f}B",
            "",
            "Q3) CYBERCRIME AND AI",
            f"   - AI adoption (McKinsey): {t.loc[first, 'AI Adoption %']:.0f}% -> {t.loc[last, 'AI Adoption %']:.0f}%",
            f"   - Cybercrime articles that also mention AI: {ai_first:.1f}% -> {ai_last:.1f}% "
            f"(x{ai_last / max(ai_first, 0.1):.0f})",
            "   - Pearson r with AI adoption:          levels   yearly changes",
        ]
        for series, row in aic.iterrows():
            lines.append(f"       {series:<28} {row['r (levels)']:+.2f}     {row['r (yearly changes)']:+.2f}")
        mean_level, mean_change = aic["r (levels)"].mean(), aic["r (yearly changes)"].mean()
        lines += [
            "",
            "INTERPRETATION",
            f"   - The strongest link is INSIDE the news: AI appears in {ai_last / max(ai_first, 0.1):.0f}x more",
            "     cybercrime stories than in 2020 (deepfakes, AI phishing, attacks on AI tools).",
            f"   - Average r with AI: {mean_level:+.2f} on levels, {mean_change:+.2f} on yearly changes.",
            "     High r on levels mostly means that both series grow over time; after",
            "     removing that shared trend the link is much weaker.",
            "   -> AI and cybercrime grow TOGETHER, but the data does not prove that",
            "      AI CAUSES cybercrime.",
            "",
            "LIMITS: 6 yearly points; headline keyword rules can miss or over-count",
            "articles; HHS covers only U.S. healthcare; McKinsey changed its AI definition.",
        ]
        return "\n".join(lines)
