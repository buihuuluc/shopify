import pandas as pd

from dict_mapping_columns import country_code_map


def unify_country(df):
    """Merge shipping_country and shipping_country_code into one column."""
    names_from_code = df["shipping_country_code"].map(country_code_map)
    df["shipping_country"] = df["shipping_country"].fillna(names_from_code)
    return df.drop(columns=["shipping_country_code"])


# Next steps will be added here, one function per cleaning step:
# def standardize_dates(df): ...
# def standardize_product_names(df): ...
# def remove_invalid_orders(df): ...
def parse_mixed_dates(col):
    """Convert a text column with three date formats into one datetime column."""
    has_slash = col.str.contains("/", na=False)
    has_t = col.str.contains("T", na=False)
    # notna(): empty cells (e.g. cancelled_at of paid orders) stay out of this group
    only_space = col.notna() & ~has_slash & ~has_t

    parsed = pd.Series(pd.NaT, index=col.index, dtype="datetime64[ns]")
    # Fill only the rows of the slash group, using the day-first format
    parsed[has_slash] = pd.to_datetime(col[has_slash], format="%d/%m/%Y %H:%M")
    # Group: "2025-06-03 14:22:10"  (year-month-day, space, no timezone)
    parsed[only_space] = pd.to_datetime(col[only_space], format="%Y-%m-%d %H:%M:%S")
    # Group: "2026-05-03T14:22:10+00:00"  (letter T and a timezone)
    parsed[has_t] = pd.to_datetime(col[has_t], format="%Y-%m-%dT%H:%M:%S%z").dt.tz_localize(None)

    return parsed

def standardize_dates(df):
    """Turn created_at and cancelled_at into real datetime columns."""
    for column in ["created_at", "cancelled_at"]:
        df[column] = parse_mixed_dates(df[column])
        # print("standardize_dates ran:", df["cancelled_at"].dtype)
    return df

def standardize_financial_status(df):
    """Strip spaces and lowercase financial_status so every value is consistent."""
    df["financial_status"] = df["financial_status"].str.strip().str.lower()
    return df


def standardize_product_names(df):
    """Rename 'Hyaluronic Acid Serum' to 'Hyaluronic Serum' in the product column."""
    df["lineitem_name"] = df["lineitem_name"].str.strip().replace(
        {"Hyaluronic Acid Serum": "Hyaluronic Serum"}
    )
    return df

INVALID_STATUSES = ["refunded", "voided"]


def remove_invalid_orders(df):
    """Drop duplicate rows, refunded/voided orders, and internal STAFF orders."""
    start = len(df)

    # Step 1: fully identical rows (done first so the duplicate count is clean)
    df = df.drop_duplicates()
    after_duplicates = len(df)

    # Step 2: refunded and voided orders
    df = df[~df["financial_status"].isin(INVALID_STATUSES)]
    after_status = len(df)

    # Step 3: internal staff orders (empty discount_code stays: NaN != "STAFF")
    df = df[df["discount_code"] != "STAFF"]
    after_staff = len(df)

    # PRINT out number of Duplicates remove, Refunded/voided removed, Duplicated by Staff removed
    # print(f"Duplicates removed: {start - after_duplicates}")
    # print(f"Refunded/voided removed: {after_duplicates - after_status}")
    # print(f"STAFF removed: {after_status - after_staff}")
    return df.reset_index(drop=True)

def clean_orders(raw, save=True, output_path="data/clean.csv"):
    """Run all cleaning steps in order and return the cleaned table."""
    df = raw.copy()  # never modify the raw table in place
    df = unify_country(df)
    df = standardize_dates(df)
    df = standardize_financial_status(df)
    df = standardize_product_names(df)
    df = remove_invalid_orders(df)
    
    if save:
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return df


if __name__ == "__main__":
    clean_orders(pd.read_csv("data/raw.csv"))