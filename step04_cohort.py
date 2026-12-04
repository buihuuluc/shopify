import pandas as pd


def build_retention_table(df):
    """Build the cohort retention table from the cleaned orders."""
    f = pd.read_csv("data/clean.csv", encoding="utf-8-sig", parse_dates=["created_at"])

    # 1. Keep only rows that have an email
    before = len(df)
    df = df[df["email"].notna()].copy()
    print("Rows:", before, "->", len(df))

    # 2. Order month as a Period (2025-06, 2025-07, ...)
    df["order_month"] = df["created_at"].dt.to_period("M")

    # 3. Cohort month = the first month each customer ever ordered
    df["cohort_month"] = df.groupby("email")["order_month"].transform("min")

    # 4. Months since the first order (0 = the cohort month itself)
    df["period_index"] = (
        (df["order_month"].dt.year - df["cohort_month"].dt.year) * 12
        + (df["order_month"].dt.month - df["cohort_month"].dt.month)
    )

    # 5. Count UNIQUE customers per cohort and period
    cohort_counts = (
        df.groupby(["cohort_month", "period_index"])["email"]
        .nunique()
        .reset_index(name="customers")
    )

    # 6. Pivot: one row per cohort, one column per period
    cohort_table = cohort_counts.pivot(
        index="cohort_month", columns="period_index", values="customers"
    )

    # 7. Retention rate: divide each row by its period-0 size
    cohort_size = cohort_table[0]
    retention = cohort_table.divide(cohort_size, axis=0).round(3)
    return retention

if __name__ == "__main__":
    clean = pd.read_csv("data/clean.csv", encoding="utf-8-sig", parse_dates=["created_at"])
    retention = build_retention_table(clean)
    print(retention.head(6))