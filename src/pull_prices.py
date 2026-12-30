import os
import gridstatus

iso = gridstatus.CAISO()
hubs = ["TH_NP15_GEN-APND", "TH_SP15_GEN-APND"]
datasets = {"da": "lmp_day_ahead_hourly", "rt": "lmp_real_time_15_min"}
# each end date is the next start date
edges = ["2026-05-01", "2026-06-01", "2026-07-01", "2026-08-01", "2026-09-01",
         "2026-10-01", "2026-11-01", "2026-12-01", "2026-12-29"]
os.makedirs("raw", exist_ok=True)

for name, dataset in datasets.items():
    for hub in hubs:
        for start, end in zip(edges, edges[1:]):
            path = f"raw/{name}_{hub[3:7]}_{start[:7]}.csv"
            if os.path.exists(path):
                continue
            try:
                df = iso.get_oasis_dataset(dataset, start=start, end=end,
                                           params={"node": hub}, raw_data=False)
                if df.empty:
                    print("NO DATA", path)
                    continue
                df.to_csv(path, index=False)
                print("saved", path, df["Interval Start"].nunique())
            except Exception as e:
                print("FAILED", path, e)