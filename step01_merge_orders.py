from pathlib import Path

import pandas as pd

from dict_mapping_columns import column_mapping


def merge_orders(data_dir="data", pattern="orders_export_*.csv",
                 output_path="data/raw.csv", save=True):
    """Read all Shopify export files, standardize column names, and merge them.

    Args:
        data_dir: Folder that contains the raw CSV exports.
        pattern: Filename pattern used to find the export files.
        output_path: Where the merged raw.csv will be written.
        save: If False, return the merged table without writing a file.

    Returns:
        A single DataFrame with all orders from every matched file.
    """
    files = sorted(Path(data_dir).glob(pattern))
    if not files:
        raise FileNotFoundError(f"No files matching {pattern} found in {data_dir}")

    frames = []
    for file in files:
        df = pd.read_csv(file)

        # Strip stray spaces, then rename columns to the shared standard names
        df.columns = df.columns.str.strip().map(
            lambda col: column_mapping.get(col, col)
        )

        # print(f"{file.name}: {len(df)} rows, {len(df.columns)} columns")
        frames.append(df)

    # Stack all files vertically; columns missing in a file become NaN
    merged = pd.concat(frames, ignore_index=True, sort=False)

    if save:
        merged.to_csv(output_path, index=False, encoding="utf-8-sig")

    # print(f"Merged {len(files)} files -> {len(merged)} rows, {len(merged.columns)} columns")
    return merged


# Allow running directly: python merge_orders.py
if __name__ == "__main__":
    merge_orders()