"""
data_manager.py
---------------
All data work of the project lives here (Pandas, NumPy, Regex, File I/O / Excel).
The GUI (main.py) never touches the CSV directly; it asks this class for data.
"""

import re
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Regular expressions (Regex topic)
# ---------------------------------------------------------------------------
# A valid IPv4 address: four numbers 0-255 separated by dots.
IP_PATTERN = re.compile(
    r"^((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$"
)
# A partial IP the user may type in the search box, e.g. "192.168" or "10.0.".
PARTIAL_IP_PATTERN = re.compile(r"^\d{1,3}(\.\d{0,3}){0,3}$")

# Patterns used to read the browser and operating system out of the
# "Device Information" column (a browser user-agent string).
BROWSER_PATTERNS = [
    ("Opera", re.compile(r"Opera|OPR/")),
    ("Edge", re.compile(r"Edg/")),
    ("Chrome", re.compile(r"Chrome/")),
    ("Firefox", re.compile(r"Firefox/")),
    ("Internet Explorer", re.compile(r"MSIE|Trident/")),
    ("Safari", re.compile(r"Safari/")),
]
OS_PATTERNS = [
    ("Windows", re.compile(r"Windows")),
    ("Android", re.compile(r"Android")),
    ("iOS", re.compile(r"iPhone|iPad|iPod")),
    ("macOS", re.compile(r"Macintosh|Mac OS X")),
    ("Linux", re.compile(r"Linux|X11")),
]


def is_valid_ip(text):
    """Return True if text is a complete, valid IPv4 address."""
    return bool(IP_PATTERN.match(text.strip()))


def is_partial_ip(text):
    """Return True if text looks like the beginning of an IP address."""
    return bool(PARTIAL_IP_PATTERN.match(text.strip()))


def detect_browser(user_agent):
    """Find the browser name inside a user-agent string using regex."""
    for name, pattern in BROWSER_PATTERNS:
        if pattern.search(str(user_agent)):
            return name
    return "Other"


def detect_os(user_agent):
    """Find the operating system inside a user-agent string using regex."""
    for name, pattern in OS_PATTERNS:
        if pattern.search(str(user_agent)):
            return name
    return "Other"


class DataManager:
    """Loads, cleans, filters and summarises the cyber attack dataset."""

    def __init__(self, csv_path):
        self.csv_path = csv_path
        self.df = self._load_and_clean(csv_path)
        self.filtered = self.df.copy()  # result of the latest filter

    # ------------------------------------------------------------------ load
    def _load_and_clean(self, csv_path):
        df = pd.read_csv(csv_path)

        # Text timestamp -> real datetime, then helper columns for grouping
        df["Timestamp"] = pd.to_datetime(df["Timestamp"])
        df["Year"] = df["Timestamp"].dt.year
        df["Month"] = df["Timestamp"].dt.to_period("M").astype(str)
        df["Hour"] = df["Timestamp"].dt.hour

        # Empty cells in these columns mean "no", so fill them with a clear label
        df["Malware Indicators"] = df["Malware Indicators"].fillna("None")
        df["Alerts/Warnings"] = df["Alerts/Warnings"].fillna("No Alert")
        df["IDS/IPS Alerts"] = df["IDS/IPS Alerts"].fillna("No Alert")
        df["Firewall Logs"] = df["Firewall Logs"].fillna("No Log")
        df["Proxy Information"] = df["Proxy Information"].fillna("-")

        # Regex: extract browser / OS / city / state into new columns
        df["Browser"] = df["Device Information"].apply(detect_browser)
        df["OS"] = df["Device Information"].apply(detect_os)
        location = df["Geo-location Data"].str.extract(r"^(?P<City>[^,]+),\s*(?P<State>.+)$")
        df["City"] = location["City"]
        df["State"] = location["State"]

        # NumPy: our own simple risk score (0-100) for every record
        df["Risk Score"] = self._risk_score(df)
        return df

    @staticmethod
    def _risk_score(df):
        """
        Combine several columns into one risk score with NumPy.
        - Severity: Low=1, Medium=2, High=3        (weight 40%)
        - Anomaly score 0-100                        (weight 40%)
        - Was the attack Ignored? (not blocked)     (weight 20%)
        """
        severity_map = {"Low": 1, "Medium": 2, "High": 3}
        severity = df["Severity Level"].map(severity_map).to_numpy(dtype=float)
        anomaly = df["Anomaly Scores"].to_numpy(dtype=float)
        ignored = np.where(df["Action Taken"] == "Ignored", 1.0, 0.0)

        score = (severity / 3) * 40 + (anomaly / 100) * 40 + ignored * 20
        return np.round(score, 1)

    # ------------------------------------------------------------ options
    def unique_values(self, column):
        """Sorted unique values of a column, used for combobox choices."""
        return sorted(self.df[column].dropna().unique().tolist())

    # ------------------------------------------------------------- filter
    def apply_filters(self, attack_type="All", severity="All", protocol="All",
                      action="All", year="All", ip_text="", min_risk=0):
        """Filter the data with Pandas boolean masks and store the result."""
        df = self.df
        mask = pd.Series(True, index=df.index)

        if attack_type != "All":
            mask &= df["Attack Type"] == attack_type
        if severity != "All":
            mask &= df["Severity Level"] == severity
        if protocol != "All":
            mask &= df["Protocol"] == protocol
        if action != "All":
            mask &= df["Action Taken"] == action
        if year != "All":
            mask &= df["Year"] == int(year)
        if min_risk:
            mask &= df["Risk Score"] >= float(min_risk)

        ip_text = ip_text.strip()
        if ip_text:
            # Matches source OR destination IP that starts with the typed text
            mask &= (df["Source IP Address"].str.startswith(ip_text)
                     | df["Destination IP Address"].str.startswith(ip_text))

        self.filtered = df[mask]
        return self.filtered

    # ---------------------------------------------------------- statistics
    def summary(self, data=None):
        """Key numbers for the dashboard (NumPy + Pandas)."""
        data = self.df if data is None else data
        if data.empty:
            return None
        anomaly = data["Anomaly Scores"].to_numpy()
        return {
            "total": len(data),
            "date_range": f"{data['Timestamp'].min():%Y-%m-%d}  ->  {data['Timestamp'].max():%Y-%m-%d}",
            "mean_anomaly": np.mean(anomaly),
            "median_anomaly": np.median(anomaly),
            "std_anomaly": np.std(anomaly),
            "p90_anomaly": np.percentile(anomaly, 90),
            "high_pct": (data["Severity Level"] == "High").mean() * 100,
            "blocked_pct": (data["Action Taken"] == "Blocked").mean() * 100,
            "ignored_pct": (data["Action Taken"] == "Ignored").mean() * 100,
            "mean_risk": data["Risk Score"].mean(),
            "most_common_attack": data["Attack Type"].mode()[0],
            "most_targeted_port": int(data["Destination Port"].mode()[0]),
            "unique_sources": data["Source IP Address"].nunique(),
        }

    def crosstab(self, row, col, data=None):
        """Count table of two columns, e.g. Attack Type x Severity."""
        data = self.df if data is None else data
        return pd.crosstab(data[row], data[col])

    def top_risky(self, n=10, data=None):
        """The n records with the highest risk score."""
        data = self.df if data is None else data
        return data.nlargest(n, "Risk Score")

    def lookup_ip(self, ip):
        """All records where this IP appears as source or destination."""
        df = self.df
        return df[(df["Source IP Address"] == ip) | (df["Destination IP Address"] == ip)]

    # -------------------------------------------------------------- export
    def export_to_excel(self, path, data=None):
        """
        Write a multi-sheet Excel report (File I/O & Excel topic):
          1) Filtered Records  2) Summary  3) Attack x Severity  4) Monthly Trend
        """
        data = self.filtered if data is None else data
        export_cols = ["Timestamp", "Source IP Address", "Destination IP Address",
                       "Protocol", "Attack Type", "Severity Level", "Action Taken",
                       "Anomaly Scores", "Risk Score", "Browser", "OS", "City",
                       "State", "Network Segment"]

        stats = self.summary(data) or {}
        summary_df = pd.DataFrame(
            [(k.replace("_", " ").title(), round(v, 2) if isinstance(v, float) else v)
             for k, v in stats.items()],
            columns=["Metric", "Value"])

        monthly = (data.groupby(["Month", "Attack Type"]).size()
                   .unstack(fill_value=0).reset_index())

        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            data[export_cols].to_excel(writer, sheet_name="Filtered Records", index=False)
            summary_df.to_excel(writer, sheet_name="Summary", index=False)
            self.crosstab("Attack Type", "Severity Level", data).to_excel(
                writer, sheet_name="Attack x Severity")
            monthly.to_excel(writer, sheet_name="Monthly Trend", index=False)

            # make columns a bit wider so the file is readable when opened
            for sheet in writer.sheets.values():
                for column_cells in sheet.columns:
                    sheet.column_dimensions[column_cells[0].column_letter].width = 18
        return path

    def export_to_csv(self, path, data=None):
        data = self.filtered if data is None else data
        data.to_csv(path, index=False)
        return path
