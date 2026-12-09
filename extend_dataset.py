"""
extend_dataset.py
-----------------
Step 2 of data preparation (NumPy + Pandas + File I/O).

The Kaggle dataset is SYNTHETIC (generated data) and ends on 2023-10-11.
To compare it with real statistics up to 2025, this script continues it
synthetically until 2025-12-31 using the SAME statistical behaviour:

  * same number of records per day (average rate of the original sample)
  * same category proportions (attack type, severity, protocol, action ...)
    -> achieved by re-sampling existing rows (bootstrap sampling)
  * new random timestamps, IP addresses and ports for every new row

Every row gets a "Data Source" column so the original and the generated
rows can always be told apart:
    "Kaggle (original)"  or  "Synthetic extension"

Input : data/cyber_attacks_10k.csv          (created by prepare_data.py)
Output: data/cyber_attacks_2020_2025.csv    (used by the application)

Usage:  python extend_dataset.py
"""

import os
import numpy as np
import pandas as pd

SOURCE_FILE = os.path.join("data", "cyber_attacks_10k.csv")
TARGET_FILE = os.path.join("data", "cyber_attacks_2020_2025.csv")
END_DATE = pd.Timestamp("2025-12-31 23:59:59")
SEED = 2025


def random_ips(rng, n):
    """Create n random IPv4 addresses as strings (each part 1-254)."""
    parts = rng.integers(1, 255, size=(n, 4))
    return [".".join(map(str, row)) for row in parts]


def main():
    rng = np.random.default_rng(SEED)
    original = pd.read_csv(SOURCE_FILE)
    original["Timestamp"] = pd.to_datetime(original["Timestamp"])

    start, last = original["Timestamp"].min(), original["Timestamp"].max()
    days_original = (last - start).days
    rate_per_day = len(original) / days_original

    new_start = last + pd.Timedelta(seconds=1)
    days_new = (END_DATE - new_start).days
    n_new = int(round(rate_per_day * days_new))
    print(f"Original: {len(original)} rows, {days_original} days, {rate_per_day:.2f} rows/day")
    print(f"Generating {n_new} rows from {new_start:%Y-%m-%d} to {END_DATE:%Y-%m-%d}")

    # 1) bootstrap: pick existing rows at random -> keeps all proportions
    new_rows = original.sample(n=n_new, replace=True, random_state=SEED).reset_index(drop=True)

    # 2) new uniformly distributed timestamps inside the new period
    total_seconds = int((END_DATE - new_start).total_seconds())
    offsets = np.sort(rng.integers(0, total_seconds, size=n_new))
    new_rows["Timestamp"] = new_start + pd.to_timedelta(offsets, unit="s")

    # 3) new random network values so rows are not exact copies
    new_rows["Source IP Address"] = random_ips(rng, n_new)
    new_rows["Destination IP Address"] = random_ips(rng, n_new)
    new_rows["Source Port"] = rng.integers(1024, 65536, size=n_new)
    new_rows["Destination Port"] = rng.integers(1024, 65536, size=n_new)
    new_rows["Packet Length"] = rng.integers(64, 1501, size=n_new)
    new_rows["Anomaly Scores"] = np.round(rng.uniform(0, 100, size=n_new), 2)

    original["Data Source"] = "Kaggle (original)"
    new_rows["Data Source"] = "Synthetic extension"

    combined = pd.concat([original, new_rows], ignore_index=True).sort_values("Timestamp")
    combined["Timestamp"] = combined["Timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    combined.to_csv(TARGET_FILE, index=False)

    # quick check: proportions should be almost identical
    check = pd.concat([original["Attack Type"].value_counts(normalize=True).rename("original"),
                       new_rows["Attack Type"].value_counts(normalize=True).rename("extension")], axis=1)
    print((check * 100).round(1))
    print(f"Saved {len(combined)} rows to {TARGET_FILE}")


if __name__ == "__main__":
    main()
