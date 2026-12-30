import glob
import pandas as pd

for name, expected in [("da", 5809), ("rt", 23236)]:
    for hub in ["NP15", "SP15"]:
        files = glob.glob(f"raw/{name}_{hub}_*.csv")
        if not files:
            print(name, hub, "no files")
            continue
        df = pd.concat(pd.read_csv(f) for f in files)
        print(name, hub, len(files), "files,",
              df["Interval Start"].nunique(), "of", expected, "intervals")