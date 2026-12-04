"""
generate_shopify_data.py
------------------------
Tao du lieu don hang Shopify GIA LAP cho project portfolio:
"Cohort & repeat-purchase analysis for a skincare brand".

Chay:  python generate_shopify_data.py
Ket qua: thu muc ./data/ gom 3 file CSV (cot hoi khac nhau, giong thuc te)
         + ANSWER_KEY.txt (dap an cho buoc lam sach - chi mo SAU KHI da tu lam).

Du lieu 100% gia lap, khong co thong tin that cua ai.
"""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

OUT_DIR = Path("data")
OUT_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 1. THAM SO
# ---------------------------------------------------------------------------
MONTHS = pd.period_range("2025-05", "2026-10", freq="M")  # 18 thang
END = pd.Timestamp("2026-10-31 23:59:59")
PROMO_MONTHS = {"2025-11": "BF25", "2026-03": "SPRING26"}  # 2 dot khuyen mai
PROMO_BOOST = {"2025-11": 2.2, "2026-03": 1.8}  # luong khach moi tang

# Ten san pham: (gia USD, do_hut_khach_moi, xac_suat_mua_lai_co_ban)
PRODUCTS = {
    "Gentle Cleanser": (18, 1.00, 0.52),
    "Hydrating Toner": (20, 0.55, 0.40),
    "Vitamin C Serum": (32, 0.95, 0.46),
    "Hyaluronic Serum": (28, 0.75, 0.44),
    "Daily Moisturizer": (30, 0.90, 0.50),
    "SPF 50 Sunscreen": (24, 0.85, 0.54),
    "Retinol Night Cream": (38, 0.60, 0.38),
    "Eye Cream": (26, 0.50, 0.30),
    "Clay Mask": (22, 0.65, 0.18),
    "Exfoliating Peel": (29, 0.45, 0.22),
    "Lip Balm": (8, 0.70, 0.14),
    "Travel Kit": (15, 0.60, 0.12),
}
NAMES = list(PRODUCTS)
PRICE = {n: PRODUCTS[n][0] for n in NAMES}
POP = np.array([PRODUCTS[n][1] for n in NAMES])
POP = POP / POP.sum()

# Khach khuyen mai thich mon re
CHEAP_BOOST = {"Lip Balm": 2.5, "Travel Kit": 3.0, "Clay Mask": 1.8}
POP_PROMO = np.array([POP[i] * CHEAP_BOOST.get(n, 1.0) for i, n in enumerate(NAMES)])
POP_PROMO = POP_PROMO / POP_PROMO.sum()

# Cac combo hay mua cung nhau
BUNDLES = [
    ["Gentle Cleanser", "Hydrating Toner", "Daily Moisturizer"],
    ["Vitamin C Serum", "SPF 50 Sunscreen"],
    ["Retinol Night Cream", "Daily Moisturizer"],
    ["Gentle Cleanser", "SPF 50 Sunscreen"],
    ["Hyaluronic Serum", "Daily Moisturizer"],
    ["Clay Mask", "Exfoliating Peel"],
]
REPLENISH = ["Gentle Cleanser", "Vitamin C Serum", "Hyaluronic Serum",
             "Daily Moisturizer", "SPF 50 Sunscreen"]

COUNTRIES = {  # ten day du -> (ma, ty le)
    "United States": ("US", 0.55), "United Kingdom": ("GB", 0.12),
    "Canada": ("CA", 0.08), "Australia": ("AU", 0.06), "Germany": ("DE", 0.05),
    "France": ("FR", 0.04), "Singapore": ("SG", 0.04), "Vietnam": ("VN", 0.03),
    "Japan": ("JP", 0.03),
}
CNAMES = list(COUNTRIES)
CPROBS = np.array([COUNTRIES[c][1] for c in CNAMES])
CPROBS = CPROBS / CPROBS.sum()
CODE_OF = {c: COUNTRIES[c][0] for c in CNAMES}


def hash_email(key: str) -> str:
    """Gia lap 'email da duoc hash' (SHA-256, lay 16 ky tu dau)."""
    return hashlib.sha256(f"customer-{key}@example.com".encode()).hexdigest()[:16]


def random_time_in_month(period: pd.Period) -> pd.Timestamp:
    start = period.start_time
    seconds = int((period.end_time - start).total_seconds())
    return start + pd.Timedelta(seconds=int(rng.integers(0, seconds)))


def build_basket(first_product=None, repeat=False):
    """Tra ve list san pham trong 1 don."""
    if first_product is not None:
        items = [first_product]
        # co the them 1 mon di kem (hay la mon trong combo)
        if rng.random() < 0.40:
            combos = [b for b in BUNDLES if first_product in b]
            if combos:
                b = combos[rng.integers(len(combos))]
                items += [p for p in b if p != first_product]
        elif rng.random() < 0.15:
            items.append(rng.choice(NAMES, p=POP))
        return list(dict.fromkeys(items))
    if repeat and rng.random() < 0.65:
        items = [rng.choice(REPLENISH)]
        if rng.random() < 0.30:
            items.append(rng.choice(NAMES, p=POP))
        return list(dict.fromkeys(items))
    if rng.random() < 0.35:
        return list(BUNDLES[rng.integers(len(BUNDLES))])
    n = int(rng.choice([1, 2, 3], p=[0.55, 0.35, 0.10]))
    return list(dict.fromkeys(rng.choice(NAMES, size=n, p=POP)))


# ---------------------------------------------------------------------------
# 2. SINH KHACH HANG VA DON HANG
# ---------------------------------------------------------------------------
base_new = np.linspace(355, 600, len(MONTHS))
orders = []  # moi phan tu = 1 don (dict)
customer_id = 0

for idx, period in enumerate(MONTHS):
    key = str(period)
    n_new = base_new[idx] * PROMO_BOOST.get(key, 1.0) * rng.uniform(0.92, 1.08)
    for _ in range(int(n_new)):
        customer_id += 1
        promo_cohort = key in PROMO_MONTHS
        country = rng.choice(CNAMES, p=CPROBS)
        first_dt = random_time_in_month(period)
        first_product = rng.choice(NAMES, p=POP_PROMO if promo_cohort else POP)

        # Xac suat mua lai phu thuoc san pham dau tien
        p_repeat = PRODUCTS[first_product][2] * (0.62 if promo_cohort else 1.0)

        email = hash_email(customer_id)
        dt = first_dt
        order_no = 1
        p = p_repeat
        while True:
            if order_no == 1:
                items = build_basket(first_product=first_product)
            else:
                items = build_basket(repeat=True)
            # ma giam gia
            code = ""
            m = dt.strftime("%Y-%m")
            if m in PROMO_MONTHS and rng.random() < (0.85 if order_no == 1 else 0.5):
                code = PROMO_MONTHS[m]
            elif order_no == 1 and rng.random() < 0.20:
                code = "WELCOME10"
            elif order_no > 1 and rng.random() < 0.10:
                code = "LOYAL5"
            orders.append(dict(dt=dt, email=email, country=country,
                               code=code, items=items, kind="customer"))
            # co mua tiep khong?
            if rng.random() > p:
                break
            gap_days = max(7.0, rng.gamma(shape=3.0, scale=19.0))
            dt = dt + pd.Timedelta(days=float(gap_days))
            if dt > END:
                break
            order_no += 1
            p *= 0.80

n_customer_orders = len(orders)

# Don khach vang lai (khong co email) ~ 4.5%
n_guest = int(n_customer_orders * 0.045)
for _ in range(n_guest):
    period = MONTHS[rng.integers(len(MONTHS))]
    dt = random_time_in_month(period)
    code = PROMO_MONTHS.get(str(period), "") if rng.random() < 0.6 else ""
    orders.append(dict(dt=dt, email="", country=rng.choice(CNAMES, p=CPROBS),
                       code=code, items=build_basket(), kind="guest"))

# Don noi bo (nhan vien gui hang mau) - ma STAFF
staff_emails = [hash_email(f"staff-{i}") for i in range(6)]
n_staff = 130
for _ in range(n_staff):
    period = MONTHS[rng.integers(len(MONTHS))]
    orders.append(dict(dt=random_time_in_month(period),
                       email=staff_emails[rng.integers(len(staff_emails))],
                       country="United States", code="STAFF",
                       items=build_basket(), kind="staff"))

df = pd.DataFrame(orders).sort_values("dt").reset_index(drop=True)
df["order_name"] = [f"#{1001 + i}" for i in range(len(df))]
# Kenh dat hang (thuoc tinh cua don, chi xuat hien o file 2)
df["source"] = rng.choice(["web", "instagram", "tiktok", "email"],
                          size=len(df), p=[0.5, 0.25, 0.15, 0.10])

# Trang thai don hang
u = rng.random(len(df))
df["status"] = np.select(
    [u < 0.03, u < 0.065, u < 0.08],
    ["voided", "refunded", "partially_refunded"],
    default="paid",
)
df.loc[df["kind"] == "staff", "status"] = "paid"
# Don bi huy: co thoi diem huy (1-48 gio sau khi dat); con lai de trong
cancel_dt = df["dt"] + pd.to_timedelta(rng.integers(1, 48, len(df)), unit="h")
df["cancelled_at"] = np.where(
    df["status"] == "voided", cancel_dt.dt.strftime("%Y-%m-%d %H:%M:%S"), ""
)

# ---------------------------------------------------------------------------
# 3. MO RONG THANH DONG LINE-ITEM
# ---------------------------------------------------------------------------
rows = []
for r in df.itertuples():
    for item in r.items:
        qty = int(rng.choice([1, 2], p=[0.88, 0.12]))
        rows.append(dict(
            order_name=r.order_name, dt=r.dt, email=r.email, country=r.country,
            code=r.code, status=r.status, cancelled_at=r.cancelled_at,
            source=r.source, item=item, qty=qty, price=PRICE[item],
        ))
lines = pd.DataFrame(rows)


def ts(x):
    return "" if x == "" or pd.isna(x) else pd.Timestamp(x)


# ---------------------------------------------------------------------------
# 4. CHIA 3 FILE VOI COT KHAC NHAU (giong export thuc te)
# ---------------------------------------------------------------------------
cut1, cut2 = pd.Timestamp("2025-11-01"), pd.Timestamp("2026-05-01")
part1 = lines[lines["dt"] < cut1].copy()
part2 = lines[(lines["dt"] >= cut1) & (lines["dt"] < cut2)].copy()
part3 = lines[lines["dt"] >= cut2].copy()


def fmt_iso(s):
    return s.apply(lambda x: "" if x == "" else pd.Timestamp(x).strftime("%Y-%m-%d %H:%M:%S"))


# --- File 1: ten cot kieu "Email", "Created at" ---
f1 = pd.DataFrame({
    "Name": part1["order_name"],
    "Email": part1["email"],
    "Financial Status": part1["status"],
    "Created at": fmt_iso(part1["dt"]),
    "Cancelled at": fmt_iso(part1["cancelled_at"]),
    "Lineitem name": part1["item"],
    "Lineitem quantity": part1["qty"],
    "Lineitem price": part1["price"],
    "Discount Code": part1["code"],
    "Shipping Country": part1["country"],
})
f1.to_csv(OUT_DIR / "orders_export_2025-05_to_2025-10.csv", index=False)

# --- File 2: ten cot khac, ngay dd/mm/yyyy, ma quoc gia, them cot Source ---
f2 = pd.DataFrame({
    "Name": part2["order_name"],
    "Customer Email": part2["email"],
    "Financial Status": part2["status"].str.capitalize(),
    "Created At": part2["dt"].dt.strftime("%d/%m/%Y %H:%M"),
    "Cancelled At": part2["cancelled_at"].apply(
        lambda x: "" if x == "" else pd.Timestamp(x).strftime("%d/%m/%Y %H:%M")),
    "Lineitem name": part2["item"],
    "Quantity": part2["qty"],
    "Lineitem price": part2["price"],
    "Discount Code": part2["code"],
    "Shipping Country Code": part2["country"].map(CODE_OF),
    "Source": part2["source"],
})
# Xuat trung lap: 10 don bi export 2 lan (chong lan giua cac file)
dup_orders = rng.choice(f2["Name"].unique(), size=10, replace=False)
f2 = pd.concat([f2, f2[f2["Name"].isin(dup_orders)]], ignore_index=True)
f2.to_csv(OUT_DIR / "orders_export_2025-11_to_2026-04.csv", index=False)

# --- File 3: snake_case, ISO co mui gio, 1 san pham doi ten ---
f3_item = part3["item"].replace({"Hyaluronic Serum": "Hyaluronic Acid Serum"})
f3 = pd.DataFrame({
    "order_name": part3["order_name"],
    "email": part3["email"],
    "financial_status": part3["status"],
    "created_at": part3["dt"].dt.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
    "cancelled_at": part3["cancelled_at"].apply(
        lambda x: "" if x == "" else pd.Timestamp(x).strftime("%Y-%m-%dT%H:%M:%S+00:00")),
    "lineitem_name": f3_item,
    "lineitem_quantity": part3["qty"],
    "lineitem_price": part3["price"],
    "discount_code": part3["code"],
    "shipping_country": part3["country"],
})
f3.to_csv(OUT_DIR / "orders_export_2026-05_to_2026-10.csv", index=False)

# ---------------------------------------------------------------------------
# 5. DAP AN CHO BUOC LAM SACH (khong tiet lo ket qua cohort/retention)
# ---------------------------------------------------------------------------
order_level = df.drop_duplicates("order_name")
key_lines = [
    "ANSWER KEY - chi mo SAU KHI da tu lam sach du lieu va tu dem",
    "=" * 60,
    f"Tong so don (sau khi bo dong trung):      {len(order_level):,}",
    f"Tong so dong line-item (sau bo trung):    {len(lines):,}",
    f"Don bi huy (financial_status = voided):   {(order_level['status']=='voided').sum():,}",
    f"Don hoan tien toan phan (refunded):       {(order_level['status']=='refunded').sum():,}",
    f"Don hoan tien mot phan (partially):       {(order_level['status']=='partially_refunded').sum():,}",
    f"Don STAFF (noi bo):                        {(order_level['code']=='STAFF').sum():,}",
    f"Don khach vang lai (khong email):         {(order_level['kind']=='guest').sum():,}",
    f"So don bi export trung (file 2):          {len(dup_orders)}",
    "San pham doi ten o file 3: Hyaluronic Serum -> Hyaluronic Acid Serum",
    "",
    "Goi y: don 'partially_refunded' - ban quyet dinh giu hay loai va GHI LY DO",
    "vao notebook (ca hai cach deu hop ly neu giai thich ro).",
]
(OUT_DIR / "ANSWER_KEY.txt").write_text("\n".join(key_lines), encoding="utf-8")

print("Xong. Tong don:", len(order_level), "| dong line-item:", len(lines))
print("Cac file:", sorted(p.name for p in OUT_DIR.iterdir()))
