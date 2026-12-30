"""Build the four tables that the dashboard tools load.

Run from the project folder, after src/build_hourly.py:
python src/build_dashboard_tables.py

Writes to processed/dashboard/:
prices.csv  one row per hub and hour, with every price
dates.csv   one row per day, with its month, weekday and any big event
hours.csv   one row per hour of the day, with a label and a time-of-day group
hubs.csv    one row per hub, with its region

prices.csv links to the other three on date, hour and hub.
All prices are in $/MWh.
"""
import os

import pandas as pd

HUBS = {"NP15": "Northern California", "SP15": "Southern California"}
EVENTS = {
    "2026-08-26": "SP15 real-time price spike",
    "2026-10-05": "Highest day-ahead price",
    "2026-11-20": "Widest north-south gap",
}
OUT = "processed/dashboard"


def build_prices():
    tables = []
    for hub in HUBS:
        df = pd.read_csv(f"processed/hourly_{hub}.csv")
        df.insert(0, "hub", hub)
        tables.append(df)
    prices = pd.concat(tables, ignore_index=True)
    # Hour ending 25 is the second 1 a.m. hour on November 1, when the clocks
    # changed. "hour" counts it with the other 1 a.m. hours, as in
    # analyze_prices.py. "hour_ending" keeps CAISO's own number.
    prices["hour"] = prices["hour_ending"].replace(25, 2)
    return prices[["hub", "date", "hour", "hour_ending", "da_price", "rt_price",
                   "da_congestion", "rt_congestion"]]


def build_dates(prices):
    days = pd.to_datetime(pd.Series(sorted(prices["date"].unique())))
    text = days.dt.strftime("%Y-%m-%d")
    return pd.DataFrame({
        "date": text,
        "month_number": days.dt.month,
        "month": days.dt.strftime("%b"),
        "weekday_number": days.dt.dayofweek + 1,  # Monday is 1
        "weekday": days.dt.strftime("%a"),
        "event": text.map(EVENTS).fillna(""),
    })


def clock(hour):
    """24-hour number to a label: 0 is 12 AM and 13 is 1 PM."""
    return f"{hour % 12 or 12} {'AM' if hour % 24 < 12 else 'PM'}"


def time_of_day(hour):
    # the same groups as analyze_prices.py
    if 9 <= hour <= 16:
        return "Midday"
    if 18 <= hour <= 22:
        return "Evening"
    return "Other"


def build_hours():
    hours = range(1, 25)
    return pd.DataFrame({
        "hour": hours,
        "hour_label": [f"{clock(h - 1)} to {clock(h)}" for h in hours],
        "time_of_day": [time_of_day(h) for h in hours],
    })


def build_hubs():
    return pd.DataFrame({"hub": list(HUBS), "region": list(HUBS.values())})


def check(prices, dates, hours, hubs):
    """Stop if a row would be dropped or counted twice when tables are linked."""
    if prices.duplicated(["hub", "date", "hour_ending"]).any():
        raise SystemExit("prices has two rows for the same hub and hour")
    if prices.isna().any().any():
        raise SystemExit("prices has a blank value")
    for name, table, key in [("dates", dates, "date"), ("hours", hours, "hour"),
                             ("hubs", hubs, "hub")]:
        if table[key].duplicated().any():
            raise SystemExit(f"{name} repeats a {key}")
        if not prices[key].isin(table[key]).all():
            raise SystemExit(f"prices has a {key} that is missing from {name}")


if __name__ == "__main__":
    prices = build_prices()
    dates, hours, hubs = build_dates(prices), build_hours(), build_hubs()
    check(prices, dates, hours, hubs)
    os.makedirs(OUT, exist_ok=True)
    for name, table in [("prices", prices), ("dates", dates), ("hours", hours), ("hubs", hubs)]:
        table.to_csv(f"{OUT}/{name}.csv", index=False)
        print(f"{name}.csv: {len(table):,} rows")
