from pathlib import Path

import pandas as pd

from dict_mapping_columns import column_mapping

DATA_DIR = Path("data")
files = sorted(DATA_DIR.glob("orders_export_*.csv"))

raw = pd.read_csv(DATA_DIR / "raw.csv", encoding="utf-8-sig")


def load_original(file):
    """Read one original export and apply the same column renaming."""
    df = pd.read_csv(file)
    df.columns = df.columns.str.strip().map(
        lambda col: column_mapping.get(col, col)
    )
    return df


def report(label, passed):
    """Print a PASS/FAIL line for one check."""
    print(f"[{'PASS' if passed else 'FAIL'}] {label}")


originals = [load_original(f) for f in files]

# ---- Check 1: total row count ----
original_rows = sum(len(df) for df in originals)
report(f"Row count: originals={original_rows}, raw={len(raw)}",
       original_rows == len(raw))

# ---- Check 2: total revenue (price x quantity) ----
original_revenue = sum(
    (df["lineitem_price"] * df["lineitem_quantity"]).sum() for df in originals
)
raw_revenue = (raw["lineitem_price"] * raw["lineitem_quantity"]).sum()
report(f"Revenue: originals={original_revenue}, raw={raw_revenue}",
       original_revenue == raw_revenue)

# ---- Check 3: row-by-row comparison, file by file ----
start = 0
for file, original in zip(files, originals):
    end = start + len(original)
    # Take the slice of raw that should come from this file
    raw_slice = raw.iloc[start:end][original.columns].reset_index(drop=True)
    try:
        pd.testing.assert_frame_equal(original, raw_slice, check_dtype=False)
        report(f"Values match: {file.name}", True)
    except AssertionError as error:
        report(f"Values match: {file.name}", False)
        print(error)
    start = end

# ---- Check 4: column mapping, original name -> standard name ----
for file in files:
    original_columns = pd.read_csv(file, nrows=0).columns.tolist()
    print(f"\n{file.name}")
    for col in original_columns:
        print(f"  {col!r:28} -> {column_mapping.get(col.strip(), col)!r}")