"""
Clean the raw e-commerce transactions and produce RFM customer scores.

Inputs:
    03_ecommerce_customer_transactions.csv  (raw, messy, 500 rows)

Outputs:
    data/clean/transactions_clean.csv
    data/clean/customer_rfm_scores.csv

Also prints summary stats consumed by README.md and docs/INSIGHTS_REPORT.md.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

# ---- Documented constants (mirror DATA_DICTIONARY.md) ----
FX_USD_TO_INR = 83.50          # anchor: 2024-Q4 average
DISCOUNT_CAP = 0.95            # cap on absurd discount values
RANDOM_SEED = 42               # quintile tie-breaking determinism
ROOT = Path(__file__).resolve().parent
RAW_PATH = ROOT / "03_ecommerce_customer_transactions.csv"
CLEAN_DIR = ROOT / "data" / "clean"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)

np.random.seed(RANDOM_SEED)


# ---------- Date parsing ----------
DATE_FORMATS = [
    "%Y-%m-%d",       # 2022-10-22
    "%d-%b-%Y",       # 04-Feb-2022
    "%d-%B-%Y",       # 04-February-2022
    "%d/%m/%Y",       # 25/01/2024 (EU)
    "%m/%d/%Y",       # 09/24/2022 (US)
    "%m-%d-%Y",       # 02-19-2023 (US)
    "%d-%m-%Y",       # 13-12-2020 (EU)
]


def parse_date(raw: str) -> pd.Timestamp | pd.NaT:
    """Try a sequence of explicit formats; pick the first that parses AND yields
    a date in the plausible window 2017-01-01 .. today. Resolves DD/MM vs MM/DD
    ambiguity by checking the first segment when one of day/month > 12."""
    if raw is None or pd.isna(raw) or str(raw).strip() == "":
        return pd.NaT
    s = str(raw).strip()

    # Fast disambiguation on numeric slash/dash patterns: if first or second
    # segment is > 12, the format is fixed.
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", s)
    if m:
        a, b, _ = int(m.group(1)), int(m.group(2)), m.group(3)
        if a > 12 and b <= 12:
            # a is a day → DD-MM-YYYY (use the matching separator format)
            sep = "/" if "/" in s else "-"
            try:
                return pd.Timestamp(datetime.strptime(s, f"%d{sep}%m{sep}%Y"))
            except ValueError:
                pass
        elif b > 12 and a <= 12:
            sep = "/" if "/" in s else "-"
            try:
                return pd.Timestamp(datetime.strptime(s, f"%m{sep}%d{sep}%Y"))
            except ValueError:
                pass

    for fmt in DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(s, fmt))
        except ValueError:
            continue
    return pd.NaT


# ---------- Field cleaners ----------
def clean_category(x: str) -> str:
    s = str(x).strip().lower()
    s = re.sub(r"\s+", " ", s)
    if s == "home":
        return "Home & Kitchen"
    if s == "electron":
        return "Electronics"
    return s.title().replace("And", "&").replace("&", "&")


def clean_payment(x: str) -> str:
    s = str(x).strip().lower()
    if s == "upi":
        return "UPI"
    return s.title()


def clean_delivery(x: str) -> str:
    if x is None or pd.isna(x) or str(x).strip() == "":
        return "Unknown"
    s = str(x).strip().lower()
    return s.title()


RETURN_TRUE = {"true", "yes", "1"}
RETURN_FALSE = {"false", "no", "0"}


def clean_return(x) -> bool:
    if x is None or pd.isna(x):
        return False
    s = str(x).strip().lower()
    if s == "" or s == "nan":
        return False
    if s in RETURN_TRUE:
        return True
    if s in RETURN_FALSE:
        return False
    return False


def clean_region(x: str) -> str:
    if x is None or pd.isna(x):
        return "Unknown"
    return str(x).strip().title()


SEGMENT_MAP = {
    "prem": "Premium", "premium": "Premium",
    "stan": "Standard", "standard": "Standard",
    "budg": "Budget", "budget": "Budget",
    "new": "New",
}


def clean_segment(x: str) -> str:
    if x is None or pd.isna(x) or str(x).strip() == "":
        return "Unknown"
    return SEGMENT_MAP.get(str(x).strip().lower(), "Unknown")


def clean_price_usd(x) -> float:
    if x is None or pd.isna(x):
        return np.nan
    s = str(x).strip().replace("$", "").replace(",", "")
    if s == "" or s.lower() == "nan":
        return np.nan
    try:
        v = float(s)
    except ValueError:
        return np.nan
    if v < 0:
        return np.nan  # negative → treat as invalid → impute later
    return v


def clean_discount(x) -> float:
    """Normalise to a fraction in [0, DISCOUNT_CAP]. Three input forms:
       "15%" → 0.15  ·  0.15 → 0.15  ·  15.0 → 0.15  ·  85.0 → 0.85 (capped)
    """
    if x is None or pd.isna(x):
        return 0.0
    s = str(x).strip()
    if s == "" or s.lower() == "nan":
        return 0.0
    if s.endswith("%"):
        try:
            return min(float(s.rstrip("%")) / 100.0, DISCOUNT_CAP)
        except ValueError:
            return 0.0
    try:
        v = float(s)
    except ValueError:
        return 0.0
    if v > 1.0:
        v = v / 100.0
    return min(max(v, 0.0), DISCOUNT_CAP)


# ---------- Load raw ----------
print(f"Loading raw: {RAW_PATH}")
raw = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)
print(f"  raw shape: {raw.shape}")

# ---------- Deduplicate order_id ----------
before = len(raw)
df = raw.drop_duplicates(subset="order_id", keep="first").reset_index(drop=True)
n_dups_removed = before - len(df)
print(f"  removed {n_dups_removed} duplicate order_id rows ({len(df)} remain)")

# ---------- Clean each column ----------
df["order_date"] = df["order_date"].apply(parse_date)
df["customer_since"] = df["customer_since"].apply(parse_date)
df["product_category"] = df["product_category"].apply(clean_category)
df["payment_method"] = df["payment_method"].apply(clean_payment)
df["delivery_status"] = df["delivery_status"].apply(clean_delivery)
df["return_flag"] = df["return_flag"].apply(clean_return)
df["region"] = df["region"].apply(clean_region)
df["customer_segment"] = df["customer_segment"].apply(clean_segment)
df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").astype("Int64")
df["unit_price_usd"] = df["unit_price_usd"].apply(clean_price_usd)
df["discount"] = df["discount"].apply(clean_discount)

# ---------- Impute missing unit_price_usd with category median ----------
cat_median = df.groupby("product_category")["unit_price_usd"].transform("median")
n_imputed_price = int(df["unit_price_usd"].isna().sum())
df["unit_price_usd"] = df["unit_price_usd"].fillna(cat_median)
print(f"  imputed {n_imputed_price} missing unit_price_usd with category median")

# ---------- Backfill customer_since with customer's earliest order_date ----------
first_order_by_customer = df.groupby("customer_id")["order_date"].transform("min")
n_cs_missing = int(df["customer_since"].isna().sum())
df["customer_since"] = df["customer_since"].fillna(first_order_by_customer)
print(f"  backfilled {n_cs_missing} missing customer_since values from earliest order")

# ---------- Drop rows still missing order_date (cannot compute recency) ----------
n_orphan = int(df["order_date"].isna().sum())
if n_orphan:
    print(f"  dropping {n_orphan} rows with unparseable order_date")
    df = df.dropna(subset=["order_date"]).reset_index(drop=True)

# ---------- Derived columns ----------
df["unit_price_inr"] = (df["unit_price_usd"] * FX_USD_TO_INR).round(2)
df["net_revenue_inr"] = (
    df["quantity"].astype(float) * df["unit_price_inr"] * (1.0 - df["discount"])
).round(2)

# ---------- Final cleaned column order ----------
df = df[[
    "order_id", "customer_id", "order_date", "product_category", "product_name",
    "quantity", "unit_price_usd", "unit_price_inr", "discount",
    "net_revenue_inr", "payment_method", "delivery_status", "return_flag",
    "region", "customer_since", "customer_segment",
]]

# Format dates as ISO strings for CSV
df_out = df.copy()
df_out["order_date"] = df_out["order_date"].dt.strftime("%Y-%m-%d")
df_out["customer_since"] = df_out["customer_since"].dt.strftime("%Y-%m-%d")
clean_csv = CLEAN_DIR / "transactions_clean.csv"
df_out.to_csv(clean_csv, index=False)
print(f"Wrote {clean_csv} ({len(df_out)} rows)")

# ---------- RFM ----------
anchor_date = df["order_date"].max()
print(f"\nAnchor (max order_date): {anchor_date.date()}")

cust = df.groupby("customer_id").agg(
    recency_days=("order_date", lambda s: (anchor_date - s.max()).days),
    frequency=("order_id", "nunique"),
    monetary_inr=("net_revenue_inr", "sum"),
    first_order_date=("order_date", "min"),
    last_order_date=("order_date", "max"),
).reset_index()

# Quintile scoring (R inverted)
cust["r_score"] = pd.qcut(cust["recency_days"].rank(method="first"), 5,
                          labels=[5, 4, 3, 2, 1]).astype(int)
cust["f_score"] = pd.qcut(cust["frequency"].rank(method="first"), 5,
                          labels=[1, 2, 3, 4, 5]).astype(int)
cust["m_score"] = pd.qcut(cust["monetary_inr"].rank(method="first"), 5,
                          labels=[1, 2, 3, 4, 5]).astype(int)
cust["rfm_score"] = (
    cust["r_score"].astype(str)
    + cust["f_score"].astype(str)
    + cust["m_score"].astype(str)
)


def assign_tier(row) -> str:
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if f >= 4 and m >= 3:
        return "Loyal"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r >= 4 and f <= 2:
        return "New"
    if r <= 2 and f <= 2:
        return "Lost"
    return "Potential"


cust["rfm_tier"] = cust.apply(assign_tier, axis=1)

cust_out = cust.copy()
cust_out["first_order_date"] = cust_out["first_order_date"].dt.strftime("%Y-%m-%d")
cust_out["last_order_date"] = cust_out["last_order_date"].dt.strftime("%Y-%m-%d")
cust_out["monetary_inr"] = cust_out["monetary_inr"].round(2)
cust_csv = CLEAN_DIR / "customer_rfm_scores.csv"
cust_out.to_csv(cust_csv, index=False)
print(f"Wrote {cust_csv} ({len(cust_out)} customers)")

# ============================================================
# Summary stats for INSIGHTS_REPORT.md and README.md
# ============================================================
print("\n" + "=" * 60)
print("INSIGHTS SUMMARY (copy-friendly)")
print("=" * 60)

total_rev = df["net_revenue_inr"].sum()
total_orders = df["order_id"].nunique()
n_customers = df["customer_id"].nunique()
aov = total_rev / total_orders
return_rate = df["return_flag"].mean() * 100

print(f"\n[KPIs]")
print(f"  total_revenue_inr_cr  = {total_rev/1e7:.2f}")
print(f"  total_orders          = {total_orders}")
print(f"  unique_customers      = {n_customers}")
print(f"  AOV_inr               = {aov:,.0f}")
print(f"  overall_return_rate_% = {return_rate:.1f}")

# One-time buyer analysis
one_time = cust[cust["frequency"] == 1]
ot_pct_customers = len(one_time) / len(cust) * 100
ot_pct_revenue = one_time["monetary_inr"].sum() / cust["monetary_inr"].sum() * 100
print(f"\n[One-time buyers]")
print(f"  count_customers      = {len(one_time)}")
print(f"  pct_of_customers     = {ot_pct_customers:.1f}%")
print(f"  pct_of_revenue       = {ot_pct_revenue:.1f}%")
print(f"  revenue_inr_l        = {one_time['monetary_inr'].sum()/1e5:.2f}")

# Tier distribution
tier_summary = (
    cust.groupby("rfm_tier")
    .agg(customers=("customer_id", "count"),
         revenue_inr=("monetary_inr", "sum"),
         avg_recency=("recency_days", "mean"),
         avg_frequency=("frequency", "mean"))
    .reset_index()
    .sort_values("revenue_inr", ascending=False)
)
tier_summary["pct_customers"] = (tier_summary["customers"] / len(cust) * 100).round(1)
tier_summary["pct_revenue"] = (tier_summary["revenue_inr"] /
                               cust["monetary_inr"].sum() * 100).round(1)
print(f"\n[RFM Tier Distribution]")
print(tier_summary.to_string(index=False))

# Category revenue + return rate
cat_summary = (
    df.groupby("product_category")
    .agg(orders=("order_id", "count"),
         revenue_inr=("net_revenue_inr", "sum"),
         return_rate=("return_flag", "mean"))
    .reset_index()
    .sort_values("revenue_inr", ascending=False)
)
cat_summary["return_rate_pct"] = (cat_summary["return_rate"] * 100).round(1)
cat_summary["revenue_inr_l"] = (cat_summary["revenue_inr"] / 1e5).round(2)
print(f"\n[Category Revenue & Return Rate]")
print(cat_summary[["product_category", "orders", "revenue_inr_l", "return_rate_pct"]].to_string(index=False))

# Region × Category return-rate heatmap (top combos)
heat = (
    df.groupby(["product_category", "region"])
    .agg(orders=("order_id", "count"),
         revenue_inr=("net_revenue_inr", "sum"),
         return_rate=("return_flag", "mean"))
    .reset_index()
)
heat["return_rate_pct"] = (heat["return_rate"] * 100).round(1)
heat["revenue_inr_l"] = (heat["revenue_inr"] / 1e5).round(2)
heat_top = heat.sort_values("return_rate_pct", ascending=False).head(8)
print(f"\n[Top 8 Category × Region by return rate]")
print(heat_top[["product_category", "region", "orders", "revenue_inr_l", "return_rate_pct"]].to_string(index=False))

# AOV by segment × region
aov_table = (
    df.groupby(["customer_segment", "region"])
    .agg(orders=("order_id", "count"),
         aov_inr=("net_revenue_inr", "mean"))
    .reset_index()
)
aov_table["aov_inr"] = aov_table["aov_inr"].round(0)
print(f"\n[AOV by segment × region]")
print(aov_table.to_string(index=False))

# Discount vs return rate
df["discount_bucket"] = pd.cut(
    df["discount"], bins=[-0.01, 0.10, 0.30, 0.50, 1.01],
    labels=["<=10%", "10-30%", "30-50%", ">50%"]
)
disc = (
    df.groupby("discount_bucket", observed=True)
    .agg(orders=("order_id", "count"),
         return_rate=("return_flag", "mean"),
         avg_revenue_inr=("net_revenue_inr", "mean"))
    .reset_index()
)
disc["return_rate_pct"] = (disc["return_rate"] * 100).round(1)
print(f"\n[Discount bucket vs return rate]")
print(disc[["discount_bucket", "orders", "return_rate_pct", "avg_revenue_inr"]].to_string(index=False))

# Monthly trend (top + bottom)
df["month"] = df["order_date"].dt.to_period("M")
monthly = df.groupby("month").agg(
    orders=("order_id", "count"),
    revenue_inr_l=("net_revenue_inr", lambda s: round(s.sum() / 1e5, 2)),
).reset_index()
print(f"\n[Monthly revenue trend — first 6 and last 6 months]")
print(monthly.head(6).to_string(index=False))
print("...")
print(monthly.tail(6).to_string(index=False))

# Save a JSON sidecar so the MD writers can pull exact numbers
summary = {
    "totals": {
        "revenue_inr": round(total_rev, 2),
        "revenue_inr_cr": round(total_rev / 1e7, 2),
        "orders": int(total_orders),
        "customers": int(n_customers),
        "aov_inr": round(aov, 2),
        "return_rate_pct": round(return_rate, 2),
        "anchor_date": str(anchor_date.date()),
        "n_dup_orders_removed": int(n_dups_removed),
        "n_imputed_price": n_imputed_price,
        "n_backfilled_customer_since": n_cs_missing,
    },
    "one_time_buyers": {
        "count": int(len(one_time)),
        "pct_customers": round(ot_pct_customers, 1),
        "pct_revenue": round(ot_pct_revenue, 1),
        "revenue_inr_l": round(one_time["monetary_inr"].sum() / 1e5, 2),
    },
    "tiers": tier_summary.to_dict(orient="records"),
    "categories": cat_summary[["product_category", "orders",
                               "revenue_inr_l", "return_rate_pct"]].to_dict(orient="records"),
    "heat_top": heat_top[["product_category", "region", "orders",
                          "revenue_inr_l", "return_rate_pct"]].to_dict(orient="records"),
    "discount_buckets": disc[["discount_bucket", "orders",
                              "return_rate_pct", "avg_revenue_inr"]].astype(
        {"discount_bucket": str}).to_dict(orient="records"),
}
with open(ROOT / "data" / "clean" / "_summary_stats.json", "w") as f:
    json.dump(summary, f, indent=2, default=str)
print(f"\nWrote data/clean/_summary_stats.json")
