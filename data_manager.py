"""
data_manager.py
---------------
All work on the main dataset lives here (Pandas, NumPy, Regex, File I/O / Excel).

Main dataset: U.S. Department of Health and Human Services (HHS), Office for
Civil Rights - Breach Portal. Every row is a REAL data breach of health
information that affected 500 or more people and was officially reported.

The GUI (main.py) never touches the CSV directly; it asks this class for data.
"""

import re
import numpy as np
import pandas as pd

# Regex for invisible control characters (e.g. \x0b) that some HHS names contain.
# Excel files cannot store them, so they are removed while loading.
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

# Regex used to split multi-value cells such as "Email, Network Server"
SPLIT_PATTERN = re.compile(r"\s*,\s*")

# Regex used to group the official breach types into simpler categories.
# The first matching rule wins.
BREACH_CATEGORY_RULES = [
    ("Hacking / IT Incident", re.compile(r"hacking|it incident", re.I)),
    ("Unauthorized Access", re.compile(r"unauthorized", re.I)),
    ("Theft", re.compile(r"theft", re.I)),
    ("Loss", re.compile(r"loss", re.I)),
    ("Improper Disposal", re.compile(r"disposal", re.I)),
]
CYBER_CATEGORIES = ["Hacking / IT Incident"]
PHYSICAL_CATEGORIES = ["Theft", "Loss", "Improper Disposal"]

# Regex for "ransomware" style words in the free-text description (if present)
RANSOMWARE_PATTERN = re.compile(r"ransom|encrypt|lockbit|blackcat|alphv|clop|conti", re.I)


def breach_category(text):
    """Map the official 'Type of Breach' text to one simple category (Regex)."""
    for name, pattern in BREACH_CATEGORY_RULES:
        if pattern.search(str(text)):
            return name
    return "Other / Unknown"


def first_value(text):
    """'Email, Network Server' -> 'Email' (main location)."""
    parts = SPLIT_PATTERN.split(str(text).strip())
    return parts[0] if parts and parts[0] else "Unknown"


def is_valid_regex(pattern):
    try:
        re.compile(pattern)
        return True
    except re.error:
        return False


class DataManager:
    """Loads, cleans, filters and summarises the HHS breach dataset."""

    def __init__(self, csv_path):
        self.csv_path = csv_path
        self.df = self._load_and_clean(csv_path)
        self.filtered = self.df.copy()

    # ------------------------------------------------------------------ load
    def _load_and_clean(self, csv_path):
        df = pd.read_csv(csv_path)
        df.columns = [c.strip() for c in df.columns]

        df["Breach Submission Date"] = pd.to_datetime(df["Breach Submission Date"], errors="coerce")
        df = df.dropna(subset=["Breach Submission Date"])
        df["Year"] = df["Breach Submission Date"].dt.year
        df["Month"] = df["Breach Submission Date"].dt.to_period("M").astype(str)

        df["Individuals Affected"] = pd.to_numeric(df["Individuals Affected"], errors="coerce").fillna(0).astype(int)
        for col in ["Name of Covered Entity", "State", "Covered Entity Type", "Type of Breach",
                    "Location of Breached Information"]:
            df[col] = df[col].fillna("Unknown").astype(str).str.replace(CONTROL_CHARS, "", regex=True).str.strip()
        if "Web Description" in df.columns:
            df["Web Description"] = df["Web Description"].astype("string").str.replace(CONTROL_CHARS, "", regex=True)

        # Regex based helper columns
        df["Breach Category"] = df["Type of Breach"].apply(breach_category)
        df["Main Location"] = df["Location of Breached Information"].apply(first_value)
        df["Is Cyber"] = df["Breach Category"].isin(CYBER_CATEGORIES)
        if "Web Description" in df.columns:
            df["Mentions Ransomware"] = df["Web Description"].fillna("").str.contains(RANSOMWARE_PATTERN)
        else:
            df["Mentions Ransomware"] = False

        # NumPy: size class of a breach on a log10 scale (500 -> 2.7, 1M -> 6)
        df["Log10 Affected"] = np.round(np.log10(df["Individuals Affected"].clip(lower=1)), 2)
        df["Size Class"] = pd.cut(df["Individuals Affected"],
                                  bins=[0, 9_999, 99_999, 999_999, np.inf],
                                  labels=["500-10K", "10K-100K", "100K-1M", "1M+"])
        return df.sort_values("Breach Submission Date").reset_index(drop=True)

    # ------------------------------------------------------------ options
    def unique_values(self, column):
        return sorted(self.df[column].dropna().unique().tolist())

    # ------------------------------------------------------------- filter
    def apply_filters(self, category="All", entity_type="All", state="All", location="All",
                      year="All", min_affected=0, name_regex=""):
        """Filter with Pandas boolean masks and store the result."""
        df = self.df
        mask = pd.Series(True, index=df.index)
        if category != "All":
            mask &= df["Breach Category"] == category
        if entity_type != "All":
            mask &= df["Covered Entity Type"] == entity_type
        if state != "All":
            mask &= df["State"] == state
        if location != "All":
            mask &= df["Location of Breached Information"].str.contains(re.escape(location), case=False)
        if year != "All":
            mask &= df["Year"] == int(year)
        if min_affected:
            mask &= df["Individuals Affected"] >= int(min_affected)
        if name_regex.strip():
            mask &= df["Name of Covered Entity"].str.contains(name_regex.strip(), case=False, regex=True)
        self.filtered = df[mask]
        return self.filtered

    # ---------------------------------------------------------- statistics
    def summary(self, data=None):
        data = self.df if data is None else data
        if data.empty:
            return None
        affected = data["Individuals Affected"].to_numpy()
        largest = data.loc[data["Individuals Affected"].idxmax()]
        return {
            "total": len(data),
            "date_range": f"{data['Breach Submission Date'].min():%Y-%m-%d}  ->  "
                          f"{data['Breach Submission Date'].max():%Y-%m-%d}",
            "total_affected": int(affected.sum()),
            "median_affected": float(np.median(affected)),
            "mean_affected": float(np.mean(affected)),
            "p90_affected": float(np.percentile(affected, 90)),
            "cyber_pct": data["Is Cyber"].mean() * 100,
            "physical_pct": data["Breach Category"].isin(PHYSICAL_CATEGORIES).mean() * 100,
            "top_state": data["State"].mode()[0],
            "top_entity": data["Covered Entity Type"].mode()[0],
            "top_location": data["Main Location"].mode()[0],
            "largest_name": largest["Name of Covered Entity"],
            "largest_value": int(largest["Individuals Affected"]),
        }

    def yearly(self, data=None):
        """Breaches and people affected per year, split into cyber / other."""
        data = self.df if data is None else data
        table = data.groupby("Year").agg(
            Breaches=("Year", "size"),
            Cyber_Breaches=("Is Cyber", "sum"),
            Individuals_Affected=("Individuals Affected", "sum"),
        )
        table["Cyber_Share_%"] = (table["Cyber_Breaches"] / table["Breaches"] * 100).round(1)
        return table

    def largest(self, n=20, data=None):
        data = self.df if data is None else data
        return data.nlargest(n, "Individuals Affected")

    # -------------------------------------------------------------- export
    def export_to_excel(self, path, data=None):
        """Multi-sheet Excel report (File I/O & Excel topic)."""
        data = self.filtered if data is None else data
        cols = ["Name of Covered Entity", "State", "Covered Entity Type", "Individuals Affected",
                "Breach Submission Date", "Type of Breach", "Breach Category",
                "Location of Breached Information"]
        stats = self.summary(data) or {}
        summary_df = pd.DataFrame(
            [(k.replace("_", " ").title(), round(v, 2) if isinstance(v, float) else v) for k, v in stats.items()],
            columns=["Metric", "Value"])
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            data[cols].to_excel(writer, sheet_name="Filtered Breaches", index=False)
            summary_df.to_excel(writer, sheet_name="Summary", index=False)
            self.yearly(data).to_excel(writer, sheet_name="Per Year")
            pd.crosstab(data["Year"], data["Breach Category"]).to_excel(writer, sheet_name="Year x Category")
            data.groupby("State").size().sort_values(ascending=False).rename("Breaches").to_excel(
                writer, sheet_name="By State")
            for sheet in writer.sheets.values():
                for column_cells in sheet.columns:
                    sheet.column_dimensions[column_cells[0].column_letter].width = 20
        return path

    def export_to_csv(self, path, data=None):
        data = self.filtered if data is None else data
        data.to_csv(path, index=False)
        return path
