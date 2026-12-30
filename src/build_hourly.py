"""Build one hourly price table per hub from the files in raw/.

Run from the project folder: python src/build_hourly.py
Writes processed/hourly_NP15.csv and processed/hourly_SP15.csv.
All prices are in $/MWh.
"""
import glob
import os
import pandas as pd

HUBS = ["NP15", "SP15"]
# the price column has a different name in each market's files
PRICE_COLUMN = {"da": "MW", "rt": "PRC"}
# LMP is the total price, MCC is the congestion part of it
PARTS = {"LMP": "price", "MCC": "congestion"}
PRICES_PER_HOUR = {"da": 1, "rt": 4}


def load_market(market, hub):
    """Return one row per hour with the price and congestion for one market."""
    files = sorted(glob.glob(f"raw/{market}_{hub}_*.csv"))
    if not files:
        raise SystemExit(f"No raw/{market}_{hub}_*.csv files. Run src/pull_prices.py first.")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df = df[df["LMP_TYPE"].isin(PARTS)]

    # Group in UTC, where every hour is unique. In Pacific time, 1 a.m. happens
    # twice on November 1 and the two hours would be averaged together.
    start = pd.to_datetime(df["Interval Start"], utc=True)
    df = df.assign(hour=start.dt.floor("h"), part=df["LMP_TYPE"].map(PARTS))

    groups = df.groupby(["hour", "part"])[PRICE_COLUMN[market]]
    counts = groups.count()
    wrong = counts[counts != PRICES_PER_HOUR[market]]
    if not wrong.empty:
        raise SystemExit(f"{market} {hub}: wrong number of prices in some hours\n{wrong}")
    return groups.mean().unstack("part").add_prefix(f"{market}_")


def build_table(hub):
    table = load_market("da", hub).join(load_market("rt", hub), how="outer")

    # every hour from first to last should be there, with nothing blank
    every_hour = pd.date_range(table.index.min(), table.index.max(), freq="h")
    if len(table) != len(every_hour) or table.isna().any().any():
        raise SystemExit(f"{hub}: missing hours or blank prices")

    table.index = table.index.tz_convert("US/Pacific").rename("hour_start")
    table = table.reset_index()
    date = table["hour_start"].dt.date
    table.insert(1, "date", date)
    # CAISO numbers hours by when they end: hour 1 is midnight to 1 a.m.
    # The repeated 1 a.m. hour on November 1 is hour 25, as in CAISO's own files.
    hour_ending = table["hour_start"].dt.hour + 1
    repeated = pd.DataFrame({"date": date, "hour": hour_ending}).duplicated()
    table.insert(2, "hour_ending", hour_ending.mask(repeated, 25))
    columns = ["hour_start", "date", "hour_ending",
               "da_price", "rt_price", "da_congestion", "rt_congestion"]
    return table[columns].round(5)


if __name__ == "__main__":
    os.makedirs("processed", exist_ok=True)
    for hub in HUBS:
        table = build_table(hub)
        path = f"processed/hourly_{hub}.csv"
        table.to_csv(path, index=False)
        print("saved", path, len(table), "rows,",
              table["date"].min(), "to", table["date"].max())
