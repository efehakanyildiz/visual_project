"""
charts.py
---------
Matplotlib chart functions. Every function receives a Pandas DataFrame and a
Matplotlib Axes object and draws one chart on it. main.py embeds these charts
inside the Tkinter window with FigureCanvasTkAgg.
"""

import numpy as np

COLORS = ["#2a6fdb", "#e4572e", "#29a36a", "#f3a712", "#8e5ad7", "#5c6b7a"]
SEVERITY_COLORS = {"Low": "#29a36a", "Medium": "#f3a712", "High": "#e4572e"}


def _empty(ax, text="No data for the current filter"):
    ax.text(0.5, 0.5, text, ha="center", va="center", fontsize=12, color="gray")
    ax.set_axis_off()


def attack_type_bar(ax, df):
    """Bar chart: number of attacks per attack type."""
    if df.empty:
        return _empty(ax)
    counts = df["Attack Type"].value_counts()
    bars = ax.bar(counts.index, counts.values, color=COLORS[:len(counts)])
    ax.bar_label(bars, padding=3)
    ax.set_title("Attacks by Type")
    ax.set_ylabel("Number of attacks")


def severity_pie(ax, df):
    """Pie chart: share of Low / Medium / High severity."""
    if df.empty:
        return _empty(ax)
    counts = df["Severity Level"].value_counts().reindex(["Low", "Medium", "High"]).dropna()
    ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90,
           colors=[SEVERITY_COLORS[s] for s in counts.index],
           wedgeprops={"edgecolor": "white"})
    ax.set_title("Severity Distribution")


def monthly_trend(ax, df):
    """Line chart: attacks per month, one line per attack type."""
    if df.empty:
        return _empty(ax)
    monthly = df.groupby(["Month", "Attack Type"]).size().unstack(fill_value=0)
    for i, col in enumerate(monthly.columns):
        ax.plot(range(len(monthly)), monthly[col], label=col, color=COLORS[i], linewidth=1.6)
    # show only every 6th month label so the axis stays readable
    step = max(1, len(monthly) // 8)
    ax.set_xticks(range(0, len(monthly), step))
    ax.set_xticklabels(monthly.index[::step], rotation=45, ha="right", fontsize=8)
    ax.set_title("Monthly Attack Trend")
    ax.set_ylabel("Attacks per month")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)


def anomaly_histogram(ax, df):
    """Histogram of anomaly scores with mean and median lines (NumPy)."""
    if df.empty:
        return _empty(ax)
    scores = df["Anomaly Scores"].to_numpy()
    ax.hist(scores, bins=20, color=COLORS[0], edgecolor="white", alpha=0.85)
    mean, median = np.mean(scores), np.median(scores)
    ax.axvline(mean, color=COLORS[1], linestyle="--", label=f"Mean = {mean:.1f}")
    ax.axvline(median, color=COLORS[2], linestyle=":", label=f"Median = {median:.1f}")
    ax.set_title("Anomaly Score Distribution")
    ax.set_xlabel("Anomaly score")
    ax.set_ylabel("Frequency")
    ax.legend(fontsize=8)


def protocol_action_stacked(ax, df):
    """Stacked bar: what action was taken for each protocol."""
    if df.empty:
        return _empty(ax)
    table = df.groupby(["Protocol", "Action Taken"]).size().unstack(fill_value=0)
    bottom = np.zeros(len(table))
    for i, action in enumerate(table.columns):
        ax.bar(table.index, table[action], bottom=bottom, label=action, color=COLORS[i])
        bottom += table[action].to_numpy()
    ax.set_title("Action Taken per Protocol")
    ax.set_ylabel("Number of attacks")
    ax.legend(fontsize=8)


def hourly_heatmap(ax, df):
    """Heatmap: attack count by hour of day and attack type."""
    if df.empty:
        return _empty(ax)
    table = (df.groupby(["Attack Type", "Hour"]).size().unstack(fill_value=0)
             .reindex(columns=range(24), fill_value=0))
    image = ax.imshow(table.to_numpy(), aspect="auto", cmap="YlOrRd")
    ax.set_yticks(range(len(table.index)))
    ax.set_yticklabels(table.index)
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlabel("Hour of day")
    ax.set_title("Attacks by Hour of Day")
    ax.figure.colorbar(image, ax=ax, label="Attacks")


def browser_os_bar(ax, df):
    """Horizontal bar: browsers found with regex in the user-agent strings."""
    if df.empty:
        return _empty(ax)
    counts = df["Browser"].value_counts().sort_values()
    ax.barh(counts.index, counts.values, color=COLORS[4])
    for y, value in enumerate(counts.values):
        ax.text(value, y, f" {value}", va="center", fontsize=8)
    ax.set_title("Attacker Browsers (extracted with Regex)")
    ax.set_xlabel("Number of attacks")


def top_states_bar(ax, df, n=10):
    """Top n states (from the Geo-location column) by number of attacks."""
    if df.empty:
        return _empty(ax)
    counts = df["State"].value_counts().head(n).sort_values()
    ax.barh(counts.index, counts.values, color=COLORS[5])
    ax.set_title(f"Top {n} Locations (State)")
    ax.set_xlabel("Number of attacks")


# Name shown in the GUI  ->  drawing function
CHARTS = {
    "Attacks by Type": attack_type_bar,
    "Severity Distribution": severity_pie,
    "Monthly Attack Trend": monthly_trend,
    "Anomaly Score Histogram": anomaly_histogram,
    "Action Taken per Protocol": protocol_action_stacked,
    "Attacks by Hour (Heatmap)": hourly_heatmap,
    "Attacker Browsers (Regex)": browser_os_bar,
    "Top Locations": top_states_bar,
}


# ===========================================================================
# 3-SOURCE COMPARISON CHARTS
# These functions receive the Comparison object (comparison.py) instead of a
# DataFrame, because they combine the dataset, official stats and news.
# ===========================================================================
SOURCE_COLORS = {"Dataset Attacks": "#2a6fdb", "IC3 Complaints": "#e4572e",
                 "IC3 Losses (B$)": "#f3a712", "News Breaches (Wikipedia)": "#29a36a"}


def compare_index_trend(ax, comp):
    """All yearly series on one chart, scaled so that 2020 = 100."""
    idx = comp.index_table()
    for col in idx.columns:
        ax.plot(idx.index, idx[col], marker="o", linewidth=2, label=col, color=SOURCE_COLORS[col])
    ax.axhline(100, color="gray", linewidth=0.8, linestyle="--")
    ax.set_title("Three Sources on One Axis (Index: 2020 = 100)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Index (2020 = 100)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)


def compare_share_bars(ax, comp):
    """Grouped bars: attack-type share in the dataset vs in the news."""
    share = comp.share_comparison()
    x = np.arange(len(share.index))
    width = 0.38
    b1 = ax.bar(x - width / 2, share["Dataset %"], width, label="Dataset (synthetic)", color=COLORS[0])
    b2 = ax.bar(x + width / 2, share["News %"], width, label="News headlines (scraped)", color=COLORS[1])
    ax.bar_label(b1, fmt="%.1f%%", fontsize=8, padding=2)
    ax.bar_label(b2, fmt="%.1f%%", fontsize=8, padding=2)
    ax.set_xticks(x)
    ax.set_xticklabels(share.index)
    ax.set_ylabel("Share of attacks (%)")
    ax.set_title("Attack-Type Mix: Dataset vs News (2020-2025)")
    ax.legend(fontsize=8)


def compare_news_share_by_year(ax, comp):
    """Stacked 100% bars: headline categories per year (from the scraper)."""
    hl = comp.headlines
    table = pd_crosstab_percent(hl["Year"], hl["Category"])
    order = [c for c in ["Intrusion", "Malware", "DDoS", "Other"] if c in table.columns]
    bottom = np.zeros(len(table))
    for i, cat in enumerate(order):
        ax.bar(table.index.astype(str), table[cat], bottom=bottom, label=cat, color=COLORS[i])
        bottom += table[cat].to_numpy()
    ax.set_ylabel("Share of headlines (%)")
    ax.set_title("News Headlines by Category per Year (The Hacker News)")
    ax.legend(fontsize=8, loc="lower right")


def compare_long_term(ax, comp):
    """IC3 complaints 2000-2025 (bars) with losses on a second axis (line)."""
    off = comp.official
    ax.bar(off["Year"], off["IC3 Complaints"] / 1000, color=COLORS[1], alpha=0.75, label="Complaints (thousands)")
    ax.set_ylabel("Complaints (thousands)")
    ax.set_xlabel("Year")
    ax2 = ax.twinx()
    losses = off.dropna(subset=["IC3 Losses (Billion USD)"])
    ax2.plot(losses["Year"], losses["IC3 Losses (Billion USD)"], color="#222222", marker="o", label="Losses (billion $)")
    ax2.set_ylabel("Losses (billion $)")
    ax.axvspan(2019.5, 2025.5, color=COLORS[0], alpha=0.08)
    ax.text(2022.5, ax.get_ylim()[1] * 0.95, "dataset period", ha="center", fontsize=8, color=COLORS[0])
    ax.set_title("Official FBI IC3 Statistics 2000-2025")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left")


def compare_wiki_breaches(ax, comp):
    """News-reported data breaches per year (Wikipedia), stacked by method."""
    wiki = comp.wiki[(comp.wiki["Year"] >= 2004) & (comp.wiki["Year"] <= 2025)]
    table = wiki.groupby(["Year", "Category"]).size().unstack(fill_value=0)
    bottom = np.zeros(len(table))
    for i, cat in enumerate(table.columns):
        ax.bar(table.index, table[cat], bottom=bottom, label=cat, color=COLORS[i % len(COLORS)])
        bottom += table[cat].to_numpy()
    ax.set_title("News-Reported Data Breaches per Year by Method (Wikipedia)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Number of breaches")
    ax.legend(fontsize=7)


def compare_correlation_heatmap(ax, comp):
    """Correlation matrix of the yearly series (NumPy corrcoef)."""
    corr = comp.correlations()
    labels = ["Dataset", "IC3 compl.", "IC3 losses", "News breaches"]
    image = ax.imshow(corr.to_numpy(), cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=20)
    ax.set_yticklabels(labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{corr.iloc[i, j]:+.2f}", ha="center", va="center", fontsize=10)
    ax.set_title("Correlation Between Sources (2020-2025, Pearson r)")
    ax.figure.colorbar(image, ax=ax)


def pd_crosstab_percent(rows, cols):
    import pandas as pd
    return pd.crosstab(rows, cols, normalize="index") * 100


COMPARISON_CHARTS = {
    "Three Sources on One Axis (Index)": compare_index_trend,
    "Attack-Type Mix: Dataset vs News": compare_share_bars,
    "News Categories per Year": compare_news_share_by_year,
    "Official IC3 Statistics 2000-2025": compare_long_term,
    "News-Reported Breaches (Wikipedia)": compare_wiki_breaches,
    "Correlation Heatmap": compare_correlation_heatmap,
}
