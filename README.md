# BrightCart — E-Commerce RFM Segmentation & Re-engagement Strategy

> **TL;DR.** Built an RFM segmentation on 496 cleaned e-commerce orders (₹14.28 Cr revenue, 185 customers) to answer one question a marketing head actually asks: *"Where do I spend my ₹15 L Q3 re-engagement budget?"* The analysis identifies **17 At-Risk customers worth ₹1.04 Cr** as the single highest-ROI target and lays out a tier-by-tier campaign plan projecting **₹35–45 L of recovered/protected revenue**.

📊 **Tech**: Python (pandas, numpy) · Power BI (DAX) · Excel · Git
👤 **Built by**: Athul Krishna — Junior Data Analyst, Bangalore
📁 **Reproducibility**: `python build_clean_rfm.py` regenerates every output and every number in the insights report.

---

## 🎯 The business problem

**BrightCart** (a synthetic mid-size Indian D2C retailer) has a marketing head, **Priya Menon**, who must allocate a fixed **₹15 lakh** Q3 re-engagement budget. Her data is messy — duplicate orders, dates in 7 formats, return flags that mix `True / "Yes" / 1`, prices in USD with `$` symbols and negatives, customer segments truncated to `Prem` / `Stan` / `Budg`. She cannot point her CMO at any spending plan until someone tells her **which customers are worth saving and how much each tier deserves**.

This project answers Priya's question in two artefacts: a 1.5-page [Insights Report](docs/INSIGHTS_REPORT.md) and a Power BI dashboard (mock below).

---

## 🔑 Key results

| Metric | Value |
|---|---:|
| Total revenue analysed | **₹14.28 Cr** |
| Orders (after dedup) | **496** |
| Unique customers | **185** |
| Average order value | **₹2,87,825** |
| **Champions + Loyal share of revenue** | **60.7%** (from 36% of base) |
| **At-Risk recovery target** | **17 customers, ₹1.04 Cr past spend** |
| One-time-buyer revenue drag | 23.8% of base / 8.5% of revenue |
| Projected Q3 revenue impact from plan | **₹35–45 L** |

➡ Full quantified findings + ₹15 L tier-by-tier allocation: **[docs/INSIGHTS_REPORT.md](docs/INSIGHTS_REPORT.md)**.

---

## 📁 Repo structure

```
3_Ecommerce/
├── 03_ecommerce_customer_transactions.csv   # raw data (500 rows, intentionally messy)
├── 03_ecommerce_project_brief.md            # original problem brief
├── build_clean_rfm.py                       # single-file cleaning + RFM script (seeded)
├── data/
│   └── clean/
│       ├── transactions_clean.csv           # 496 cleaned rows, INR added
│       ├── customer_rfm_scores.csv          # 185 customers, R/F/M scores + tier
│       └── _summary_stats.json              # machine-readable KPIs for downstream tools
├── docs/
│   ├── DATA_DICTIONARY.md                   # raw schema, every cleaning rule, RFM formula
│   └── INSIGHTS_REPORT.md                   # 1.5-page stakeholder narrative
└── README.md                                # you are here
```

---

## ▶ How to reproduce

```bash
# 1. Clone or download this folder
cd 3_Ecommerce

# 2. Install dependencies (Python 3.9+)
pip install -r requirements.txt

# 3. Run the pipeline (seeded — outputs are deterministic)
python build_clean_rfm.py
```

You will see KPIs print to stdout and two cleaned CSVs land in `data/clean/`. The script applies every rule documented in [DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) — re-running on the same raw file produces byte-identical outputs.

---

## 📊 Power BI dashboard (mock layout)

> *Phase 4 deliverable — `.pbix` to be built on top of `transactions_clean.csv` + `customer_rfm_scores.csv`. Screenshots will be embedded here when published.*

**Page 1 — Executive**
- KPI tiles: Total Revenue (₹ Cr) · Orders · Return Rate % · AOV
- Monthly revenue trend line (Jan 2022 → Dec 2024)
- Top 3 revenue categories card

**Page 2 — Customer Segments**
- Donut: RFM tier distribution (by customer count and by revenue)
- Heatmap: tier × region
- Drill-through customer list with R/F/M scores + last-order date

**Page 3 — Products & Regions**
- Bar: revenue by product category
- Heatmap: return rate by category × region
- Scatter: discount band vs avg order value

**Key DAX measures**
```dax
Total Revenue (INR Cr) =
    DIVIDE( SUM( transactions[net_revenue_inr] ), 10000000 )

Return Rate % =
    DIVIDE(
        CALCULATE( COUNTROWS( transactions ), transactions[return_flag] = TRUE ),
        COUNTROWS( transactions )
    )

Active Customers =
    DISTINCTCOUNT( transactions[customer_id] )

AOV (INR) =
    DIVIDE( SUM( transactions[net_revenue_inr] ),
            DISTINCTCOUNT( transactions[order_id] ) )

Champions Revenue Share =
    DIVIDE(
        CALCULATE( SUM( rfm[monetary_inr] ),
                   rfm[rfm_tier] = "Champions" ),
        SUM( rfm[monetary_inr] )
    )
```

---

## 🧪 Methodology highlights

- **No silent data loss.** Every imputation (251 prices via category median, 65 customer-since backfills, 4 duplicate orders) is logged to stdout and documented in [DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md).
- **Auditable date parsing.** 7 input formats handled with an explicit cascade; ambiguous `MM/DD` vs `DD/MM` resolved by the "first segment > 12 → it must be a day" rule rather than relying on a parser's default guess.
- **Honest about synthetic data.** The ~49% return rate is a dataset artefact, called out upfront in the insights report so a reader understands the analysis methodology, not the absolute number, is the takeaway.
- **Currency anchored to one rate.** 1 USD = ₹83.50 (2024-Q4); both USD and INR columns retained so the rate can be swapped without re-running cleaning.

---

## 💼 What an interviewer might ask — and how I'd answer

**Q. Why RFM and not K-means?**
RFM tiers are self-explanatory to a non-technical marketing manager ("Champions", "At Risk") — they translate one-to-one into campaign briefs. K-means produces unlabelled clusters that need re-interpretation every time the data refreshes. K-means is a credible Phase-2 enhancement *once* the org agrees on what the tiers mean.

**Q. Why a fixed FX rate when the data spans 3 years?**
A single anchor keeps period-over-period revenue comparisons clean and the analysis comparable. Time-varying rates are correct for production reporting but introduce noise that masks the segmentation signal at this scale.

**Q. Why median imputation on 251 missing prices — isn't that 50% of the dataset?**
Median preserves the per-category price distribution shape; mean would skew on luxury outliers. Yes, 50% is a lot — in a real engagement I would flag this as a *data-quality blocker* and push back to ops for a clean re-export. For this exercise I chose to push through with the documented assumption and call it out explicitly.

**Q. Your return rate is 49%. That's not real.**
Correct — the synthetic dataset was seeded with random return flags. The report flags this upfront and frames return findings as *relative* (which segments diverge from the mean) rather than absolute. The cleaning + segmentation methodology transfers identically to a real dataset.

**Q. How would you operationalise this for Priya's team next month?**
Three steps: (1) Schedule `build_clean_rfm.py` as a daily job. (2) Push `customer_rfm_scores.csv` to the CRM and trigger a 60-day-recency alert on Loyal-tier rows. (3) Refresh the Power BI dashboard weekly with a published filter for the Marketing team.

---

## 🛣 Roadmap (what would make this Phase 2)

- **`.pbix` published** with embedded screenshots in this README.
- **CLTV regression** ranking At-Risk customers by expected recovery value rather than flat per-tier budget.
- **`pytest` data-validation suite**: assert no `$` symbols, no negatives, all dates parseable, every customer in exactly one tier.
- **GitHub Actions** to re-run the pipeline on every push and surface KPI drift.

---

## 📜 License & acknowledgements

Project brief and synthetic dataset are personal-portfolio assets. Code in `build_clean_rfm.py` is released under MIT — feel free to fork, learn, and adapt.

**Contact**: athulkrishna09op@gmail.com · Bangalore, India
