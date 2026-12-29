import gridstatus
iso = gridstatus.CAISO()
df = iso.get_oasis_dataset("lmp_day_ahead_hourly",start="2026-05-01",params={"node": "TH_NP15_GEN-APND, TH_SP15_GEN-APND"},raw_data=False,)
print(df.head())
print(df.shape)
df.to_csv("raw/test_da_lmp.csv", index=False)
