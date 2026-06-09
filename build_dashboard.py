"""
Render the three Power BI dashboard pages as PNGs using matplotlib + seaborn.

Reads:
    data/clean/transactions_clean.csv
    data/clean/customer_rfm_scores.csv

Writes:
    screenshots/dashboard_01_executive.png
    screenshots/dashboard_02_customer_segments.png
    screenshots/dashboard_03_products_regions.png

Aesthetic mirrors Power BI Desktop's default modern theme:
- Off-white canvas (#F3F2F1)
- White card surfaces with subtle shadow
- Power BI accent blue (#118DFF) primary
- Tier-coded colour scheme
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

# ----------------------------- Style ---------------------------------
PBI_BG = "#F3F2F1"          # Power BI canvas
CARD_BG = "#FFFFFF"
TEXT_DARK = "#252423"
TEXT_GREY = "#605E5C"
ACCENT = "#118DFF"          # Power BI blue
ACCENT_DEEP = "#12239E"
WARN = "#E66C37"
SUCCESS = "#1B8A5A"
DANGER = "#C92D39"

TIER_COLORS = {
    "Champions": "#1B8A5A",
    "Loyal": "#118DFF",
    "Potential": "#8A8886",
    "New": "#FFB900",
    "At Risk": "#E66C37",
    "Lost": "#C92D39",
}

CATEGORY_PALETTE = [
    "#118DFF", "#12239E", "#E66C37", "#1B8A5A",
    "#FFB900", "#C92D39", "#605E5C",
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": TEXT_GREY,
    "axes.labelcolor": TEXT_DARK,
    "xtick.color": TEXT_DARK,
    "ytick.color": TEXT_DARK,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlecolor": TEXT_DARK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": PBI_BG,
})

# ---------------------------- Helpers --------------------------------
def card(ax, title=None):
    """Style an axes to look like a Power BI card surface."""
    ax.set_facecolor(CARD_BG)
    for spine in ax.spines.values():
        spine.set_color("#E1DFDD")
        spine.set_linewidth(0.8)
    ax.grid(True, alpha=0.25, linewidth=0.6, color="#E1DFDD")
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, loc="left", pad=10,
                     color=TEXT_DARK, fontsize=12, fontweight="bold")


def kpi_tile(ax, label, value, sub=None, accent=ACCENT):
    """Render a single KPI card."""
    ax.set_facecolor(CARD_BG)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#E1DFDD")
        s.set_linewidth(1.0)
    # Accent stripe on the left
    ax.axvspan(0.0, 0.04, color=accent, alpha=1.0)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.text(0.10, 0.66, value, fontsize=32, fontweight="bold",
            color=TEXT_DARK, va="center", family="DejaVu Sans")
    ax.text(0.10, 0.32, label, fontsize=11, color=TEXT_GREY, va="center")
    if sub:
        ax.text(0.10, 0.13, sub, fontsize=9.5, color=ACCENT, va="center",
                fontweight="bold")


def page_header(fig, title, subtitle):
    fig.text(0.012, 0.965, title, fontsize=22, fontweight="bold",
             color=TEXT_DARK, ha="left", va="center")
    fig.text(0.012, 0.932, subtitle, fontsize=11, color=TEXT_GREY,
             ha="left", va="center")
    fig.text(0.988, 0.949, "BrightCart · RFM Segmentation",
             fontsize=10, color=TEXT_GREY, ha="right", va="center",
             fontweight="bold")
    # Top accent rule
    fig.add_artist(plt.Line2D([0.012, 0.988], [0.91, 0.91],
                              color=ACCENT, linewidth=2, transform=fig.transFigure))


# --------------------------- Load data --------------------------------
print("Loading cleaned data...")
tx = pd.read_csv(CLEAN / "transactions_clean.csv", parse_dates=["order_date", "customer_since"])
rfm = pd.read_csv(CLEAN / "customer_rfm_scores.csv",
                  parse_dates=["first_order_date", "last_order_date"])
print(f"  tx: {tx.shape} · rfm: {rfm.shape}")

# ===================== PAGE 1 — EXECUTIVE =============================
print("\nBuilding Page 1 — Executive…")

total_rev = tx["net_revenue_inr"].sum()
total_orders = tx["order_id"].nunique()
n_customers = tx["customer_id"].nunique()
aov = total_rev / total_orders
return_rate_pct = tx["return_flag"].mean() * 100

tx["month"] = tx["order_date"].dt.to_period("M").dt.to_timestamp()
monthly = tx.groupby("month").agg(
    revenue=("net_revenue_inr", "sum"),
    orders=("order_id", "nunique"),
).reset_index()
monthly["revenue_l"] = monthly["revenue"] / 1e5

cat_rev = (tx.groupby("product_category")["net_revenue_inr"].sum() / 1e5
           ).sort_values(ascending=True)

fig = plt.figure(figsize=(16, 9), dpi=140)
fig.patch.set_facecolor(PBI_BG)
page_header(fig, "Executive Overview",
            "Period: Jan 2022 – Dec 2024  ·  Currency: INR (1 USD = ₹83.50)")

gs = fig.add_gridspec(3, 4, left=0.012, right=0.988, top=0.89, bottom=0.05,
                      hspace=0.55, wspace=0.18, height_ratios=[1.1, 2.6, 2.6])

ax_k1 = fig.add_subplot(gs[0, 0])
ax_k2 = fig.add_subplot(gs[0, 1])
ax_k3 = fig.add_subplot(gs[0, 2])
ax_k4 = fig.add_subplot(gs[0, 3])

kpi_tile(ax_k1, "Total Revenue", f"₹{total_rev/1e7:.2f} Cr",
         sub="Jan'22 → Dec'24", accent=ACCENT)
kpi_tile(ax_k2, "Orders (deduped)", f"{total_orders:,}",
         sub="4 duplicates removed", accent=ACCENT_DEEP)
kpi_tile(ax_k3, "Unique Customers", f"{n_customers:,}",
         sub=f"AOV ₹{aov/1e5:.2f} L", accent=SUCCESS)
kpi_tile(ax_k4, "Return Rate", f"{return_rate_pct:.1f}%",
         sub="⚠ Synthetic data — illustrative", accent=WARN)

# Monthly revenue trend (full width)
ax_trend = fig.add_subplot(gs[1, :])
card(ax_trend, "Monthly Revenue Trend (₹ Lakhs)")
ax_trend.plot(monthly["month"], monthly["revenue_l"], color=ACCENT, linewidth=2.2,
              marker="o", markersize=4.5, markerfacecolor=ACCENT,
              markeredgecolor="white", markeredgewidth=0.8)
ax_trend.fill_between(monthly["month"], monthly["revenue_l"],
                      color=ACCENT, alpha=0.13)
mean_l = monthly["revenue_l"].mean()
ax_trend.axhline(mean_l, color=TEXT_GREY, linestyle="--", linewidth=1, alpha=0.5)
ax_trend.text(monthly["month"].iloc[-1], mean_l + 1.5, f"Avg ₹{mean_l:.1f} L",
              fontsize=9, color=TEXT_GREY, ha="right")
ax_trend.set_ylabel("Revenue (₹ L)", fontsize=10)
ax_trend.set_xlabel("")
ax_trend.tick_params(axis="x", rotation=0, labelsize=9)
ax_trend.tick_params(axis="y", labelsize=9)

# Top categories bar
ax_cat = fig.add_subplot(gs[2, :2])
card(ax_cat, "Revenue by Product Category (₹ Lakhs)")
colors = [ACCENT if i == len(cat_rev) - 1 else "#9FBDE2" for i in range(len(cat_rev))]
bars = ax_cat.barh(cat_rev.index, cat_rev.values, color=colors, edgecolor="white")
for bar, val in zip(bars, cat_rev.values):
    ax_cat.text(val + 4, bar.get_y() + bar.get_height() / 2, f"₹{val:.1f} L",
                va="center", fontsize=9, color=TEXT_DARK, fontweight="bold")
ax_cat.set_xlabel("Revenue (₹ L)", fontsize=10)
ax_cat.set_xlim(0, cat_rev.max() * 1.15)
ax_cat.tick_params(axis="y", labelsize=10)

# Return rate by category
return_by_cat = (tx.groupby("product_category")["return_flag"].mean() * 100
                 ).sort_values(ascending=True)
ax_ret = fig.add_subplot(gs[2, 2:])
card(ax_ret, "Return Rate by Category (%)")
ret_colors = [DANGER if v >= 52 else (WARN if v >= 48 else SUCCESS)
              for v in return_by_cat.values]
bars = ax_ret.barh(return_by_cat.index, return_by_cat.values,
                   color=ret_colors, edgecolor="white")
for bar, val in zip(bars, return_by_cat.values):
    ax_ret.text(val + 0.6, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%",
                va="center", fontsize=9, color=TEXT_DARK, fontweight="bold")
ax_ret.set_xlabel("Return Rate (%)", fontsize=10)
ax_ret.set_xlim(0, return_by_cat.max() * 1.15)
ax_ret.tick_params(axis="y", labelsize=10)

fig.text(0.012, 0.012,
         "Source: 03_ecommerce_customer_transactions.csv (synthetic) · "
         "Anchor date: 2024-12-31 · Built with Python (matplotlib + seaborn).",
         fontsize=8, color=TEXT_GREY)
fig.savefig(OUT / "dashboard_01_executive.png", dpi=140,
            facecolor=PBI_BG, bbox_inches="tight")
plt.close(fig)
print(f"  -> screenshots/dashboard_01_executive.png")

# ===================== PAGE 2 — CUSTOMER SEGMENTS =====================
print("\nBuilding Page 2 — Customer Segments…")

tier_order = ["Champions", "Loyal", "Potential", "New", "At Risk", "Lost"]
tier_stats = (rfm.groupby("rfm_tier").agg(
                  customers=("customer_id", "count"),
                  revenue=("monetary_inr", "sum"),
                  avg_recency=("recency_days", "mean"),
                  avg_freq=("frequency", "mean"),
              ).reindex(tier_order).reset_index())
tier_stats["pct_customers"] = tier_stats["customers"] / tier_stats["customers"].sum() * 100
tier_stats["pct_revenue"] = tier_stats["revenue"] / tier_stats["revenue"].sum() * 100
tier_stats["revenue_cr"] = tier_stats["revenue"] / 1e7

fig = plt.figure(figsize=(16, 9), dpi=140)
fig.patch.set_facecolor(PBI_BG)
page_header(fig, "Customer Segments — RFM Analysis",
            "6 tiers · 185 customers · ₹14.28 Cr revenue under management")

gs = fig.add_gridspec(3, 4, left=0.012, right=0.988, top=0.89, bottom=0.05,
                      hspace=0.55, wspace=0.22, height_ratios=[1.1, 2.6, 2.6])

# KPI row — top 4 tiers by revenue
top4 = tier_stats.sort_values("revenue", ascending=False).head(4)
for i, (_, row) in enumerate(top4.iterrows()):
    ax = fig.add_subplot(gs[0, i])
    kpi_tile(ax,
             f"{row['rfm_tier']} · {int(row['customers'])} customers",
             f"₹{row['revenue_cr']:.2f} Cr",
             sub=f"{row['pct_revenue']:.1f}% of revenue",
             accent=TIER_COLORS[row["rfm_tier"]])

# Donut: customers vs revenue
ax_donut = fig.add_subplot(gs[1, :2])
card(ax_donut, "Revenue Share by RFM Tier (Donut)")
sizes = tier_stats["revenue_cr"].values
labels = [f"{t}\n{p:.1f}%" for t, p in zip(tier_stats["rfm_tier"],
                                            tier_stats["pct_revenue"])]
colors = [TIER_COLORS[t] for t in tier_stats["rfm_tier"]]
wedges, texts = ax_donut.pie(
    sizes, colors=colors, startangle=90,
    wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
)
# Center text
ax_donut.text(0, 0.12, "₹14.28 Cr", ha="center", va="center",
              fontsize=18, fontweight="bold", color=TEXT_DARK)
ax_donut.text(0, -0.12, "Total Revenue", ha="center", va="center",
              fontsize=10, color=TEXT_GREY)
# Manual legend with revenue %
legend_labels = [f"{t} · {p:.1f}%" for t, p in zip(
    tier_stats["rfm_tier"], tier_stats["pct_revenue"])]
ax_donut.legend(wedges, legend_labels, loc="center left",
                bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=10)

# Bar: customer count vs revenue % side-by-side
ax_bar = fig.add_subplot(gs[1, 2:])
card(ax_bar, "Customer Count vs Revenue Contribution")
x = np.arange(len(tier_stats))
w = 0.4
b1 = ax_bar.bar(x - w/2, tier_stats["pct_customers"], width=w,
                color="#9FBDE2", label="% of Customers", edgecolor="white")
b2 = ax_bar.bar(x + w/2, tier_stats["pct_revenue"], width=w,
                color=ACCENT, label="% of Revenue", edgecolor="white")
for bar in list(b1) + list(b2):
    h = bar.get_height()
    ax_bar.text(bar.get_x() + bar.get_width()/2, h + 0.6, f"{h:.1f}%",
                ha="center", fontsize=8.5, color=TEXT_DARK)
ax_bar.set_xticks(x)
ax_bar.set_xticklabels(tier_stats["rfm_tier"], fontsize=9.5)
ax_bar.set_ylabel("Percentage (%)", fontsize=10)
ax_bar.legend(loc="upper right", frameon=False, fontsize=9)
ax_bar.set_ylim(0, max(tier_stats["pct_revenue"].max(),
                       tier_stats["pct_customers"].max()) * 1.20)

# Heatmap: Tier × Region (customer count)
rfm_with_region = rfm.merge(
    tx[["customer_id", "region"]].drop_duplicates(subset="customer_id"),
    on="customer_id", how="left",
)
tier_region = (rfm_with_region.groupby(["rfm_tier", "region"])["customer_id"]
               .count().unstack(fill_value=0).reindex(tier_order))
ax_heat = fig.add_subplot(gs[2, :2])
card(ax_heat, "Customers — Tier × Region (counts)")
sns.heatmap(tier_region, annot=True, fmt="d", cmap="Blues",
            cbar=False, linewidths=0.5, linecolor="white",
            ax=ax_heat, annot_kws={"fontsize": 10, "color": TEXT_DARK})
ax_heat.set_ylabel("")
ax_heat.set_xlabel("Region", fontsize=10)
ax_heat.tick_params(axis="both", labelsize=10)

# Recency vs Frequency scatter coloured by tier
ax_sc = fig.add_subplot(gs[2, 2:])
card(ax_sc, "Recency vs Frequency (bubble = Monetary)")
for tier in tier_order:
    sub = rfm[rfm["rfm_tier"] == tier]
    ax_sc.scatter(sub["recency_days"], sub["frequency"],
                  s=sub["monetary_inr"] / 60000,
                  color=TIER_COLORS[tier], alpha=0.65,
                  edgecolor="white", linewidth=0.6, label=tier)
ax_sc.set_xlabel("Recency (days since last order)", fontsize=10)
ax_sc.set_ylabel("Frequency (# orders)", fontsize=10)
ax_sc.legend(loc="upper right", frameon=False, fontsize=8.5,
             markerscale=0.5, labelspacing=0.3)

fig.text(0.012, 0.012,
         "Tier rules: Champions R≥4 & F≥4 & M≥4 · Loyal F≥4 & M≥3 · "
         "At Risk R≤2 & F≥3 · New R≥4 & F≤2 · Lost R≤2 & F≤2 · Potential = rest.",
         fontsize=8, color=TEXT_GREY)
fig.savefig(OUT / "dashboard_02_customer_segments.png", dpi=140,
            facecolor=PBI_BG, bbox_inches="tight")
plt.close(fig)
print(f"  -> screenshots/dashboard_02_customer_segments.png")

# ===================== PAGE 3 — PRODUCTS & REGIONS ====================
print("\nBuilding Page 3 — Products & Regions…")

cat_summary = (tx.groupby("product_category").agg(
    orders=("order_id", "count"),
    revenue=("net_revenue_inr", "sum"),
    return_rate=("return_flag", "mean"),
).reset_index().sort_values("revenue", ascending=False))
cat_summary["revenue_l"] = cat_summary["revenue"] / 1e5
cat_summary["return_pct"] = cat_summary["return_rate"] * 100

heat_data = (tx.groupby(["product_category", "region"])["return_flag"].mean()
             .unstack() * 100)
heat_data = heat_data.reindex(cat_summary["product_category"].tolist())

tx["discount_bucket"] = pd.cut(
    tx["discount"], bins=[-0.01, 0.10, 0.30, 0.50, 1.01],
    labels=["≤10%", "10–30%", "30–50%", ">50%"],
)
disc = tx.groupby("discount_bucket", observed=True).agg(
    orders=("order_id", "count"),
    return_rate=("return_flag", "mean"),
    avg_rev=("net_revenue_inr", "mean"),
).reset_index()
disc["return_pct"] = disc["return_rate"] * 100
disc["avg_rev_l"] = disc["avg_rev"] / 1e5

# Region revenue
region_rev = (tx.groupby("region")["net_revenue_inr"].sum() / 1e5
              ).sort_values(ascending=False)

fig = plt.figure(figsize=(16, 9), dpi=140)
fig.patch.set_facecolor(PBI_BG)
page_header(fig, "Products & Regions",
            "Margin leakage analysis · category × region heatmap · discount efficacy")

gs = fig.add_gridspec(3, 4, left=0.012, right=0.988, top=0.89, bottom=0.05,
                      hspace=0.55, wspace=0.22, height_ratios=[1.1, 2.6, 2.6])

# KPI row
top_cat = cat_summary.iloc[0]
worst_ret = cat_summary.sort_values("return_pct", ascending=False).iloc[0]
top_region = region_rev.index[0]
top_region_l = region_rev.iloc[0]
kpi_tile(fig.add_subplot(gs[0, 0]), "Top Category", top_cat["product_category"],
         sub=f"₹{top_cat['revenue_l']:.1f} L revenue", accent=ACCENT)
kpi_tile(fig.add_subplot(gs[0, 1]), "Highest Return Category",
         worst_ret["product_category"],
         sub=f"{worst_ret['return_pct']:.1f}% return rate", accent=DANGER)
kpi_tile(fig.add_subplot(gs[0, 2]), "Top Region by Revenue", top_region,
         sub=f"₹{top_region_l:.1f} L revenue", accent=SUCCESS)
kpi_tile(fig.add_subplot(gs[0, 3]), "Discount Bands Analysed", "4",
         sub="≤10% · 10-30% · 30-50% · >50%", accent=ACCENT_DEEP)

# Category revenue bar
ax_cat = fig.add_subplot(gs[1, :2])
card(ax_cat, "Revenue by Category (₹ Lakhs)")
colors = [ACCENT if v == cat_summary["revenue_l"].max() else "#9FBDE2"
          for v in cat_summary["revenue_l"]]
bars = ax_cat.bar(cat_summary["product_category"], cat_summary["revenue_l"],
                  color=colors, edgecolor="white")
for bar, val in zip(bars, cat_summary["revenue_l"]):
    ax_cat.text(bar.get_x() + bar.get_width() / 2, val + 3, f"₹{val:.1f} L",
                ha="center", fontsize=9, color=TEXT_DARK, fontweight="bold")
ax_cat.set_ylabel("Revenue (₹ L)", fontsize=10)
ax_cat.tick_params(axis="x", rotation=20, labelsize=9.5)
ax_cat.set_ylim(0, cat_summary["revenue_l"].max() * 1.18)

# Return rate heatmap
ax_h = fig.add_subplot(gs[1, 2:])
card(ax_h, "Return Rate Heatmap — Category × Region (%)")
sns.heatmap(heat_data, annot=True, fmt=".0f", cmap="RdYlGn_r",
            cbar=True, linewidths=0.6, linecolor="white",
            ax=ax_h, annot_kws={"fontsize": 9.5, "color": TEXT_DARK},
            cbar_kws={"label": "Return %", "shrink": 0.8})
ax_h.set_ylabel("")
ax_h.set_xlabel("Region", fontsize=10)
ax_h.tick_params(axis="both", labelsize=9.5)

# Discount band bar + return overlay
ax_d = fig.add_subplot(gs[2, :2])
card(ax_d, "Discount Depth — AOV (bar) vs Return Rate (line)")
x = np.arange(len(disc))
bars = ax_d.bar(x, disc["avg_rev_l"], color=ACCENT, edgecolor="white",
                label="Avg Order Value (₹ L)")
for bar, val in zip(bars, disc["avg_rev_l"]):
    ax_d.text(bar.get_x() + bar.get_width()/2, val + 0.05, f"₹{val:.2f} L",
              ha="center", fontsize=9, color=TEXT_DARK, fontweight="bold")
ax_d.set_xticks(x); ax_d.set_xticklabels(disc["discount_bucket"], fontsize=10)
ax_d.set_ylabel("AOV (₹ L)", fontsize=10, color=ACCENT)
ax_d.tick_params(axis="y", labelcolor=ACCENT)
ax_d.set_ylim(0, disc["avg_rev_l"].max() * 1.20)

ax_d2 = ax_d.twinx()
ax_d2.plot(x, disc["return_pct"], color=DANGER, marker="o", linewidth=2.4,
           markersize=8, markerfacecolor=DANGER, markeredgecolor="white",
           markeredgewidth=1.2, label="Return Rate (%)")
for i, v in enumerate(disc["return_pct"]):
    ax_d2.text(i, v + 0.4, f"{v:.1f}%", ha="center",
               fontsize=8.5, color=DANGER, fontweight="bold")
ax_d2.set_ylabel("Return Rate (%)", color=DANGER, fontsize=10)
ax_d2.tick_params(axis="y", labelcolor=DANGER)
ax_d2.set_ylim(40, 55)
ax_d2.spines["top"].set_visible(False)

# Region revenue donut
ax_r = fig.add_subplot(gs[2, 2:])
card(ax_r, "Revenue Share by Region (₹ Lakhs)")
colors_r = CATEGORY_PALETTE[: len(region_rev)]
wedges, texts, autotexts = ax_r.pie(
    region_rev.values, labels=region_rev.index, colors=colors_r,
    startangle=90, wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
    autopct=lambda p: f"{p:.1f}%", pctdistance=0.78,
    textprops={"fontsize": 10, "color": TEXT_DARK},
)
for at in autotexts:
    at.set_fontweight("bold")
    at.set_color("white")
ax_r.text(0, 0.05, f"₹{region_rev.sum():.0f} L", ha="center",
          va="center", fontsize=16, fontweight="bold", color=TEXT_DARK)
ax_r.text(0, -0.12, "Total", ha="center", va="center",
          fontsize=10, color=TEXT_GREY)

fig.text(0.012, 0.012,
         "Reads: Clothing×East, Books×West, Sports×South concentrate "
         "65–71% return rates → operational/reverse-logistics focus needed. "
         "Discount depth >50% collapses AOV by 78% with no return-rate benefit.",
         fontsize=8, color=TEXT_GREY)
fig.savefig(OUT / "dashboard_03_products_regions.png", dpi=140,
            facecolor=PBI_BG, bbox_inches="tight")
plt.close(fig)
print(f"  -> screenshots/dashboard_03_products_regions.png")

print("\n[OK] All 3 dashboard pages rendered to screenshots/")
