"""Compare the three biggest price events with the rest of their month.

Run from the project folder, after src/pull_drivers.py and src/build_hourly.py:
python src/check_events.py
Writes processed/event_evidence.csv. A rank of 1 means the highest day of the month.

This shows what was unusual on each day. It does not prove what caused the price.
Demand is only compared in the evening: around midday CAISO's actual figure runs
thousands of MW above the forecast on most days, so the two may not count the
same things.
"""
import pandas as pd

CALIFORNIA = "CA ISO-TAC"
SOUTH = ["SP15", "ZP26"]  # Southern California and the southern Central Valley
MIDWAY_VINCENT = "30060_MIDWAY  _500_24156_VINCENT _500_BR_2 _3"
DOS_AMIGOS = "38615_DS AMIGO_230_30790_PANOCHE _230_BR_1 _1"


def load_raw(name, month):
    return pd.read_csv(f"raw/{name}_{month}.csv")


def demand(name, month):
    df = load_raw(name, month)
    df = df[df["TAC_AREA_NAME"] == CALIFORNIA]
    return df.set_index(["OPR_DT", "OPR_HR"])["MW"]


def renewables(month, kind=None, areas=SOUTH + ["NP15"], hours=range(1, 26)):
    """Average day-ahead forecast of solar and wind, in MW, for each day."""
    df = load_raw("renewables_forecast", month)
    df = df[df["TRADING_HUB"].isin(areas) & df["OPR_HR"].isin(hours)]
    if kind:
        df = df[df["RENEWABLE_TYPE"] == kind]
    return df.groupby(["OPR_DT", "OPR_HR"])["MW"].sum().groupby("OPR_DT").mean()


def evidence(day, hour):
    """Compare one day with its month. hour is the hour ending of the event."""
    month = day[:7]
    actual, forecast = demand("load", month), demand("load_forecast", month)
    gas = load_raw("gas", month).groupby(["FUEL_REGION_ID", "OPR_DT"])["PRC"].mean()
    evening = actual[actual.index.get_level_values("OPR_HR").isin(range(17, 23))]
    measures = {
        "highest evening demand, MW": evening.groupby("OPR_DT").max(),
        "gas price, south, $/MMBtu": gas["FRSCE1"],
        "gas price, north, $/MMBtu": gas["FRPGE1"],
        "wind forecast, all hours, MW": renewables(month, "Wind"),
        "solar forecast, all hours, MW": renewables(month, "Solar"),
        "south solar and wind forecast, midday, MW":
            renewables(month, areas=SOUTH, hours=range(9, 17)),
    }
    if hour >= 17:
        miss = (actual - forecast).xs(hour, level="OPR_HR")
        measures[f"demand above forecast, hour ending {hour}, MW"] = miss
    rows = [{"day": day, "measure": name, "on_the_day": values[day],
             "month_median": values.median(),
             "rank": int(values.rank(ascending=False)[day]), "days": len(values)}
            for name, values in measures.items()]
    return pd.DataFrame(rows).round(2)


def limit_cost(path, line):
    """Average cost of one line's limit in each hour. Zero means not reached."""
    df = pd.read_csv(path)
    df = df[df["NOMOGRAM_ID"] == line]
    steps = 12 if "limits_rt" in path else 1  # real-time has 12 steps an hour
    return df["PRC"].abs().groupby(df["OPR_HR"]).sum().div(steps).round(0).to_dict()


if __name__ == "__main__":
    table = pd.concat([evidence("2026-08-26", 22), evidence("2026-10-05", 19),
                       evidence("2026-11-20", 9)], ignore_index=True)
    table.to_csv("processed/event_evidence.csv", index=False)
    print(table.to_string(index=False))

    for day in ["2026-07-24", "2026-08-26"]:
        print(f"\nReal-time limit cost by hour, Midway to Vincent, {day}")
        print(limit_cost(f"raw/limits_rt_{day}.csv", MIDWAY_VINCENT))

    # how the hub gap differs in hours when the Dos Amigos limit was reached
    limits = load_raw("limits_da", "2026-11")
    reached = limits[limits["NOMOGRAM_ID"] == DOS_AMIGOS]
    reached = set(zip(reached["OPR_DT"], reached["OPR_HR"]))
    north, south = (pd.read_csv(f"processed/hourly_{hub}.csv") for hub in ["NP15", "SP15"])
    gap = north["da_price"] - south["da_price"]
    november = north["date"].str.startswith("2026-11")
    hit = pd.Series([key in reached for key in zip(north["date"], north["hour_ending"])])
    print("\nNovember, Dos Amigos to Panoche limit, day-ahead")
    print("  reached:", (hit & november).sum(), "hours, average gap",
          round(gap[hit & november].mean(), 2))
    print("  not reached:", (~hit & november).sum(), "hours, average gap",
          round(gap[~hit & november].mean(), 2))
