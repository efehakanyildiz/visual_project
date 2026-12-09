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


# =====================================================================
# MONTHLY FORECAST with a Random Forest (more data than the yearly model)
# =====================================================================
# Each month is predicted from the 12 months before it ("lag" features) and
# from the month of the year (to learn seasonal patterns). To predict several
# months ahead, every new prediction is fed back as input for the next month
# ("recursive forecasting").
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

N_LAGS = 12


def monthly_series(df, start="2010-01", end="2025-12"):
    """Number of HACKING breaches per month from the HHS data."""
    hacking = df[df["Is Cyber"]]
    counts = hacking.groupby(hacking["Breach Submission Date"].dt.to_period("M")).size()
    full = pd.period_range(start, end, freq="M")
    return counts.reindex(full, fill_value=0)


def make_features(values, months):
    """X = previous 12 values + month number, y = this month's value."""
    X, y = [], []
    for i in range(N_LAGS, len(values)):
        X.append(list(values[i - N_LAGS:i]) + [months[i]])
        y.append(values[i])
    return np.array(X), np.array(y)


def recursive_forecast(model, history, last_period, steps):
    history, preds, periods = list(history), [], []
    period = last_period
    for _ in range(steps):
        period = period + 1
        x = history[-N_LAGS:] + [period.month]
        value = float(model.predict([x])[0])
        preds.append(value)
        periods.append(period)
        history.append(value)
    return pd.Series(preds, index=pd.PeriodIndex(periods, freq="M"))


def monthly_forecast(df, end_year=2028):
    """Train on 2010-2025, forecast monthly up to end_year. Also test on 2025."""
    series = monthly_series(df)
    values, months = series.to_numpy(float), [p.month for p in series.index]

    # 1) honest test: train until 2024, predict the 12 months of 2025, compare
    cut = len(series) - 12
    X_tr, y_tr = make_features(values[:cut], months[:cut])
    test_model = RandomForestRegressor(n_estimators=300, random_state=42).fit(X_tr, y_tr)
    test_pred = recursive_forecast(test_model, values[:cut], series.index[cut - 1], 12)
    mae = mean_absolute_error(values[cut:], test_pred.to_numpy())

    # 2) final model on all data 2010-2025, forecast 2026 .. end_year
    X, y = make_features(values, months)
    model = RandomForestRegressor(n_estimators=300, random_state=42).fit(X, y)
    steps = (end_year - 2025) * 12
    future = recursive_forecast(model, values, series.index[-1], steps)

    # real 2026 months we already have (HHS adds reports with a delay, so these may be low)
    actual_2026 = monthly_series(df, "2026-01", "2026-09")
    return {"history": series, "forecast": future, "test_2025": test_pred, "mae_2025": mae,
            "actual_2026": actual_2026, "yearly": future.groupby(future.index.year).sum().round(0)}
