"""
forecast.py
-----------
Simple machine-learning forecast with scikit-learn (Linear Regression).

For every yearly series (AI adoption, cybercrime news share, HHS hacking
breaches, FBI IC3 complaints and losses ...) a straight trend line is learned
from the years 2020-2025 and extended to 2026, 2027 and 2028.

    value = a * year + b        (a = trend per year, b = intercept)

This is a very simple model: it assumes the trend of 2020-2025 continues.
It only has 6 training points, so the results are rough estimates.

Run alone (e.g. in Google Colab, together with the data/ folder):
    python forecast.py
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

TRAIN_YEARS = list(range(2020, 2026))
FUTURE_YEARS = [2026, 2027, 2028]
PERCENT_SERIES = ["AI Adoption %", "HHS Hacking Share %", "News Cybercrime Share %", "AI in Cyber News %"]


def forecast_series(years, values, future_years=FUTURE_YEARS):
    """Fit a LinearRegression on (year -> value) and predict the future years."""
    X = np.array(years).reshape(-1, 1)          # scikit-learn wants a 2-D input
    y = np.array(values, dtype=float)
    model = LinearRegression()
    model.fit(X, y)
    future = model.predict(np.array(future_years).reshape(-1, 1))
    r2 = r2_score(y, model.predict(X))          # how well the line fits the past (1 = perfect)
    return future, model.coef_[0], r2


def forecast_table(yearly_table, columns):
    """Predictions for 2026-2028 for each column of the yearly table."""
    rows, info = {}, []
    for col in columns:
        data = yearly_table.loc[TRAIN_YEARS, col].dropna()
        future, slope, r2 = forecast_series(data.index, data.values)
        if col in PERCENT_SERIES:
            future = np.clip(future, 0, 100)    # a percentage cannot go above 100
        rows[col] = np.round(future, 1)
        info.append({"Series": col, "Trend per year": round(slope, 2), "R2 (fit 2020-2025)": round(r2, 2)})
    predictions = pd.DataFrame(rows, index=pd.Index(FUTURE_YEARS, name="Year"))
    return predictions, pd.DataFrame(info).set_index("Series")


if __name__ == "__main__":
    from data_manager import DataManager
    from comparison import Comparison
    comp = Comparison(DataManager("data/hhs_breaches.csv"))
    preds, quality = comp.forecast()
    print("PREDICTIONS 2026-2028\n", preds.to_string(), "\n")
    print("MODEL QUALITY\n", quality.to_string())
