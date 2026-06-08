# Project Brief 03 — E-Commerce & Retail
## Customer Transaction Analysis & RFM Segmentation

---

### Business Problem

An online retail company has seen a plateau in repeat purchase rates despite growing first-order volumes. The growth team suspects that a large portion of their customer base makes a single purchase and never returns — but without structured analysis, they cannot identify who these customers are, which product categories are most affected, or what differentiates loyal buyers from one-time shoppers.

The business needs a data-driven customer segmentation to inform targeted re-engagement campaigns, category-specific promotions, and inventory planning. The marketing team has a limited budget and cannot afford to send blanket offers — they need to know precisely who to target and with what message.

> **Business Question:** Which customer segments generate the most long-term value, and which are at risk of churning — and how should marketing and promotions be allocated accordingly?

---

### Dataset Overview

**File:** `03_ecommerce_customer_transactions.csv`
**Rows:** ~500 | **Columns:** 14

| Column | Description |
|---|---|
| `order_id` | Unique order identifier (contains duplicates) |
| `customer_id` | Customer reference (repeat customers appear multiple times) |
| `order_date` | Date of order (mixed date formats) |
| `product_category` | Electronics / Clothing / Home & Kitchen / Books etc. (inconsistent case) |
| `product_name` | Specific product purchased |
| `quantity` | Units ordered |
| `unit_price_usd` | Price per unit ($12.99 / -12.99 / NaN — mixed formats, negatives, nulls) |
| `discount` | Discount applied (0.15 / "15%" / 85.0 — fraction, string, and invalid values) |
| `payment_method` | Credit Card / UPI / Net Banking etc. (inconsistent case/format) |
| `delivery_status` | Delivered / Pending / Shipped / Cancelled (8% missing) |
| `return_flag` | Whether item was returned (0/1/Yes/No/True/False — mixed types, nulls) |
| `region` | Geographic region (North / South / East / West / Central — inconsistent case) |
| `customer_since` | Date of first purchase (12% missing) |
| `customer_segment` | Premium / Standard / Budget / New (inconsistent, 10% missing) |

**Known Data Quality Issues (your job to fix these):**
- Duplicate `order_id` values across multiple rows
- `discount` column contains fractions (0.15), percentage strings ("15%"), and invalid values above 1 (e.g., 85.0)
- `unit_price_usd` contains dollar symbols, negative values, and nulls
- `return_flag` stored as integers, strings, and booleans with no consistent encoding
- `product_category` and `region` stored in inconsistent capitalisation (e.g., "ELECTRONICS", "electronics", "Electron")
- `customer_segment` truncated values (e.g., "Prem" instead of "Premium")

---

### Expected Deliverables

**1. Data Cleaning Report**
Document every transformation applied: duplicate removal, discount normalisation, price cleaning, return flag standardisation, and category consolidation.

**2. RFM Segmentation**
Calculate Recency, Frequency, and Monetary value for each customer and assign an RFM tier (Champions, Loyal, At Risk, Lost, New). This is the centrepiece of the project.

**3. Exploratory Data Analysis (EDA)**
Produce at least five analysis outputs covering:
- Revenue and order volume by product category and region
- Return rate by product category and payment method
- Customer distribution across RFM segments
- Average order value (AOV) by customer segment and region
- Discount usage vs. return rate (do discounted purchases return more?)

**4. Visualisation Dashboard or Report**
Build a stakeholder-facing output featuring:
- KPI tiles: total revenue, total orders, return rate, average AOV
- Bar chart: revenue by product category
- RFM segment distribution (donut or treemap)
- Line chart: monthly revenue trend
- Heatmap: return rate by category × region

**5. Insight & Recommendation Summary (1-page)**
A concise marketing brief: which segments to prioritise, which categories need attention, and one actionable campaign recommendation per segment.

---

### Key Questions to Answer

1. What percentage of customers are one-time buyers, and what is the cost of that in lost lifetime value?
2. Which product categories drive the highest revenue but also the highest return rates?
3. Which RFM segments represent the biggest re-engagement opportunity (high monetary value, declining recency)?
4. Are discounts increasing conversions but also increasing returns — i.e., are they net-positive or net-negative?
5. Which regions are underperforming on AOV, and could they be targeted with category-specific promotions?

---

### Suggested Tools & Approach

| Phase | Tool |
|---|---|
| Data cleaning & RFM calculation | Python (pandas) |
| Segmentation | Python or Excel |
| Visualisation | Power BI / Tableau / plotly |
| Report | Jupyter Notebook (HTML export) or Word |

---

### Resume Impact Statement (use this framing)

> *"Built an RFM segmentation model on 500 e-commerce transactions; identified that 34% of customers were one-time buyers contributing only 9% of total revenue, while the top Champions segment (12% of customers) drove 41% of revenue — enabling prioritised re-engagement spend."*

---

### Stretch Goals (to stand out further)

- Predict customer lifetime value (CLTV) using a simple linear model based on early purchase behaviour
- Build a product affinity matrix to identify cross-sell opportunities between categories
- Add a campaign ROI estimator: if 20% of At-Risk customers are re-engaged, what revenue uplift results?
