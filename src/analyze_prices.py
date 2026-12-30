"""Analyze the hourly price tables in processed/.

Run from the project folder, after src/build_hourly.py:
python src/analyze_prices.py

Step 1: average day-ahead price by hub, month and hour of day.
Writes processed/monthly_hourly_average.csv.

Step 2: hours below zero and spike hours by hub and month, for the day-ahead
price and the hourly average real-time price.
Writes processed/unusual_hours.csv.

Step 3: the spread, which is the NP15 price minus the SP15 price. Above zero
means the north costs more. "Midday" is 8 a.m. to 4 p.m. (hours ending 9 to
16) and "evening" is 5 to 10 p.m. (hours ending 18 to 22).
Writes processed/spread_by_month.csv and processed/spread_by_day.csv.

Step 4: the real-time gap, which is the real-time price minus the day-ahead
price. Above zero means waiting until the day cost more. "Typical size" is the
average gap ignoring its direction, so highs and lows do not cancel out.
Writes processed/realtime_gap_by_month.csv and processed/realtime_gap_by_day.csv.

All prices are in $/MWh.
"""
import pandas as pd

HUBS = ["NP15", "SP15"]
SPIKE = 100  # an hour is a spike when its price is above this


def load_hub(hub):
    df = pd.read_csv(f"processed/hourly_{hub}.csv")
    df["hub"] = hub
    df["month"] = df["date"].str[:7]
    # Hour ending 25 is the second 1 a.m. hour on November 1, when the clocks
    # changed. Count it with the other 1 a.m. hours (hour ending 2).
    df["hour_ending"] = df["hour_ending"].replace(25, 2)
    return df


def monthly_hourly_average(prices):
    """One row per hub and hour of day, one column per month."""
    return prices.pivot_table(index=["hub", "hour_ending"], columns="month",
                              values="da_price", aggfunc="mean").round(2)


def unusual_hours(prices):
    """One row per hub and month, counting hours below zero and spikes."""
    flags = pd.DataFrame({
        "hub": prices["hub"],
        "month": prices["month"],
        "hours": 1,
        "da_below_zero": prices["da_price"] < 0,
        "rt_below_zero": prices["rt_price"] < 0,
        "da_spikes": prices["da_price"] > SPIKE,
        "rt_spikes": prices["rt_price"] > SPIKE,
    })
    return flags.groupby(["hub", "month"]).sum()


def hourly_spread(prices):
    """One row per hour with NP15 minus SP15 for each price column."""
    # match on hour_start, which is different for the two 1 a.m. hours on November 1
    columns = ["da_price", "rt_price", "da_congestion"]
    by_hub = {hub: prices[prices["hub"] == hub].set_index("hour_start") for hub in HUBS}
    north, south = by_hub["NP15"], by_hub["SP15"]
    if not north.index.equals(south.index):
        raise SystemExit("The two hubs do not cover the same hours")
    spread = north[columns] - south[columns]
    return spread.join(north[["date", "month", "hour_ending"]])


def spread_by_month(spread):
    """Average spread per month, by time of day, and its congestion part."""
    midday = spread["hour_ending"].between(9, 16)
    evening = spread["hour_ending"].between(18, 22)
    price = spread["da_price"]
    table = pd.DataFrame({
        "month": spread["month"],
        "da_all_hours": price,
        "da_midday": price.where(midday),
        "da_evening": price.where(evening),
        "da_other_hours": price.where(~midday & ~evening),
        "da_congestion": spread["da_congestion"],
        "rt_all_hours": spread["rt_price"],
    })
    return table.groupby("month").mean().round(2)


def spread_by_day(spread):
    columns = {"da_price": "da_spread", "da_congestion": "da_congestion_spread",
               "rt_price": "rt_spread"}
    return spread.groupby("date")[list(columns)].mean().rename(columns=columns).round(2)


def realtime_gap_by_month(prices):
    gap = prices["rt_price"] - prices["da_price"]
    table = pd.DataFrame({
        "hub": prices["hub"],
        "month": prices["month"],
        "average_gap": gap,
        "typical_size": gap.abs(),
        "share_of_hours_rt_higher": gap > 0,
    })
    return table.groupby(["hub", "month"]).mean().round(2)


def realtime_gap_by_day(prices):
    gap = prices["rt_price"] - prices["da_price"]
    table = prices[["hub", "date"]].assign(average_gap=gap, largest_hourly_gap=gap)
    return table.groupby(["hub", "date"]).agg(
        {"average_gap": "mean", "largest_hourly_gap": "max"}).round(2)


if __name__ == "__main__":
    prices = pd.concat([load_hub(hub) for hub in HUBS], ignore_index=True)

    table = monthly_hourly_average(prices)
    table.to_csv("processed/monthly_hourly_average.csv")
    for hub in HUBS:
        print(f"\n{hub} average day-ahead price, $/MWh")
        print(table.loc[hub].round(0).astype(int).to_string())

    counts = unusual_hours(prices)
    counts.to_csv("processed/unusual_hours.csv")
    print(f"\nHours below zero and hours above ${SPIKE}")
    print(counts.to_string())
    print(counts.groupby("hub").sum().to_string())

    spread = hourly_spread(prices)
    monthly = spread_by_month(spread)
    monthly.to_csv("processed/spread_by_month.csv")
    print("\nAverage spread (NP15 minus SP15), $/MWh")
    print(monthly.to_string())
    daily = spread_by_day(spread)
    daily.to_csv("processed/spread_by_day.csv")
    print("\nDays when the north cost most over the south")
    print(daily.nlargest(5, "da_spread").to_string())
    print("\nDays when the south cost most over the north")
    print(daily.nsmallest(5, "da_spread").to_string())

    gap_monthly = realtime_gap_by_month(prices)
    gap_monthly.to_csv("processed/realtime_gap_by_month.csv")
    print("\nReal-time minus day-ahead, $/MWh")
    print(gap_monthly.to_string())
    gap_daily = realtime_gap_by_day(prices)
    gap_daily.to_csv("processed/realtime_gap_by_day.csv")
    for hub in HUBS:
        print(f"\n{hub} days when real-time was furthest above and below day-ahead")
        print(gap_daily.loc[hub].nlargest(5, "average_gap").to_string())
        print(gap_daily.loc[hub].nsmallest(5, "average_gap").to_string())
