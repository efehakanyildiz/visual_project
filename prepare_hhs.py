"""
prepare_hhs.py
--------------
One-time data preparation script (File I/O + Pandas + Regex).

Source data: U.S. HHS Office for Civil Rights - Breach Portal
(https://ocrportal.hhs.gov/ocr/breach/breach_report.jsf). The portal offers a
main list and an "Archive" list as CSV. A complete copy (2009-2026) is also
published on Kaggle: "HHS Health Data Breaches 2009 to 2026" (CC0).

This script finds every HHS-style CSV file in data/raw/ (or the project folder), fixes broken
header names, joins the files, removes duplicates and saves one clean file:

    data/hhs_breaches.csv   (used by the application)

Usage:  python prepare_hhs.py
"""

import glob
import os

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_FILE = os.path.join(BASE_DIR, "data", "hhs_breaches.csv")
COLUMNS = ["Name of Covered Entity", "State", "Covered Entity Type", "Individuals Affected",
           "Breach Submission Date", "Type of Breach", "Location of Breached Information",
           "Business Associate Present", "Web Description"]


def find_hhs_files():
    """Every CSV in the project folder whose header looks like an HHS export."""
    files = []
    candidates = glob.glob(os.path.join(BASE_DIR, "*.csv")) + glob.glob(os.path.join(BASE_DIR, "data", "raw", "*.csv"))
    for path in candidates:
        with open(path, encoding="utf-8", errors="ignore") as f:
            header = f.readline()
        if "clean" in os.path.basename(path).lower():
            continue      # skip ready-made merged copies; we do the cleaning ourselves
        if "Type of Breach" in header and "Location of Breached Information" in header:
            files.append(path)
    return files


def main():
    files = find_hhs_files()
    if not files:
        print("No HHS CSV files found. Download them from the HHS Breach Portal first.")
        return

    frames = []
    for path in files:
        df = pd.read_csv(path, na_values=["\\N"])
        df.columns = [c.strip() for c in df.columns]
        # Some exports (e.g. the Kaggle copy) contain broken header names such as
        # "javax.faces.component.UIPanel@1ba75e8c". The HHS column order is fixed,
        # so broken names are replaced by position.
        if len(df.columns) == len(COLUMNS):
            df.columns = [good if (bad.startswith("javax") or bad.startswith("Unnamed")) else bad
                          for bad, good in zip(df.columns, COLUMNS)]
        df["Source File"] = os.path.basename(path)
        print(f"{os.path.basename(path)}: {len(df)} rows")
        frames.append(df)

    data = pd.concat(frames, ignore_index=True)
    keep = [c for c in COLUMNS if c in data.columns] + ["Source File"]
    data = data[keep]

    before = len(data)
    data = data.drop_duplicates(subset=["Name of Covered Entity", "Breach Submission Date",
                                        "Individuals Affected"])
    print(f"Removed {before - len(data)} duplicate rows")

    data["Breach Submission Date"] = pd.to_datetime(data["Breach Submission Date"], errors="coerce")
    data = data.dropna(subset=["Breach Submission Date"]).sort_values("Breach Submission Date")
    data["Breach Submission Date"] = data["Breach Submission Date"].dt.strftime("%Y-%m-%d")

    os.makedirs(os.path.dirname(TARGET_FILE), exist_ok=True)
    data.to_csv(TARGET_FILE, index=False)
    print(f"Saved {len(data)} breaches ({data['Breach Submission Date'].min()} -> "
          f"{data['Breach Submission Date'].max()}) to {TARGET_FILE}")


if __name__ == "__main__":
    main()
