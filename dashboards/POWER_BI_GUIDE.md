# Power BI Build Guide — BrightCart RFM Dashboard

A step-by-step recipe to rebuild the three dashboard pages (`screenshots/dashboard_01..03.png`) inside Power BI Desktop. Follows the exact data model, DAX, and visual layout used to produce the embedded preview images.

> **Time to build:** ~90 minutes from a clean Power BI Desktop install.
> **Inputs:** the two CSVs in `data/clean/` produced by `build_clean_rfm.py`.
> **Output:** `dashboards/BrightCart_RFM.pbix` (commit this file once you build it).

---

## 0 · Before you start

| | |
|---|---|
| Power BI Desktop version | **Latest free release** ([download](https://powerbi.microsoft.com/desktop/)) |
| Theme | File → Switch Theme → **Default** (the screenshots use defaults so your build will visually match) |
| Page size | View → Page Size → **16:9** (1280 × 720) |
| Canvas background | View → Theme → Customize → Page → Wallpaper → `#F3F2F1` |

---

## 1 · Load the data (10 min)

1. **Home → Get Data → Text/CSV**.
2. Pick `data/clean/transactions_clean.csv`. In the preview window, click **Transform Data**.
3. In Power Query Editor:
   - Right-click `order_date` → **Change Type → Date**.
   - Same for `customer_since`.
   - Right-click `return_flag` → **Change Type → True/False**.
   - Confirm `quantity` is **Whole Number**, `unit_price_usd` / `unit_price_inr` / `discount` / `net_revenue_inr` are **Decimal Number**.
   - Rename the query to **`Transactions`**.
4. **Home → New Source → Text/CSV** → `data/clean/customer_rfm_scores.csv`.
   - Set `recency_days`, `frequency`, `r_score`, `f_score`, `m_score` → **Whole Number**.
   - Set `monetary_inr` → **Decimal Number**.
   - Set both date columns → **Date**.
   - Rename query to **`RFM`**.
5. **Close & Apply**.

---

## 2 · Build the data model (5 min)

Go to the **Model** view (left sidebar).

1. Drag `RFM[customer_id]` onto `Transactions[customer_id]`.
   - Cardinality: **One to Many (1 : *)**
   - Cross filter direction: **Both** *(needed because some visuals filter Transactions from the RFM tier slicer)*
   - Make this relationship **Active**.
2. Create a separate **Date** dimension (optional but recommended):
   - **Modeling → New Table**:
     ```dax
     DimDate =
         CALENDAR( DATE(2022,1,1), DATE(2024,12,31) )
     ```
   - Add columns:
     ```dax
     Year         = YEAR( DimDate[Date] )
     Month        = FORMAT( DimDate[Date], "yyyy-MM" )
     MonthSort    = YEAR(DimDate[Date])*100 + MONTH(DimDate[Date])
     ```
   - Mark as date table: **Table tools → Mark as Date Table → Date**.
   - Relate `DimDate[Date]` → `Transactions[order_date]` (1 : *, single direction).

---

## 3 · Core DAX measures (15 min)

Create a new measure table for tidiness: **Home → Enter Data → Name = `_Measures` → Load**. Hide its placeholder column. Add the measures below into `_Measures`.

### KPI measures

```dax
Total Revenue (INR) =
    SUM( Transactions[net_revenue_inr] )

Total Revenue (Cr) =
    DIVIDE( [Total Revenue (INR)], 10000000 )

Total Revenue (L) =
    DIVIDE( [Total Revenue (INR)], 100000 )

Total Orders =
    DISTINCTCOUNT( Transactions[order_id] )

Active Customers =
    DISTINCTCOUNT( Transactions[customer_id] )

AOV (INR) =
    DIVIDE( [Total Revenue (INR)], [Total Orders] )

AOV (L) =
    DIVIDE( [AOV (INR)], 100000 )

Return Count =
    CALCULATE( COUNTROWS( Transactions ),
               Transactions[return_flag] = TRUE )

Return Rate % =
    DIVIDE( [Return Count], COUNTROWS( Transactions ) ) * 100
```

### RFM tier measures

```dax
Tier Customers =
    DISTINCTCOUNT( RFM[customer_id] )

Tier Revenue (INR) =
    SUM( RFM[monetary_inr] )

Tier Revenue (Cr) =
    DIVIDE( [Tier Revenue (INR)], 10000000 )

Tier % of Customers =
    DIVIDE(
        [Tier Customers],
        CALCULATE( DISTINCTCOUNT( RFM[customer_id] ), ALL( RFM ) )
    ) * 100

Tier % of Revenue =
    DIVIDE(
        [Tier Revenue (INR)],
        CALCULATE( SUM( RFM[monetary_inr] ), ALL( RFM ) )
    ) * 100

Champions Revenue Share =
    CALCULATE(
        [Tier % of Revenue],
        RFM[rfm_tier] = "Champions"
    )
```

### Trend & discount measures

```dax
Monthly Revenue (L) =
    DIVIDE(
        CALCULATE( [Total Revenue (INR)], DimDate ),
        100000
    )

Discount Bucket =
    SWITCH( TRUE(),
        Transactions[discount] <= 0.10, "≤10%",
        Transactions[discount] <= 0.30, "10–30%",
        Transactions[discount] <= 0.50, "30–50%",
        ">50%"
    )
-- Add this as a calculated column on Transactions, not a measure.
```

---

## 4 · Page 1 — Executive Overview (15 min)

Add a new page → rename **Executive**. Layout matches `screenshots/dashboard_01_executive.png`.

### Title block (top)
- Text box at top-left: **"Executive Overview"** (font 28, bold, dark).
- Below it, smaller text: `Period: Jan 2022 – Dec 2024  ·  Currency: INR (1 USD = ₹83.50)`.
- Add a thin horizontal divider (Insert → Shape → Line) under the title in colour `#118DFF`.

### KPI tile row (4 cards across the top)

For each card: **Insert → Card visual**.

| Position | Field | Display label | Format |
|---|---|---|---|
| Left | `[Total Revenue (Cr)]` | "Total Revenue" | `₹0.00 "Cr"` |
| | `[Total Orders]` | "Orders (deduped)" | `0` |
| | `[Active Customers]` | "Unique Customers" | `0` |
| Right | `[Return Rate %]` | "Return Rate" | `0.0"%"` |

Style each card:
- Background: white.
- Add a left-edge accent line (Insert → Shape → Rectangle, width 5 px, colour: Blue / Deep Blue / Green / Orange respectively).
- Title style: font 11, grey `#605E5C`.
- Data label: font 32, bold, dark `#252423`.

### Monthly Revenue Trend (full-width line)
- **Insert → Line chart**.
- Axis: `DimDate[Month]`.
- Values: `[Monthly Revenue (L)]`.
- Line color: `#118DFF`. Markers ON.
- Add a constant line (**Format → Analytics → Average line**) for visual reference.

### Revenue by Category (horizontal bar, bottom-left)
- **Insert → Clustered bar chart**.
- Axis: `Transactions[product_category]`.
- Values: `[Total Revenue (L)]`.
- Sort: descending by value.
- Color: solid `#9FBDE2` for all bars, override top bar to `#118DFF` (use *Conditional formatting → Format by rules*).
- Data labels: ON, format `₹0.0"L"`.

### Return Rate by Category (horizontal bar, bottom-right)
- Same as above with `[Return Rate %]` on x-axis.
- **Conditional color** by value:
  - ≥ 52 → `#C92D39`
  - 48–52 → `#E66C37`
  - < 48 → `#1B8A5A`

### Footer
Text box at the bottom-left:
> *Source: 03_ecommerce_customer_transactions.csv (synthetic). Anchor date: 2024-12-31. Built with Power BI Desktop.*

---

## 5 · Page 2 — Customer Segments (15 min)

New page → **Customer Segments**.

### KPI tiles (top 4)
Use card visuals, each filtered to a single RFM tier:

| Card | Filter | Value | Subtitle |
|---|---|---|---|
| Loyal | `RFM[rfm_tier] = "Loyal"` | `[Tier Revenue (Cr)]` | `[Tier % of Revenue] & "% of revenue"` |
| Champions | `RFM[rfm_tier] = "Champions"` | `[Tier Revenue (Cr)]` | `"30.1% of revenue"` |
| Potential | `RFM[rfm_tier] = "Potential"` | `[Tier Revenue (Cr)]` | — |
| Lost | `RFM[rfm_tier] = "Lost"` | `[Tier Revenue (Cr)]` | — |

Each card gets a left-stripe in its tier color (use the `TIER_COLORS` map in `build_dashboard.py`).

### Donut — Revenue Share by Tier
- **Insert → Donut chart**.
- Legend: `RFM[rfm_tier]`.
- Values: `[Tier Revenue (INR)]`.
- Detail labels: **Percent of total**.
- Inner radius: 60%.
- Title: "Revenue Share by RFM Tier".

### Clustered column — % of Customers vs % of Revenue
- **Insert → Clustered column chart**.
- Axis: `RFM[rfm_tier]` (sort by custom: Champions, Loyal, Potential, New, At Risk, Lost — use a sort-order column).
- Values: `[Tier % of Customers]` (light blue) + `[Tier % of Revenue]` (Power BI blue).
- Data labels: ON.

### Heatmap — Tier × Region (Matrix visual)
- **Insert → Matrix**.
- Rows: `RFM[rfm_tier]`.
- Columns: `Transactions[region]`.
- Values: `[Tier Customers]`.
- **Format → Cell elements → Background color → ON**, format by **Color scale** white → `#118DFF`.

### Recency vs Frequency Scatter
- **Insert → Scatter chart**.
- X axis: `RFM[recency_days]`.
- Y axis: `RFM[frequency]`.
- Size: `RFM[monetary_inr]`.
- Legend: `RFM[rfm_tier]` (assign per-series colors matching `TIER_COLORS`).

---

## 6 · Page 3 — Products & Regions (15 min)

New page → **Products & Regions**.

### KPI tiles
1. **Top Category** — Card visual: TOPN-style measure or simply the top entry from a sorted bar (manually set title).
2. **Highest Return Category** — Same approach, color stripe `#C92D39`.
3. **Top Region by Revenue**.
4. **Discount Bands Analysed** — Static card with value `4`.

### Revenue by Category — bar
- **Clustered column chart**, axis `Transactions[product_category]`, values `[Total Revenue (L)]`.
- Sort descending; highlight top bar `#118DFF`.

### Return Rate Heatmap — Category × Region
- **Matrix visual**.
- Rows: `Transactions[product_category]`.
- Columns: `Transactions[region]`.
- Values: `[Return Rate %]`.
- Conditional formatting → Background → Color scale: green `#1B8A5A` → yellow `#FFB900` → red `#C92D39`.

### Discount Depth — AOV vs Return Rate (combo chart)
- **Insert → Line and Clustered Column chart**.
- Shared axis: `Transactions[Discount Bucket]` (use the calculated column from §3).
- Column values: `[AOV (L)]`.
- Line values: `[Return Rate %]`.
- Set line color `#C92D39`, column color `#118DFF`.
- Data labels: ON for both.

### Revenue Share by Region — donut
- **Donut chart**, legend `Transactions[region]`, values `[Total Revenue (L)]`.

---

## 7 · Cross-page interactivity (5 min)

Add a **page-level slicer** on each page (e.g., a year slicer from `DimDate[Year]`). For the Customer Segments page, add an additional RFM tier slicer so a stakeholder can drill into one segment at a time.

For each visual:
- **Format → Edit Interactions** → set the heatmap and bar charts to *cross-filter* one another. Default settings usually work; turn off the donut's interaction with itself.

---

## 8 · Publish & export (10 min)

1. **File → Save as** → `dashboards/BrightCart_RFM.pbix` inside your repo.
2. (Optional) **File → Publish → My Workspace** to push to Power BI Service for a shareable link.
3. **File → Export → Export to PDF** → `dashboards/BrightCart_RFM_dashboard.pdf` if you want a static fallback in the repo.
4. For README screenshots: **View → Page View → Actual Size**, then press the Snipping Tool / Print Screen for each page. Save as `screenshots/dashboard_0X_*.png` (replacing the Python-rendered placeholders).
5. Commit and push:
   ```bash
   git add dashboards/ screenshots/
   git commit -m "Add Power BI dashboard (.pbix + screenshots)"
   git push
   ```

---

## 9 · Quality checklist before you call it done

- [ ] Three pages, each in 16:9 with consistent header / footer.
- [ ] KPI tiles in INR with units (₹ Cr / ₹ L / %).
- [ ] All 6 RFM tiers visible in the donut + scatter legend.
- [ ] Return rate heatmap uses a diverging color scale (green → red).
- [ ] Discount combo chart has both axes labeled with the right units.
- [ ] Page footer notes the synthetic-data caveat on Page 1.
- [ ] Cross-filtering works between the donut and the heatmap on Page 2.
- [ ] `.pbix` saved into the repo and pushed to GitHub.

---

## 10 · Why this layout

| Choice | Reason |
|---|---|
| KPI strip first | Recruiter / stakeholder scan: 4 numbers in 5 seconds. |
| Monthly trend full width | Seasonality is the second question every BI viewer asks. |
| Donut + grouped column on Customer page | Donut answers *how big*; grouped column answers *how skewed* (customer count vs revenue contribution). |
| Heatmap on Products page | Surfaces the 65–71% return-rate outliers immediately. |
| Combo chart on discount | Bar = effect on AOV, line = effect on returns — two stories on one canvas. |
| INR formatting throughout | Localizes the project for an India-targeted resume. |

This layout matches the Python-rendered preview in `screenshots/`, so if you ever rebuild in Tableau or Looker, the structure is portable.
