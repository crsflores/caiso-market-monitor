"""Print the first-look numbers from the hourly tables in processed/.

Run after src/build_hourly.py. "Midday" is 8 a.m. to 4 p.m. (hours ending
9 to 16) and "evening" is 5 to 10 p.m. (hours ending 18 to 22).
"""
import pandas as pd

np15 = pd.read_csv("processed/hourly_NP15.csv")
sp15 = pd.read_csv("processed/hourly_SP15.csv")

for hub, df in [("NP15", np15), ("SP15", sp15)]:
    midday = df["hour_ending"].between(9, 16)
    evening = df["hour_ending"].between(18, 22)
    negative = df["da_price"] < 0
    worst = df.loc[df["rt_price"].idxmax()]
    print(hub, len(df), "hours")
    print("  day-ahead average", round(df["da_price"].mean(), 2))
    print("  real-time average", round(df["rt_price"].mean(), 2))
    print("  day-ahead midday average", round(df.loc[midday, "da_price"].mean(), 2))
    print("  day-ahead evening average", round(df.loc[evening, "da_price"].mean(), 2))
    print("  day-ahead hours below zero", negative.sum(), "of which midday", (negative & midday).sum())
    print("  highest real-time hour", round(worst["rt_price"], 2), "on", worst["date"])

only_sp15 = (sp15["da_price"] < 0) & (np15["da_price"] >= 0)
early = sp15["date"] < "2026-07-01"
print("SP15 negative while NP15 was not:", only_sp15.sum(), "hours,",
      (only_sp15 & early).sum(), "in May and June")
