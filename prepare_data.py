"""
prepare_data.py
---------------
One-time helper script (File I/O + Pandas).

The original Kaggle dataset "Cyber Security Attacks" (cybersecurity_attacks.csv)
has 40,000 rows and is about 18 MB. To keep the project light and fast, this
script takes a random sample of 10,000 rows, drops the long "Payload Data"
column (random filler text) and saves the result to data/cyber_attacks_10k.csv.

The main application only needs the smaller file, so you do NOT have to run
this script to use the app. It is included to show how the data was prepared.

Usage:  python prepare_data.py
"""

import os
import pandas as pd

SOURCE_FILE = "cybersecurity_attacks.csv"
TARGET_FILE = os.path.join("data", "cyber_attacks_10k.csv")
SAMPLE_SIZE = 10_000


def main():
    if not os.path.exists(SOURCE_FILE):
        print(f"'{SOURCE_FILE}' not found. Put the original Kaggle CSV next to this script.")
        return

    df = pd.read_csv(SOURCE_FILE)
    print(f"Original data: {len(df)} rows, {len(df.columns)} columns")

    # random_state makes the sample reproducible (same rows every time)
    sample = df.sample(n=SAMPLE_SIZE, random_state=42)
    sample = sample.drop(columns=["Payload Data"])
    sample = sample.sort_values("Timestamp")

    os.makedirs("data", exist_ok=True)
    sample.to_csv(TARGET_FILE, index=False)
    print(f"Saved {len(sample)} rows to {TARGET_FILE}")


if __name__ == "__main__":
    main()
