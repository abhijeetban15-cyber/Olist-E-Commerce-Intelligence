# E-Commerce Sales & Customer Intelligence Dashboard (Olist Brazil)

An end-to-end, interview-ready Data Analytics & Business Intelligence platform built on the **Brazilian E-Commerce Public Dataset by Olist** using **Python, Pandas, NumPy, SQLite, Plotly, and Streamlit**.

---

## 1. Project Overview

This project transforms raw multi-table marketplace CSVs into a validated relational SQLite warehouse, runs 17 analytical SQL queries, computes customer-level RFM segmentation, conducts exploratory data analysis (EDA), and serves a 6-page interactive Streamlit dashboard with live CSV upload, schema validation, data quality auditing, and downloadable reports.

**Core Design Principle — Data Integrity:** Missing timestamps, missing product metadata, and unreviewed orders are never silently fabricated or imputed with synthetic values. Every cleaning step is logged into an explicit Data Quality Report (`reports/data_quality_report.json` & `reports/data_quality_report.md`).

---

## 2. Business Problem

Marketplace operators face four interconnected analytical questions:

1. **Revenue & Growth:** What drives GMV, Average Order Value (AOV), seasonal spikes, and payment preferences?
2. **Merchandising:** Which product categories and SKUs generate the majority of revenue (Pareto concentration) vs. freight drag?
3. **Retention & CLV:** How severe is one-time buyer churn, and which customer segments warrant retention investment?
4. **Logistics & CX:** How do regional transit times and delivery delays affect customer review scores?

---

## 3. Dataset Description

Uses the 9 official tables of the **Olist Brazilian E-Commerce Dataset** (`data/raw/`):

| File                                      | Description                                                                    |  Raw Rows |
| ----------------------------------------- | ------------------------------------------------------------------------------ | --------: |
| `olist_orders_dataset.csv`              | Order lifecycle timestamps & status (`order_id`, `customer_id`)            |    99,441 |
| `olist_order_items_dataset.csv`         | Line-item prices, freight, product & seller links                              |   112,650 |
| `olist_order_payments_dataset.csv`      | Payment method, installments & payment value                                   |   103,886 |
| `olist_order_reviews_dataset.csv`       | Customer review scores (1–5) & comments                                       |    99,224 |
| `olist_customers_dataset.csv`           | Order-level `customer_id` & true `customer_unique_id`                      |    99,441 |
| `olist_products_dataset.csv`            | Category names & physical product dimensions                                   |    32,951 |
| `olist_sellers_dataset.csv`             | Seller locations (`seller_id`, city, state, zip prefix)                      |     3,095 |
| `olist_geolocation_dataset.csv`         | Brazilian zip-prefix lat/lng coordinates (deduplicated to 19,015 zip prefixes) | 1,000,163 |
| `product_category_name_translation.csv` | Portuguese-to-English product category mapping                                 |        71 |

> **Important Olist Data Modeling Note:** `customer_id` in `olist_orders_dataset.csv` is generated *per order*. True customer identity across repeat orders requires joining on `customer_unique_id`.

---

## 4. Architecture

```mermaid
flowchart LR
    A["Raw Olist CSVs / Streamlit Upload"] --> B["Schema Validator & Cleaner (src/data_processing.py)"]
    B --> C["Data Quality Report (JSON / MD)"]
    B --> D["Analytical Star Schema (data/processed/*.csv)"]
    D --> E["SQLite Warehouse (data/processed/olist_ecommerce.db)"]
    E --> F["17 Business SQL Queries (sql/business_queries.sql)"]
    D --> G["RFM Segmentation (src/rfm_segmentation.py)"]
    D --> H["EDA & Dynamic Insights (src/eda.py, src/insights.py)"]
    F --> I["6-Page Streamlit Dashboard (dashboard/app.py)"]
    G --> I
    H --> I
```

### Folder Structure

```text
E-commerce Data Analytics/
├── .streamlit/
│   └── config.toml                          # Streamlit theme configuration
├── data/
│   ├── raw/                                 # Official Olist CSV files
│   └── processed/                           # Cleaned star-schema CSVs, RFM & SQLite DB
├── dashboard/
│   ├── app.py                               # Multi-page Streamlit entrypoint & global filters
│   ├── utils.py                             # Caching, CSS KPI cards & live CSV upload handler
│   └── pages/
│       ├── 1_executive_overview.py          # KPIs, revenue/status/payment trends, DQ audit
│       ├── 2_sales_analytics.py             # MoM growth, AOV vs freight, heatmap, SQL explorer
│       ├── 3_product_analytics.py           # Top SKUs, Pareto curve, price vs review bubble
│       ├── 4_customer_analytics.py          # RFM segments, scatter, review scores, playbook
│       ├── 5_regional_analytics.py          # Brazil geo map, state SLA, delay vs review impact
│       └── 6_business_insights.py           # Dynamic 4-part executive insights & downloads
├── notebooks/
│   └── 01_olist_exploratory_data_analysis.ipynb  # Executed EDA & SQL verification notebook
├── reports/
│   ├── data_quality_report.md / .json       # Schema, duplicates, missing & integrity audit
│   ├── rfm_segmentation_methodology.md      # RFM scoring rules & observed distribution
│   ├── sql_query_results_summary.md         # Summary of all 17 SQL query outputs
│   ├── business_insights.md                 # Structured findings & recommendations
│   └── sql_outputs/                         # Exported CSV results for each SQL query
├── sql/
│   ├── schema.sql                           # Relational DDL + analytical indexes
│   └── business_queries.sql                 # 17 tagged business intelligence SQL queries
├── src/
│   ├── config.py                            # Central paths & expected schemas
│   ├── download_data.py                     # Automated Olist dataset fetcher
│   ├── data_processing.py                   # Validation, cleaning & star-schema builder
│   ├── database.py                          # SQLite loader & SQL query runner
│   ├── rfm_segmentation.py                  # Customer RFM scoring & segmentation
│   ├── eda.py                               # KPI calculators & Plotly chart builders
│   ├── insights.py                          # Data-driven 4-part business insights engine
│   └── pipeline.py                          # End-to-end orchestrator CLI
├── tests/
│   └── test_pipeline.py                     # Pytest suite (unit + DB + Streamlit AppTest)
├── requirements.txt
└── README.md
```

---

## 5. Technologies

- **Language:** Python 3.12
- **Data Manipulation:** Pandas, NumPy
- **Database & Querying:** SQLite (`sqlite3`), CTEs, Window Functions (`LAG`, `SUM() OVER ()`)
- **Visualization:** Plotly Express & Graph Objects
- **Web Application:** Streamlit (`st.navigation`, `st.file_uploader`, `AppTest`)
- **Testing & Notebooks:** Pytest, Jupyter (`nbformat`, `ipykernel`)
- **Version Control:** Git

---

## 6. Installation & Quickstart

```bash
# 1. Clone repository & enter workspace
git clone <your-repo-url>
cd "E-commerce Data Analytics"

# 2. Create & activate virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download the official Olist dataset into data/raw/
python -m src.download_data

# 5. Run the full ETL, SQLite build, SQL queries, RFM, and Insights pipeline
python -m src.pipeline

# 6. Launch the 6-page Streamlit dashboard
streamlit run dashboard/app.py
```

**Run Automated Tests:**

```bash
pytest -v
```

---

## 7. SQL Examples

All 17 analytical queries live in [sql/business_queries.sql](sql/business_queries.sql) and execute against [sql/schema.sql](sql/schema.sql).

### Example 1: Monthly Revenue & MoM Growth (`q02_monthly_revenue_trend`)

```sql
WITH monthly AS (
    SELECT
        order_purchase_month AS month,
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT customer_unique_id) AS unique_customers,
        ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_revenue,
        ROUND(AVG(payment_total), 2) AS avg_order_value
    FROM fact_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY order_purchase_month
)
SELECT
    month,
    total_orders,
    total_revenue,
    avg_order_value,
    ROUND(
        ((total_revenue - LAG(total_revenue) OVER (ORDER BY month)) * 100.0)
        / NULLIF(LAG(total_revenue) OVER (ORDER BY month), 0),
        2
    ) AS mom_revenue_growth_pct
FROM monthly
ORDER BY month;
```

### Example 2: Repeat Purchase Rate on True Customer ID (`q10_repeat_purchase_rate`)

```sql
WITH customer_orders AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT order_id) AS order_count,
        SUM(COALESCE(payment_total, 0)) AS total_spend
    FROM fact_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY customer_unique_id
)
SELECT
    COUNT(*) AS total_unique_customers,
    SUM(CASE WHEN order_count = 1 THEN 1 ELSE 0 END) AS one_time_customers,
    SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS repeat_purchase_rate_pct
FROM customer_orders;
```

### Example 3: Delivery Delay Impact on Review Score (`q15_delivery_delay_vs_review_score`)

```sql
WITH bucketed AS (
    SELECT
        review_score,
        CASE
            WHEN delivery_delay_days <= 0 THEN '1. Early / On-Time'
            WHEN delivery_delay_days <= 3 THEN '2. 1-3 Days Late'
            WHEN delivery_delay_days <= 7 THEN '3. 4-7 Days Late'
            ELSE '4. >7 Days Late'
        END AS delay_bucket
    FROM fact_orders
    WHERE order_status = 'delivered'
      AND delivery_delay_days IS NOT NULL
      AND review_score IS NOT NULL
)
SELECT
    delay_bucket,
    COUNT(*) AS order_count,
    ROUND(AVG(review_score), 2) AS avg_review_score,
    ROUND(SUM(CASE WHEN review_score = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS one_star_rate_pct
FROM bucketed
GROUP BY delay_bucket
ORDER BY delay_bucket;
```

---

## 8. Dashboard Pages & Screenshots Walkthrough

Launch `streamlit run dashboard/app.py` to explore all six pages with shared sidebar **CSV Upload**, **Date Range Filter**, **Category Filter**, and **Order Status Filter**.

All dashboard screenshots are stored in the project's `images/` directory. The relative paths below work in GitHub and when viewing the README locally.

### 1. Executive Overview

5 KPI cards (GMV, Total Orders, Unique Customers, AOV, Avg Review & SLA), Monthly Revenue & Orders trend, Order Status breakdown, Top 10 Categories, Payment Share donut, Data Quality Audit table, and CSV/JSON/MD downloads.

![Executive Overview - KPI cards and sales overview](<images/Screenshot%202026-12-07%20001201.png>)

![Executive Overview - additional dashboard view](<images/Screenshot%202026-12-07%20001218.png>)

### 2. Sales Analytics

MoM Revenue Growth %, AOV vs Freight trend, Day-of-Week × Hour Activity Heatmap, Credit Card Installments vs Ticket Size, plus an **Interactive SQL Explorer** running all 17 SQLite queries live.

![Sales Analytics - revenue and order trends](<images/Screenshot%202026-12-07%20001230.png>)

![Sales Analytics - SQL explorer and additional analysis](<images/Screenshot%202026-12-07%20001245.png>)

### 3. Product Analytics

Top 10 SKUs by Revenue & Units Sold, Category Revenue Pareto curve, Price vs Review Score bubble plot, and searchable Category Scorecard.

![Product Analytics - product performance](<images/Screenshot%202026-12-07%20001258.png>)

![Product Analytics - category analysis](<images/Screenshot%202026-12-07%20001308.png>)

### 4. Customer Analytics

RFM Segmentation (`Champions`, `Loyal Customers`, `New Customers`, `Potential Loyalists`, `Needs Attention`, `At-Risk Customers`, `Lost Customers`), Recency vs Spend scatter, Review Score distribution, and Retention Playbook downloads.

![Customer Analytics - RFM segmentation](<images/Screenshot%202026-12-07%20001322.png>)

![Customer Analytics - customer behavior](<images/Screenshot%202026-12-07%20001335.png>)

### 5. Regional Analytics

Brazil Geographic Revenue Map, Top 15 States by Revenue, Delivery Delay Rate & Transit Time by State, Delivery Delay vs Review Score cliff, and State Scorecard.

![Regional Analytics - geographic revenue](<images/Screenshot%202026-12-07%20001349.png>)

![Regional Analytics - delivery performance by state](<images/Screenshot%202026-12-07%20001401.png>)

### 6. Business Insights

Dynamically computed 4-part strategic insights (Full Dataset or Filtered Slice) with Markdown export.

![Business Insights dashboard](<images/Screenshot%202026-12-07%20001510.png>)

> **Image folder:** `D:\CDAC\project\E-commerce Data Analytics\images\`
>
> Keep the `images` folder in the project root, at the same level as `README.md`. The README uses relative image paths so the screenshots render correctly on GitHub after the folder is pushed to the repository.

---

## 9. Key Business Insights (Observed Olist Data)

1. **Retention Deficit (`INS-01`):** Across **94,990** unique buyers (`customer_unique_id`), only **2,888 (3.04%)** placed 2+ orders (generating **5.66%** of valid revenue). Over **96.96%** are one-time buyers.
2. **Delivery Delay Satisfaction Cliff (`INS-02`):** Across **95,824** delivered, reviewed orders with timestamps, **7,661 (7.99%)** arrived late. On-time orders averaged **4.29/5.00** stars (**6.55%** 1-star rate), whereas late orders averaged **2.57/5.00** (**46.12%** 1-star rate, jumping to **68.63%** when >7 days late).
3. **Regional Concentration vs. Logistics Friction (`INS-03`):** **SP, RJ, and MG** generate **62.51%** of total revenue. Sao Paulo averages **8.8 days** delivery and **R$ 17.42** freight, whereas Alagoas (`AL`) suffers a **23.93%** late rate and **24.5-day** average transit.
4. **Category Pareto Concentration (`INS-04`):** Out of **74** categories, the top 5 generate **39.82%** of item revenue and **18** categories capture ~80% of sales, led by **Health Beauty** (`R$ 1,255,695.13`, `9,634` units).
5. **Installment Financing Power (`INS-05`):** Credit cards drive **78.47%** of payment value (Boleto **17.96%**). Single-installment card payments average **R$ 95.78**, while 6+ installment plans average **R$ 302.30** (**3.2x** higher ticket).
6. **Peak Seasonality (`INS-06`):** Black Friday month **2017-11** reached **R$ 1,172,639.23** across **7,423** orders — **70.0%** above the monthly median (`R$ 689,633.49`).

---