import gridstatus
import pandas as pd

iso = gridstatus.CAISO()
hubs = ["TH_NP15_GEN-APND", "TH_SP15_GEN-APND"]
df = pd.concat([
    iso.get_oasis_dataset("lmp_day_ahead_hourly", start="2026-05-01",
                          params={"node": hub}, raw_data=False)
    for hub in hubs
], ignore_index=True)

print(df.shape)
print(df["NODE"].value_counts())
df.to_csv("raw/test_da_lmp.csv", index=False)
