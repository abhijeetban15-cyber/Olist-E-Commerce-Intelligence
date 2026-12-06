-- Business Intelligence SQL Queries for Olist Brazilian E-Commerce Dataset
-- Each query is tagged with `-- name: <query_id> | <description>` for programmatic execution.

-- name: q01_total_orders_and_kpis | Overall Orders, Customers, Revenue, and AOV Summary
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_unique_id) AS unique_customers,
    SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_payment_revenue,
    ROUND(SUM(COALESCE(items_price_total, 0)), 2) AS total_items_revenue,
    ROUND(SUM(COALESCE(freight_total, 0)), 2) AS total_freight_revenue,
    ROUND(AVG(COALESCE(payment_total, 0)), 2) AS overall_avg_order_value,
    ROUND(AVG(review_score), 2) AS avg_review_score
FROM fact_orders;

-- name: q02_monthly_revenue_trend | Monthly Revenue, Orders, AOV, and MoM Growth %
WITH monthly AS (
    SELECT
        order_purchase_month AS month,
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT customer_unique_id) AS unique_customers,
        ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_revenue,
        ROUND(SUM(COALESCE(items_price_total, 0)), 2) AS product_revenue,
        ROUND(AVG(payment_total), 2) AS avg_order_value
    FROM fact_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY order_purchase_month
)
SELECT
    month,
    total_orders,
    unique_customers,
    total_revenue,
    product_revenue,
    avg_order_value,
    ROUND(
        CASE
            WHEN LAG(total_revenue) OVER (ORDER BY month) > 0
            THEN ((total_revenue - LAG(total_revenue) OVER (ORDER BY month)) * 100.0)
                 / LAG(total_revenue) OVER (ORDER BY month)
            ELSE NULL
        END,
        2
    ) AS mom_revenue_growth_pct
FROM monthly
ORDER BY month;

-- name: q03_order_status_breakdown | Order Count and Revenue by Order Status
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS order_share_pct,
    ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_payment_value,
    ROUND(AVG(COALESCE(payment_total, 0)), 2) AS avg_order_value
FROM fact_orders
GROUP BY order_status
ORDER BY order_count DESC;

-- name: q04_average_order_value_by_month | Monthly Average Order Value and Basket Size
SELECT
    order_purchase_month AS month,
    COUNT(DISTINCT order_id) AS valid_orders,
    ROUND(AVG(payment_total), 2) AS avg_order_value,
    ROUND(AVG(items_price_total), 2) AS avg_product_value,
    ROUND(AVG(freight_total), 2) AS avg_freight_value,
    ROUND(AVG(item_count), 2) AS avg_items_per_order
FROM fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
  AND payment_total IS NOT NULL
GROUP BY order_purchase_month
ORDER BY month;

-- name: q05_top_10_products_by_revenue | Top 10 Products by Total Sales Revenue
SELECT
    i.product_id,
    COALESCE(p.product_category_english_clean, 'Uncategorized') AS category,
    COUNT(*) AS units_sold,
    COUNT(DISTINCT i.order_id) AS order_count,
    ROUND(SUM(i.price), 2) AS total_product_revenue,
    ROUND(SUM(i.freight_value), 2) AS total_freight,
    ROUND(AVG(i.price), 2) AS avg_unit_price,
    ROUND(AVG(i.review_score), 2) AS avg_review_score
FROM fact_order_items i
LEFT JOIN dim_products p ON i.product_id = p.product_id
WHERE i.order_status NOT IN ('canceled', 'unavailable')
GROUP BY i.product_id, p.product_category_english_clean
ORDER BY total_product_revenue DESC
LIMIT 10;

-- name: q06_top_10_products_by_volume | Top 10 Products by Units Sold
SELECT
    i.product_id,
    COALESCE(p.product_category_english_clean, 'Uncategorized') AS category,
    COUNT(*) AS units_sold,
    COUNT(DISTINCT i.order_id) AS order_count,
    ROUND(SUM(i.price), 2) AS total_product_revenue,
    ROUND(AVG(i.price), 2) AS avg_unit_price,
    ROUND(AVG(i.review_score), 2) AS avg_review_score
FROM fact_order_items i
LEFT JOIN dim_products p ON i.product_id = p.product_id
WHERE i.order_status NOT IN ('canceled', 'unavailable')
GROUP BY i.product_id, p.product_category_english_clean
ORDER BY units_sold DESC
LIMIT 10;

-- name: q07_category_wise_sales | Category-Wise Sales, Units, Share %, and Review Score
WITH cat_sales AS (
    SELECT
        COALESCE(product_category_english_clean, 'Uncategorized') AS category,
        COUNT(*) AS units_sold,
        COUNT(DISTINCT order_id) AS order_count,
        COUNT(DISTINCT product_id) AS unique_products,
        ROUND(SUM(price), 2) AS total_revenue,
        ROUND(SUM(freight_value), 2) AS total_freight,
        ROUND(AVG(price), 2) AS avg_item_price,
        ROUND(AVG(review_score), 2) AS avg_review_score
    FROM fact_order_items
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY COALESCE(product_category_english_clean, 'Uncategorized')
)
SELECT
    category,
    units_sold,
    order_count,
    unique_products,
    total_revenue,
    total_freight,
    avg_item_price,
    avg_review_score,
    ROUND(total_revenue * 100.0 / SUM(total_revenue) OVER (), 2) AS revenue_share_pct
FROM cat_sales
ORDER BY total_revenue DESC;

-- name: q08_customer_spending_top_20 | Top 20 Unique Customers by Lifetime Spend
SELECT
    customer_unique_id,
    MAX(customer_state) AS customer_state,
    MAX(customer_city) AS customer_city,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_spend,
    ROUND(AVG(COALESCE(payment_total, 0)), 2) AS avg_order_value,
    MIN(order_purchase_date) AS first_purchase_date,
    MAX(order_purchase_date) AS last_purchase_date
FROM fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY customer_unique_id
ORDER BY total_spend DESC
LIMIT 20;

-- name: q09_customer_spending_tiers | Customer Spend Distribution Tiers
WITH customer_spend AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT order_id) AS order_count,
        SUM(COALESCE(payment_total, 0)) AS total_spend
    FROM fact_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY customer_unique_id
),
tiered AS (
    SELECT
        customer_unique_id,
        order_count,
        total_spend,
        CASE
            WHEN total_spend < 50 THEN '1. Under R$50'
            WHEN total_spend < 150 THEN '2. R$50 - R$149'
            WHEN total_spend < 300 THEN '3. R$150 - R$299'
            WHEN total_spend < 500 THEN '4. R$300 - R$499'
            ELSE '5. R$500+'
        END AS spend_tier
    FROM customer_spend
)
SELECT
    spend_tier,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(SUM(total_spend), 2) AS tier_revenue,
    ROUND(SUM(total_spend) * 100.0 / SUM(SUM(total_spend)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(total_spend), 2) AS avg_spend
FROM tiered
GROUP BY spend_tier
ORDER BY spend_tier;

-- name: q10_repeat_purchase_rate | Repeat vs One-Time Buyer Metrics (by customer_unique_id)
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
    ROUND(SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS repeat_purchase_rate_pct,
    ROUND(SUM(CASE WHEN order_count >= 2 THEN total_spend ELSE 0 END), 2) AS repeat_customer_revenue,
    ROUND(SUM(CASE WHEN order_count >= 2 THEN total_spend ELSE 0 END) * 100.0 / SUM(total_spend), 2) AS repeat_revenue_share_pct
FROM customer_orders;

-- name: q11_regional_sales_by_state | Regional Sales, Orders, AOV, and Freight by State
WITH state_agg AS (
    SELECT
        customer_state,
        MAX(customer_state_name) AS state_name,
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT customer_unique_id) AS unique_customers,
        ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_revenue,
        ROUND(AVG(COALESCE(payment_total, 0)), 2) AS avg_order_value,
        ROUND(AVG(COALESCE(freight_total, 0)), 2) AS avg_freight_cost
    FROM fact_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY customer_state
)
SELECT
    customer_state,
    state_name,
    total_orders,
    unique_customers,
    total_revenue,
    ROUND(total_revenue * 100.0 / SUM(total_revenue) OVER (), 2) AS revenue_share_pct,
    avg_order_value,
    avg_freight_cost
FROM state_agg
ORDER BY total_revenue DESC;

-- name: q12_top_cities_by_sales | Top 15 Cities by Total Sales Revenue
SELECT
    customer_city,
    customer_state,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_unique_id) AS unique_customers,
    ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_revenue,
    ROUND(AVG(COALESCE(payment_total, 0)), 2) AS avg_order_value
FROM fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY customer_city, customer_state
ORDER BY total_revenue DESC
LIMIT 15;

-- name: q13_payment_method_distribution | Payment Method Mix, Revenue Share, and Installments
SELECT
    p.payment_type,
    COUNT(*) AS payment_transactions,
    COUNT(DISTINCT p.order_id) AS order_count,
    ROUND(SUM(p.payment_value), 2) AS total_payment_value,
    ROUND(SUM(p.payment_value) * 100.0 / SUM(SUM(p.payment_value)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(p.payment_value), 2) AS avg_payment_value,
    ROUND(AVG(p.payment_installments), 2) AS avg_installments
FROM fact_payments p
JOIN fact_orders o ON p.order_id = o.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY p.payment_type
ORDER BY total_payment_value DESC;

-- name: q14_delivery_performance_by_state | Delivery Timeliness and Delays by State
SELECT
    customer_state,
    MAX(customer_state_name) AS state_name,
    COUNT(*) AS delivered_orders_with_dates,
    ROUND(AVG(actual_delivery_days), 2) AS avg_actual_delivery_days,
    ROUND(AVG(estimated_delivery_days), 2) AS avg_estimated_delivery_days,
    ROUND(AVG(delivery_delay_days), 2) AS avg_delay_vs_estimate_days,
    SUM(CASE WHEN is_late_delivery = 1 THEN 1 ELSE 0 END) AS late_orders,
    ROUND(AVG(is_late_delivery) * 100.0, 2) AS late_delivery_rate_pct,
    ROUND((1.0 - AVG(is_late_delivery)) * 100.0, 2) AS on_time_rate_pct
FROM fact_orders
WHERE order_status = 'delivered'
  AND actual_delivery_days IS NOT NULL
  AND is_late_delivery IS NOT NULL
GROUP BY customer_state
ORDER BY late_delivery_rate_pct DESC;

-- name: q15_delivery_delay_vs_review_score | Customer Review Score Impact by Delivery Delay Bucket
WITH bucketed AS (
    SELECT
        order_id,
        review_score,
        delivery_delay_days,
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
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(AVG(review_score), 2) AS avg_review_score,
    ROUND(SUM(CASE WHEN review_score = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS one_star_rate_pct,
    ROUND(SUM(CASE WHEN review_score >= 4 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS positive_review_pct
FROM bucketed
GROUP BY delay_bucket
ORDER BY delay_bucket;

-- name: q16_top_sellers_performance | Top 15 Sellers by Revenue, Orders, and Review Score
SELECT
    seller_id,
    MAX(seller_state) AS seller_state,
    MAX(seller_city) AS seller_city,
    COUNT(DISTINCT order_id) AS orders_fulfilled,
    COUNT(*) AS items_sold,
    COUNT(DISTINCT product_id) AS unique_products,
    ROUND(SUM(price), 2) AS total_product_revenue,
    ROUND(AVG(price), 2) AS avg_item_price,
    ROUND(AVG(review_score), 2) AS avg_review_score,
    ROUND(AVG(is_late_delivery) * 100.0, 2) AS late_delivery_rate_pct
FROM fact_order_items
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY seller_id
ORDER BY total_product_revenue DESC
LIMIT 15;

-- name: q17_day_of_week_order_patterns | Order Volume and Revenue by Day of Week
SELECT
    order_purchase_dow AS day_of_week,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(COALESCE(payment_total, 0)), 2) AS total_revenue,
    ROUND(AVG(COALESCE(payment_total, 0)), 2) AS avg_order_value
FROM fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY order_purchase_dow
ORDER BY total_orders DESC;
