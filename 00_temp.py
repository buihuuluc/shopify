from pathlib import Path
import pandas as pd
from step03_clean_orders import unify_country

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

# raw = pd.read_csv("data/raw.csv", encoding="utf-8-sig")
# clean = raw.copy()          # tiny table: easy to read

files = sorted(Path('data').glob("orders*.csv"))


for f in files:
    df = pd.read_csv(f)
    df.columns = df.columns.str.strip()
    print(f"This file: {f.name} has ",df.columns.to_list())

