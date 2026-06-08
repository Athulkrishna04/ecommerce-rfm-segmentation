# Data Dictionary — BrightCart RFM Segmentation

Documents the raw input schema, every cleaning decision (with rationale), the cleaned output schema, and the RFM scoring formula. Together with the raw CSV, this file is enough to **deterministically reproduce** `data/clean/transactions_clean.csv` and `data/clean/customer_rfm_scores.csv`.

---

## 1. Source

| | |
|---|---|
| **File** | `03_ecommerce_customer_transactions.csv` |
| **Rows** | 500 transactions |
| **Customers** | 185 unique |
| **Time window** | 2022-01 to 2024-12 |
| **Origin** | Synthetic — generated to mimic a mid-sized Indian D2C retailer's order export, with intentional data-quality issues seeded for the cleaning exercise. |
| **Currency** | `unit_price_usd` (raw). Project converts to INR at a fixed anchor rate (see §4). |

**Honest caveat.** Because the data is synthetic, the **return rate (~49%) is artificially high** — real e-commerce return rates run 5–15% by category. Return-related findings in this project are **directionally illustrative** for showcasing analysis pattern, not real-world benchmarks. The cleaning logic and segmentation methodology, however, apply identically to a real dataset.

---

## 2. Raw schema

| Column | Type (raw) | Meaning | Known issues |
|---|---|---|---|
| `order_id` | string | Unique order ID | 4 duplicates |
| `customer_id` | string | Customer reference | Repeats across multiple rows (expected) |
| `order_date` | string | Date order placed | 7+ formats mixed (ISO, US, EU, named-month) |
| `product_category` | string | Category | 22 unique values across 7 real categories (case + truncation) |
| `product_name` | string | Product purchased | Clean |
| `quantity` | string | Units ordered | Integers 1–10 |
| `unit_price_usd` | string | Price per unit | `$` prefix on some rows, negatives, 50% null |
| `discount` | string | Discount applied | Mix of fractions (`0.15`), percent strings (`"15%"`), bare percents (`13.1`), and outliers (`85.0`) |
| `payment_method` | string | Payment channel | 17 unique values across 5 real methods (case) |
| `delivery_status` | string | Order status | 6 values + nulls + `"delayed"` lowercase |
| `return_flag` | string | Was item returned | Mix of `True/False`, `Yes/No`, `0/1`, nulls |
| `region` | string | India region (N/S/E/W/C) | 15 unique values across 5 regions (case) |
| `customer_since` | string | First purchase date | Mixed formats, 13% null |
| `customer_segment` | string | Existing segment label | Truncations (`Prem`, `Stan`, `Budg`), case, nulls |

---

## 3. Cleaning rules

Every rule is implemented in `build_clean_rfm.py`. The script is seeded (`RANDOM_SEED = 42`) so re-running produces identical outputs.

| Field | Rule | Rationale |
|---|---|---|
| `order_id` | Keep first occurrence on duplicates → 4 dups removed → 496 rows | Duplicate IDs are clearly entry artifacts; first-write semantics preserve order timestamps. |
| `order_date` / `customer_since` | Cascade through 7 explicit formats. For ambiguous `MM/DD` vs `DD/MM`, use the "first segment > 12 must be a day" heuristic. Output ISO `YYYY-MM-DD`. | Pandas' default mixed-format parser silently corrupts ambiguous dates; explicit cascade is auditable. |
| `product_category` | Lowercase → Title Case · `"Electron"` → Electronics · `"Home"` → Home & Kitchen | Truncations would create phantom categories and dilute revenue by-category math. |
| `unit_price_usd` | Strip `$` and `,`. Negative → null. Then impute remaining nulls with **category median**. | Negatives are clearly invalid (price floor is 0). Median preserves per-category distribution shape; mean would skew on luxury outliers. 251 rows imputed (~50% of the dataset). |
| `unit_price_inr` | `unit_price_usd × 83.50` | INR anchor; see §4. |
| `discount` | `"15%"` → 0.15 · `15.0` → 0.15 · `0.15` → 0.15. Cap at **0.95**. Missing → 0.0. | Three input forms unified to fraction. Cap prevents the `85.0` outlier from producing negative revenue after `(1 − discount)`. |
| `net_revenue_inr` (derived) | `quantity × unit_price_inr × (1 − discount)` | Standard net-revenue formula. Used everywhere downstream. |
| `payment_method` | Lowercase → Title Case. `"upi"` → `UPI`. | Standard categorical hygiene; UPI is an acronym. |
| `delivery_status` | Lowercase → Title Case. Null → `Unknown`. `"delayed"` → `Delayed`. | Keep nulls visible as their own bucket so downstream charts don't silently drop them. |
| `return_flag` | `{True, "Yes", "1", 1}` → `True`; everything else → `False` (including null) | Conservative: absence of evidence treated as no return. Sensitivity flagged in INSIGHTS_REPORT.md. |
| `region` | Lowercase → Title Case. Null → `Unknown`. | — |
| `customer_segment` | `Prem` → Premium · `Stan` → Standard · `Budg` → Budget. Null → `Unknown`. | Truncations are obvious data-entry bugs. |
| `customer_since` | After format parsing, backfill missing with that customer's earliest `order_date`. | "First purchase" is a derivable fact; no need to lose the row. 65 values backfilled. |

**Rows dropped after cleaning**: 4 (duplicate `order_id` only). Every other row is recovered through imputation.

---

## 4. INR conversion

| | |
|---|---|
| **Anchor rate** | 1 USD = ₹83.50 |
| **Anchor period** | 2024-Q4 average (RBI reference) |
| **Treatment** | Fixed rate applied to all rows regardless of `order_date` |
| **Why fixed?** | Dataset spans 2022–2024; a single anchor keeps period-over-period revenue comparisons clean. Production reporting would use month-end FX. |

Both `unit_price_usd` (raw) and `unit_price_inr` (derived) appear in the cleaned CSV so the analyst can swap the rate without re-running cleaning.

---

## 5. Cleaned schema — `data/clean/transactions_clean.csv`

| # | Column | Type | Example |
|---|---|---|---|
| 1 | `order_id` | string | `ORD-00001` |
| 2 | `customer_id` | string | `CUS-0056` |
| 3 | `order_date` | ISO date | `2022-10-22` |
| 4 | `product_category` | category (7) | `Sports` |
| 5 | `product_name` | string | `Cricket Bat` |
| 6 | `quantity` | int | `9` |
| 7 | `unit_price_usd` | float | `797.21` |
| 8 | `unit_price_inr` | float | `66567.04` |
| 9 | `discount` | float [0, 0.95] | `0.798` |
| 10 | `net_revenue_inr` | float | `120,989.74` |
| 11 | `payment_method` | category (5) | `UPI` |
| 12 | `delivery_status` | category | `Delivered` |
| 13 | `return_flag` | bool | `False` |
| 14 | `region` | category (5) | `East` |
| 15 | `customer_since` | ISO date | `2023-06-12` |
| 16 | `customer_segment` | category | `Budget` |

---

## 6. RFM scoring — `data/clean/customer_rfm_scores.csv`

### 6.1 Recency / Frequency / Monetary

| | Definition |
|---|---|
| **Recency (R)** | `(max(order_date in dataset) − customer's last order_date).days`. Anchor date = **2024-12-31**. |
| **Frequency (F)** | Count of unique `order_id` for the customer. |
| **Monetary (M)** | Sum of `net_revenue_inr` for the customer. |

### 6.2 Quintile scoring

- Each of R, F, M is binned into 5 quantiles → 1–5 score.
- **R is inverted**: smaller recency in days → score 5 (most recent buyer is best).
- Ties are broken by `rank(method="first")` so the score split is deterministic given the seed.
- `rfm_score` = concatenated string, e.g. `"544"`.

### 6.3 Tier mapping (priority order — first match wins)

| Tier | Rule | Business meaning |
|---|---|---|
| **Champions** | R ≥ 4 & F ≥ 4 & M ≥ 4 | Recent, frequent, high-spend. Protect at all costs. |
| **Loyal** | F ≥ 4 & M ≥ 3 | Repeat customers; some may be drifting on recency. |
| **At Risk** | R ≤ 2 & F ≥ 3 | Were active, gone quiet — highest-ROI re-engagement target. |
| **New** | R ≥ 4 & F ≤ 2 | Recent first-time buyers; convert to repeat. |
| **Lost** | R ≤ 2 & F ≤ 2 | Inactive low-frequency — deprioritise. |
| **Potential** | Everything else | Mid-tier with no strong signal yet. |

### 6.4 Output columns

| Column | Type | Example |
|---|---|---|
| `customer_id` | string | `CUS-0056` |
| `recency_days` | int | `91` |
| `frequency` | int | `4` |
| `monetary_inr` | float | `1,892,433.21` |
| `r_score`, `f_score`, `m_score` | int (1–5) | `5`, `4`, `4` |
| `rfm_score` | string | `"544"` |
| `rfm_tier` | category (6) | `Champions` |
| `first_order_date` | ISO date | `2022-03-14` |
| `last_order_date` | ISO date | `2024-10-01` |

---

## 7. Reproducing the outputs

```bash
cd 3_Ecommerce
python build_clean_rfm.py
# → data/clean/transactions_clean.csv     (496 rows)
# → data/clean/customer_rfm_scores.csv    (185 rows)
# → data/clean/_summary_stats.json         (machine-readable KPIs)
```

The script is single-file, depends only on `pandas` + `numpy`, seeds randomness, and prints all KPIs to stdout. Re-running on the same raw input produces byte-identical CSVs.
