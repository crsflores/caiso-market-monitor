"""Download the data used to test what drove the three biggest events.

Run from the project folder: python src/pull_drivers.py
Saves files in raw/ and skips any already there. It covers the months with the
events (August, October, November) and July, for a similar spike on July 24.
"""
import os
import gridstatus

iso = gridstatus.CAISO()
MONTHS = [("2026-07-01", "2026-08-01"), ("2026-08-01", "2026-09-01"),
          ("2026-10-01", "2026-11-01"), ("2026-11-01", "2026-12-01")]
# file name, gridstatus dataset, settings
DATASETS = [
    ("load", "demand_forecast", {"market_run_id": "ACTUAL"}),
    ("load_forecast", "demand_forecast", {"market_run_id": "DAM"}),
    ("renewables", "renewables", {}),
    ("renewables_forecast", "renewables_forecast_dam", {}),
    # one gas price area in PG&E's territory and one in SCE's
    ("gas", "fuel_prices", {"fuel_region_id": "FRPGE1,FRSCE1"}),
    # power line limits that were reached, and what each one cost
    ("limits_da", "nomogram_branch_shadow_prices", {"market_run_id": "DAM"}),
]
# real-time limits come in 5-minute steps, so only pull the days we need
REAL_TIME_DAYS = [("2026-07-24", "2026-07-25"), ("2026-08-26", "2026-08-27"),
                  ("2026-11-20", "2026-11-21")]


def pull(path, dataset, start, end, params):
    if os.path.exists(path):
        return
    try:
        df = iso.get_oasis_dataset(dataset, start=start, end=end,
                                   params=params, raw_data=False)
        if df.empty:
            print("NO DATA", path)
            return
        df.to_csv(path, index=False)
        print("saved", path, len(df))
    except Exception as e:
        print("FAILED", path, e)


if __name__ == "__main__":
    os.makedirs("raw", exist_ok=True)
    for start, end in MONTHS:
        for name, dataset, params in DATASETS:
            pull(f"raw/{name}_{start[:7]}.csv", dataset, start, end, params)
    for start, end in REAL_TIME_DAYS:
        pull(f"raw/limits_rt_{start}.csv", "interval_nomogram_branch_shadow_prices",
             start, end, {})
