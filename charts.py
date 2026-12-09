"""
charts.py
---------
Matplotlib chart functions. Every function draws one chart on a Matplotlib
Axes object; main.py embeds the figures in Tkinter with FigureCanvasTkAgg.

  * HHS charts receive a Pandas DataFrame (the filtered breaches)
  * Comparison / AI charts receive the Comparison object (comparison.py)
"""

import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

COLORS = ["#2a6fdb", "#e4572e", "#29a36a", "#f3a712", "#8e5ad7", "#5c6b7a", "#17becf", "#b5651d"]
CATEGORY_COLORS = {"Hacking / IT Incident": "#e4572e", "Unauthorized Access": "#f3a712",
                   "Theft": "#2a6fdb", "Loss": "#8e5ad7", "Improper Disposal": "#5c6b7a",
                   "Other / Unknown": "#bbbbbb"}


def _empty(ax, text="No data for the current filter"):
    ax.text(0.5, 0.5, text, ha="center", va="center", fontsize=12, color="gray")
    ax.set_axis_off()


def _year_axis(ax):
    """Show whole years only on the x axis (no 2012.5)."""
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))


def _millions(x, _pos=None):
    return f"{x / 1e6:.0f}M" if x >= 1e6 else f"{x / 1e3:.0f}K"


# =============================================================== HHS charts
def breaches_per_year(ax, df):
    """Stacked bars: breaches per year by breach category."""
    if df.empty:
        return _empty(ax)
    table = pd.crosstab(df["Year"], df["Breach Category"])
    bottom = np.zeros(len(table))
    for cat in table.columns:
        ax.bar(table.index, table[cat], bottom=bottom, label=cat, color=CATEGORY_COLORS.get(cat, "#999"))
        bottom += table[cat].to_numpy()
    ax.set_title("Reported Healthcare Breaches per Year by Type (HHS)")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("Number of breaches")
    ax.legend(fontsize=8)


def category_pie(ax, df):
    if df.empty:
        return _empty(ax)
    counts = df["Breach Category"].value_counts()
    small = counts[counts / counts.sum() < 0.03]
    if len(small) > 1:                       # merge tiny slices so labels do not overlap
        counts = counts.drop(small.index)
        counts["Other (small)"] = small.sum()
    ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90,
           colors=[CATEGORY_COLORS.get(c, "#999") for c in counts.index],
           wedgeprops={"edgecolor": "white"}, textprops={"fontsize": 8})
    ax.set_title("Breach Types")


def people_affected_per_year(ax, df):
    """Bars: total individuals affected per year (millions)."""
    if df.empty:
        return _empty(ax)
    yearly = df.groupby("Year")["Individuals Affected"].sum() / 1e6
    bars = ax.bar(yearly.index, yearly.values, color=COLORS[1])
    ax.bar_label(bars, fmt="%.0f", fontsize=7, padding=2)
    ax.set_title("People Affected per Year (millions)")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("Individuals affected (millions)")


def location_trend(ax, df, top=6):
    """Lines: where the breached data was stored, share per year."""
    if df.empty:
        return _empty(ax)
    main = df["Main Location"]
    top_locations = main.value_counts().head(top).index
    table = pd.crosstab(df["Year"], main.where(main.isin(top_locations), "Other"), normalize="index") * 100
    for i, col in enumerate([c for c in top_locations if c in table.columns]):
        ax.plot(table.index, table[col], marker="o", markersize=3, label=col, color=COLORS[i])
    ax.set_title("Where Was the Data? (share of breaches per year)")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("% of breaches")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)


def top_states(ax, df, n=15):
    if df.empty:
        return _empty(ax)
    counts = df["State"].value_counts().head(n).sort_values()
    ax.barh(counts.index, counts.values, color=COLORS[0])
    for y, v in enumerate(counts.values):
        ax.text(v, y, f" {v}", va="center", fontsize=8)
    ax.set_title(f"Top {n} States by Number of Breaches")
    ax.set_xlabel("Breaches")


def entity_type_bar(ax, df):
    if df.empty:
        return _empty(ax)
    counts = df["Covered Entity Type"].value_counts()
    bars = ax.bar(counts.index, counts.values, color=COLORS[:len(counts)])
    ax.bar_label(bars, padding=2, fontsize=8)
    ax.set_title("Breaches by Organisation Type")
    ax.tick_params(axis="x", labelsize=8, rotation=10)


def size_class_bar(ax, df):
    """How big are breaches? (NumPy/Pandas bins)"""
    if df.empty:
        return _empty(ax)
    counts = df["Size Class"].value_counts().sort_index()
    bars = ax.bar(counts.index.astype(str), counts.values, color=COLORS[4])
    ax.bar_label(bars, padding=2, fontsize=8)
    ax.set_title("Breach Size (people affected)")
    ax.set_ylabel("Number of breaches")


def affected_histogram(ax, df):
    """Histogram of log10(people affected) with mean / median lines."""
    if df.empty:
        return _empty(ax)
    values = df["Log10 Affected"].to_numpy()
    ax.hist(values, bins=30, color=COLORS[0], edgecolor="white")
    med = np.median(df["Individuals Affected"])
    ax.axvline(np.log10(med), color=COLORS[1], linestyle="--", label=f"Median = {med:,.0f} people")
    ax.set_xticks([3, 4, 5, 6, 7, 8])
    ax.set_xticklabels(["1K", "10K", "100K", "1M", "10M", "100M"])
    ax.set_title("Distribution of Breach Size (log scale)")
    ax.set_xlabel("People affected")
    ax.set_ylabel("Number of breaches")
    ax.legend(fontsize=8)


def monthly_trend(ax, df):
    if df.empty:
        return _empty(ax)
    monthly = df.groupby(df["Breach Submission Date"].dt.to_period("M")).size()
    x = monthly.index.to_timestamp()
    ax.plot(x, monthly.values, color=COLORS[5], linewidth=0.8, alpha=0.6, label="Monthly")
    ax.plot(x, monthly.rolling(12).mean().values, color=COLORS[1], linewidth=2, label="12-month average")
    ax.set_title("Monthly Breach Reports")
    ax.set_ylabel("Breaches per month")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)


CHARTS = {
    "Breaches per Year by Type": breaches_per_year,
    "People Affected per Year": people_affected_per_year,
    "Where Was the Data? (Location Trend)": location_trend,
    "Monthly Trend (12-month average)": monthly_trend,
    "Top States": top_states,
    "Organisation Types": entity_type_bar,
    "Breach Size Classes": size_class_bar,
    "Breach Size Histogram (log)": affected_histogram,
}


# ============================================================ NEWS charts
SITE_COLORS = ["#2a6fdb", "#e4572e", "#29a36a", "#f3a712", "#8e5ad7",
               "#5c6b7a", "#17becf", "#b5651d", "#d62728", "#7f7f7f"]


def news_stacked_by_site(ax, comp):
    """Cybercrime articles per year, stacked by site."""
    p = comp.site_pivot()
    p = p.loc[p.sum(axis=1).sort_values(ascending=False).index]
    bottom = np.zeros(p.shape[1])
    for i, site in enumerate(p.index):
        ax.bar(p.columns, p.loc[site], bottom=bottom, label=site, color=SITE_COLORS[i % 10])
        bottom += p.loc[site].to_numpy()
    for x, total in zip(p.columns, bottom):
        ax.text(x, total, f"{total:,.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_title("Cybercrime Articles per Year on 10 News Sites")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("Cybercrime articles")
    ax.legend(fontsize=7, ncol=2, loc="upper left")


def news_growth_bars(ax, comp):
    """Change of cybercrime articles 2020 -> 2025 per site."""
    g = comp.site_growth().sort_values("Change %")
    colors = ["#29a36a" if v > 0 else "#e4572e" for v in g["Change %"]]
    ax.barh(g.index, g["Change %"], color=colors)
    for y, (v, a, b) in enumerate(zip(g["Change %"], g["2020"], g["2025"])):
        ax.text(v, y, f"  {v:+.0f}%  ({a:,.0f} -> {b:,.0f})", va="center", fontsize=8,
                ha="left" if v >= 0 else "right")
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_title("Change in Cybercrime Articles, 2020 -> 2025")
    ax.set_xlabel("% change")
    lo, hi = g["Change %"].min(), g["Change %"].max()
    ax.set_xlim(min(lo * 1.6, -20), max(hi * 1.6, 20))


def news_heatmap(ax, comp):
    """Sites x years, each row as % of that site's 2020 value (2020 = 100)."""
    p = comp.site_pivot()
    idx = p.div(p[2020], axis=0) * 100
    image = ax.imshow(idx.to_numpy(), cmap="RdYlGn", vmin=0, vmax=200, aspect="auto")
    ax.set_xticks(range(len(idx.columns)))
    ax.set_xticklabels(idx.columns)
    ax.set_yticks(range(len(idx.index)))
    ax.set_yticklabels(idx.index, fontsize=8)
    for i in range(idx.shape[0]):
        for j in range(idx.shape[1]):
            ax.text(j, i, f"{idx.iloc[i, j]:.0f}", ha="center", va="center", fontsize=8)
    ax.set_title("Cybercrime Articles per Site (index, 2020 = 100)")
    ax.figure.colorbar(image, ax=ax, label="index")


def news_share_by_type(ax, comp):
    """Share of cybercrime in all articles: security sites vs general tech sites."""
    n = comp.news.copy()
    n["Group"] = np.where(n["Type"] == "General tech", "General tech sites (TechCrunch, SiliconANGLE)",
                          "Security sites (8)")
    g = n.groupby(["Year", "Group"])[["Cybercrime Articles", "Total Articles"]].sum()
    share = (g["Cybercrime Articles"] / g["Total Articles"] * 100).unstack()
    for i, col in enumerate(share.columns):
        ax.plot(share.index, share[col], marker="o", linewidth=2, label=col, color=COLORS[i])
        for x, y in zip(share.index, share[col]):
            ax.annotate(f"{y:.1f}%", (x, y), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7)
    ax.set_title("How Much of the News Is About Cybercrime?")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("% of all articles")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)


NEWS_CHARTS = {
    "Cybercrime Articles per Year (by site)": news_stacked_by_site,
    "Change per Site 2020 -> 2025": news_growth_bars,
    "Heatmap: Sites x Years": news_heatmap,
    "Cybercrime Share of All News": news_share_by_type,
}


# ======================================================== comparison charts
SERIES_COLORS = {"AI Adoption %": "#8e5ad7", "AI in Cyber News %": "#c39bd3",
                 "News Cybercrime Articles": "#2a6fdb", "News Cybercrime Share %": "#2a6fdb", "HHS Hacking Breaches": "#e4572e",
                 "IC3 Complaints": "#29a36a", "IC3 Losses (B$)": "#f3a712"}


def compare_news_hhs_ic3(ax, comp):
    """News vs real attacks vs official statistics (index 2020 = 100)."""
    cols = ["News Cybercrime Share %", "HHS Hacking Breaches", "IC3 Complaints", "IC3 Losses (B$)"]
    t = comp.table.loc[2020:2025, cols].astype(float)
    idx = t / t.loc[2020] * 100
    for col in cols:
        ax.plot(idx.index, idx[col], marker="o", linewidth=2.2, label=col, color=SERIES_COLORS[col])
        ax.annotate(f"{idx[col].iloc[-1]:.0f}", (idx.index[-1], idx[col].iloc[-1]),
                    textcoords="offset points", xytext=(6, 0), fontsize=8, color=SERIES_COLORS[col])
    ax.axhline(100, color="gray", linestyle="--", linewidth=0.8)
    ax.set_title("News vs Real Attacks vs Official Statistics (2020 = 100)")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("Index (2020 = 100)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)


def compare_hhs_vs_ic3(ax, comp):
    t = comp.table
    ax.bar(t.index, t["HHS Hacking Breaches"], color=COLORS[1], alpha=0.8, label="HHS hacking breaches")
    ax.set_ylabel("HHS hacking breaches")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax2 = ax.twinx()
    ax2.plot(t.index, t["IC3 Complaints"] / 1000, color=COLORS[0], marker="o", label="IC3 complaints (thousands)")
    ax2.set_ylabel("IC3 complaints (thousands)")
    ax.set_title("Healthcare Hacking vs National Cybercrime (2010-2025)")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left")


def compare_long_term(ax, comp):
    off = comp.official
    ax.bar(off["Year"], off["IC3 Complaints"] / 1000, color=COLORS[0], alpha=0.75, label="Complaints (thousands)")
    ax.set_ylabel("Complaints (thousands)")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax2 = ax.twinx()
    losses = off.dropna(subset=["IC3 Losses (Billion USD)"])
    ax2.plot(losses["Year"], losses["IC3 Losses (Billion USD)"], color="#222222", marker="o", label="Losses (billion $)")
    ax2.set_ylabel("Losses (billion $)")
    ax.set_title("Official FBI IC3 Statistics 2000-2025")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left")


def compare_correlation_heatmap(ax, comp):
    corr = comp.correlation_matrix()
    labels = ["AI adoption", "AI in cyber news", "News cyber art.", "HHS hacking", "IC3 compl.", "IC3 losses"]
    image = ax.imshow(corr.to_numpy(), cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=25, fontsize=8, ha="right")
    ax.set_yticklabels(labels, fontsize=8)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{corr.iloc[i, j]:+.2f}", ha="center", va="center", fontsize=8)
    ax.set_title("Correlation Matrix 2020-2025 (Pearson r)")
    ax.figure.colorbar(image, ax=ax)


COMPARISON_CHARTS = {
    "News vs Real Attacks vs Official Stats": compare_news_hhs_ic3,
    "Healthcare Hacking vs IC3 (2010-2025)": compare_hhs_vs_ic3,
    "Official IC3 Statistics 2000-2025": compare_long_term,
    "Correlation Heatmap": compare_correlation_heatmap,
}


# ================================================================ AI charts
def ai_percentages(ax, comp):
    """All PERCENTAGE series on one real 0-100% axis (no rescaling)."""
    t = comp.table.loc[2020:2025]
    ax.fill_between(t.index, t["AI Adoption %"], color=SERIES_COLORS["AI Adoption %"], alpha=0.2)
    series = [("AI Adoption %", "AI adoption (McKinsey)", "-", 3),
              ("GenAI Adoption %", "Generative AI adoption (McKinsey)", ":", 2),
              ("HHS Hacking Share %", "Hacking share of HHS breaches", "-", 2),
              ("News Cybercrime Share %", "Cybercrime share of all news (10 sites)", "-", 2),
              ("AI in Cyber News %", "Cybercrime news mentioning AI", "-.", 2)]
    colors = {"AI Adoption %": "#8e5ad7", "GenAI Adoption %": "#b07cc6", "HHS Hacking Share %": "#e4572e",
              "News Cybercrime Share %": "#2a6fdb", "AI in Cyber News %": "#c39bd3"}
    preds, _ = comp.forecast()
    if preds is None:                                  # scikit-learn missing -> no dashed forecast
        preds = pd.DataFrame()
    for col, label, ls, lw in series:
        s_ = t[col].dropna()
        ax.plot(s_.index, s_.values, linestyle=ls, linewidth=lw, marker="o", color=colors[col], label=label)
        if col in preds.columns:                       # ML forecast 2026-2028 as a dashed line
            ax.plot([2025] + list(preds.index), [s_.iloc[-1]] + list(preds[col]), linestyle="--",
                    linewidth=1.5, color=colors[col], alpha=0.7)
            ax.annotate(f"{preds[col].iloc[-1]:.1f}%", (2028, preds[col].iloc[-1]), textcoords="offset points",
                        xytext=(6, 0), fontsize=7, color=colors[col])
        ax.annotate(f"{s_.iloc[0]:.1f}%", (s_.index[0], s_.iloc[0]), textcoords="offset points",
                    xytext=(-8, 6), ha="right", fontsize=7, color=colors[col])
        ax.annotate(f"{s_.iloc[-1]:.1f}%", (s_.index[-1], s_.iloc[-1]), textcoords="offset points",
                    xytext=(6, 0), fontsize=8, color=colors[col], fontweight="bold")
    ax.axvline(2022.9, color="black", linestyle=":", linewidth=1)
    ax.text(2022.95, 96, "ChatGPT launch", fontsize=8)
    ax.set_ylim(0, 100)
    ax.axvspan(2025.5, 2028.6, color="gray", alpha=0.08)
    ax.text(2026.9, 3, "ML forecast (dashed)", fontsize=8, ha="center", color="gray")
    ax.set_xlim(2019.6, 2028.9)
    ax.set_title("AI and Cybercrime as Real Percentages (2020-2025) + Forecast to 2028")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("%")
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3)
    ax.grid(alpha=0.3)


def ai_trend_shapes(ax, comp):
    """Shape comparison: every series scaled to 0-100 (own lowest year -> own highest year).
    All series end at 100 because all of them peak in 2025 - the chart compares WHEN
    series rise, not HOW MUCH (see the percentages and growth-index charts for that)."""
    s = comp.scaled_table()
    ax.fill_between(s.index, s["AI Adoption %"], color=SERIES_COLORS["AI Adoption %"], alpha=0.25,
                    label="AI adoption % (McKinsey)")
    ax.plot(s.index, s["AI Adoption %"], color=SERIES_COLORS["AI Adoption %"], linewidth=3)
    styles = {"AI in Cyber News %": "-.", "News Cybercrime Share %": "-", "HHS Hacking Breaches": "-",
              "IC3 Complaints": "--", "IC3 Losses (B$)": "--"}
    for col, ls in styles.items():
        ax.plot(s.index, s[col], linestyle=ls, marker="o", linewidth=2, label=col, color=SERIES_COLORS[col])
    ax.axvline(2022.9, color="black", linestyle=":", linewidth=1)
    ax.text(2022.95, 103, "ChatGPT launch", fontsize=8)
    ax.set_ylim(-5, 112)
    ax.set_title("Trend Shapes: When Did Each Series Rise? (each scaled 0-100)")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("0 = its lowest year, 100 = its highest year")
    ax.legend(fontsize=7, loc="upper left")
    ax.grid(alpha=0.3)


def ai_small_multiples(ax, comp):
    """2x2 panels: AI adoption in the background of every cybercrime series."""
    fig = ax.figure
    fig.delaxes(ax)
    axes = fig.subplots(2, 2)
    t = comp.table.loc[2020:2025]
    panels = [("News Cybercrime Share %", "Cybercrime share of news (%)"),
              ("AI in Cyber News %", "% of cyber news mentioning AI"),
              ("HHS Hacking Breaches", "HHS hacking breaches"),
              ("IC3 Losses (B$)", "IC3 losses (billion $)")]
    for a, (col, title) in zip(axes.flat, panels):
        a2 = a.twinx()
        a2.fill_between(t.index, t["AI Adoption %"], color=SERIES_COLORS["AI Adoption %"], alpha=0.18)
        a2.plot(t.index, t["AI Adoption %"], color=SERIES_COLORS["AI Adoption %"], linewidth=1.2)
        a2.set_ylim(0, 100)
        a2.tick_params(labelsize=7, colors=SERIES_COLORS["AI Adoption %"])
        a.plot(t.index, t[col], color=SERIES_COLORS[col], marker="o", linewidth=2.2, zorder=3)
        a.set_zorder(a2.get_zorder() + 1)
        a.patch.set_visible(False)
        r = pearson_local(t["AI Adoption %"], t[col])
        a.set_title(f"{title}  (r = {r:+.2f})", fontsize=9)
        a.tick_params(labelsize=7)
        _year_axis(a)
        a.grid(alpha=0.3)
    fig.suptitle("Each Cybercrime Series with AI Adoption in the Background (purple area, right axis %)", fontsize=10)


def pearson_local(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.corrcoef(x, y)[0, 1])


def ai_connected_scatter(ax, comp):
    """Path through the years: x = AI adoption, y = cybercrime news articles."""
    t = comp.table.loc[2020:2025]
    x, y = t["AI Adoption %"].to_numpy(float), t["News Cybercrime Share %"].to_numpy(float)
    ax.plot(x, y, color="#999999", linewidth=1, zorder=1)
    for i in range(len(x) - 1):
        ax.annotate("", xy=(x[i + 1], y[i + 1]), xytext=(x[i], y[i]),
                    arrowprops=dict(arrowstyle="->", color="#666666", lw=1.2))
    sizes = 40 + t["HHS Hacking Breaches"].to_numpy(float) / 4
    sc = ax.scatter(x, y, s=sizes, c=t["IC3 Losses (B$)"], cmap="YlOrRd", edgecolor="black", zorder=3)
    for xi, yi, year in zip(x, y, t.index):
        ax.annotate(str(year), (xi, yi), textcoords="offset points", xytext=(8, 6), fontsize=9, fontweight="bold")
    ax.figure.colorbar(sc, ax=ax, label="IC3 losses (billion $)")
    ax.set_title("The Path 2020 -> 2025: AI Adoption vs Cybercrime News\n(bubble size = HHS hacking breaches)",
                 fontsize=10)
    ax.set_xlabel("AI adoption (% of organisations)")
    ax.set_ylabel("Cybercrime share of all news (%)")
    ax.grid(alpha=0.3)


def ai_inside_cyber_news(ax, comp):
    """Cybercrime articles split into 'mentions AI' / 'no AI', plus the AI share line."""
    n = comp.news_by_year()
    with_ai = n["Cybercrime + AI Articles"]
    without = n["Cybercrime Articles"] - with_ai
    ax.bar(n.index, without, color=COLORS[0], alpha=0.75, label="Cybercrime, no AI")
    ax.bar(n.index, with_ai, bottom=without, color=SERIES_COLORS["AI Adoption %"], label="Cybercrime + AI")
    ax.set_ylabel("Cybercrime articles")
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax2 = ax.twinx()
    ax2.plot(n.index, n["AI in Cyber News %"], color="black", marker="o", linewidth=2, label="% mentioning AI")
    for x, y in zip(n.index, n["AI in Cyber News %"]):
        ax2.annotate(f"{y:.1f}%", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
    ax2.set_ylabel("% of cybercrime articles mentioning AI")
    ax2.set_ylim(0, max(n["AI in Cyber News %"].max() * 1.4, 5))
    ax.set_title("AI Inside Cybercrime News")
    ax.set_ylim(0, n["Cybercrime Articles"].max() * 1.35)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left", ncol=3)


def ai_levels_vs_changes(ax, comp):
    ic = comp.ai_correlations()
    x = np.arange(len(ic))
    w = 0.38
    b1 = ax.bar(x - w / 2, ic["r (levels)"], w, label="Levels (raw yearly values)", color=COLORS[0])
    b2 = ax.bar(x + w / 2, ic["r (yearly changes)"], w, label="Yearly changes (trend removed)", color=COLORS[1])
    ax.bar_label(b1, fmt="%+.2f", fontsize=7, padding=2)
    ax.bar_label(b2, fmt="%+.2f", fontsize=7, padding=2)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([s.replace(" (", "\n(").replace("News ", "News\n").replace("HHS ", "HHS\n").replace("IC3 ", "IC3\n")
                        for s in ic.index], fontsize=7)
    ax.set_ylim(-1.15, 1.15)
    ax.set_ylabel("Pearson r with AI adoption")
    ax.set_title("Is It a Real Link or Just a Shared Trend? (2020-2025)")
    ax.legend(fontsize=8)


def ai_forecast(ax, comp):
    """Actual 2020-2025 (solid) and scikit-learn LinearRegression forecast 2026-2028 (dashed)."""
    preds, quality = comp.forecast()
    if preds is None:
        return _empty(ax, "scikit-learn is not installed.\nRun: pip install -r requirements.txt")
    t = comp.table.loc[2020:2025]
    cols = ["HHS Hacking Breaches", "IC3 Complaints", "IC3 Losses (B$)"]
    for col in cols:
        base = t[col].iloc[0]
        actual = t[col] / base * 100
        future = preds[col] / base * 100
        color = SERIES_COLORS[col]
        ax.plot(actual.index, actual.values, marker="o", linewidth=2.2, color=color,
                label=f"{col} - Linear  (R2 = {quality.loc[col, 'R2 (fit 2020-2025)']:.2f})")
        ax.plot([2025] + list(future.index), [actual.iloc[-1]] + list(future.values), linestyle="--",
                marker="o", markerfacecolor="white", linewidth=2, color=color)
        ax.annotate(f"{future.iloc[-1]:.0f}", (2028, future.iloc[-1]), textcoords="offset points",
                    xytext=(6, 0), fontsize=8, color=color)
    # Random Forest (monthly model) for HHS, summed per year, on the same index scale
    rf = comp.monthly_forecast()["yearly"]
    base = t["HHS Hacking Breaches"].iloc[0]
    rf_idx = rf / base * 100
    last = t["HHS Hacking Breaches"].iloc[-1] / base * 100
    ax.plot([2025] + list(rf_idx.index), [last] + list(rf_idx.values), linestyle="-.", marker="s",
            markerfacecolor="white", linewidth=2, color="#2a6fdb", label="HHS Hacking Breaches - Random Forest")
    ax.annotate(f"{rf_idx.iloc[-1]:.0f}", (2028, rf_idx.iloc[-1]), textcoords="offset points",
                xytext=(6, -8), fontsize=8, color="#2a6fdb")
    ax.axvspan(2025.5, 2028.5, color="gray", alpha=0.08)
    ax.text(2027, ax.get_ylim()[1] * 0.95, "forecast", ha="center", fontsize=8, color="gray")
    ax.axhline(100, color="gray", linestyle=":", linewidth=0.8)
    ax.set_title("Forecast 2026-2028: Linear Regression (dashed) vs Random Forest (dash-dot)\n(index, 2020 = 100)",
                 fontsize=10)
    ax.set_xlabel("Year")
    _year_axis(ax)
    ax.set_ylabel("Index (2020 = 100)")
    ax.legend(fontsize=7, loc="upper left")
    ax.grid(alpha=0.3)


def hhs_monthly_forecast(ax, comp):
    """HHS hacking breaches per month: Random Forest forecast vs Linear Regression forecast."""
    r = comp.monthly_forecast()
    if r is None:
        return _empty(ax, "scikit-learn is not installed.\nRun: pip install -r requirements.txt")
    hist = r["history"]["2018-01":]
    x_hist = hist.index.to_timestamp()
    ax.plot(x_hist, hist.values, color=COLORS[1], linewidth=0.8, alpha=0.5, label="Actual per month (HHS)")
    ax.plot(x_hist, hist.rolling(12).mean().values, color=COLORS[1], linewidth=2.2, label="Actual, 12-month average")
    test = r["test_2025"]
    ax.plot(test.index.to_timestamp(), test.values, color="#555555", linestyle=":", linewidth=1.8,
            label=f"RF test on 2025 (MAE = {r['mae_2025']:.1f} per month)")
    fc = r["forecast"]
    ax.plot(fc.index.to_timestamp(), fc.values, color=COLORS[0], linestyle="--", linewidth=2,
            label="Random Forest forecast (monthly)")
    preds, _ = comp.forecast()
    for year, total in preds["HHS Hacking Breaches"].items():
        ax.hlines(total / 12, pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31"),
                  color=COLORS[3], linewidth=2.5, linestyles="--",
                  label="Linear Regression forecast (yearly / 12)" if year == 2026 else None)
    a26 = r["actual_2026"]
    ax.scatter(a26.index.to_timestamp(), a26.values, color="black", s=18, zorder=4,
               label="Real 2026 months (reports still arriving)")
    ax.axvspan(pd.Timestamp("2026-01-01"), pd.Timestamp("2028-12-31"), color="gray", alpha=0.08)
    yearly = r["yearly"]
    ax.set_title(f"HHS Hacking Breaches per Month - Forecast 2026-2028\n"
                 f"RF yearly: {', '.join(f'{y}: {v:.0f}' for y, v in yearly.items())}   |   Linear yearly: "
                 f"{', '.join(f'{y}: {v:.0f}' for y, v in preds['HHS Hacking Breaches'].items())}", fontsize=9)
    ax.set_ylabel("Hacking breaches per month")
    ax.legend(fontsize=7, loc="upper left")
    ax.grid(alpha=0.3)


AI_CHARTS = {
    "Forecast 2026-2028 (scikit-learn)": ai_forecast,
    "HHS Monthly Forecast (Random Forest vs Linear)": hhs_monthly_forecast,
    "AI and Cybercrime as Real Percentages": ai_percentages,
    "Trend Shapes (each series scaled 0-100)": ai_trend_shapes,
    "AI Behind Every Series (4 panels)": ai_small_multiples,
    "Path 2020-2025 (connected scatter)": ai_connected_scatter,
    "AI Inside Cybercrime News": ai_inside_cyber_news,
    "Correlation: Levels vs Yearly Changes": ai_levels_vs_changes,
}
