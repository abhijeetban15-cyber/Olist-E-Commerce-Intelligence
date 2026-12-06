# SQL Business Query Execution Report

Total queries executed: **17**

## `q01_total_orders_and_kpis` — Overall Orders, Customers, Revenue, and AOV Summary
- Returned rows: **1**, columns: `['total_orders', 'unique_customers', 'delivered_orders', 'total_payment_revenue', 'total_items_revenue', 'total_freight_revenue', 'overall_avg_order_value', 'avg_review_score']`

| total_orders | unique_customers | delivered_orders | total_payment_revenue | total_items_revenue | total_freight_revenue | overall_avg_order_value | avg_review_score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 99441.0 | 96096.0 | 96478.0 | 16008872.12 | 13591643.7 | 2256599.44 | 160.99 | 4.09 |

## `q02_monthly_revenue_trend` — Monthly Revenue, Orders, AOV, and MoM Growth %
- Returned rows: **24**, columns: `['month', 'total_orders', 'unique_customers', 'total_revenue', 'product_revenue', 'avg_order_value', 'mom_revenue_growth_pct']`

| month | total_orders | unique_customers | total_revenue | product_revenue | avg_order_value | mom_revenue_growth_pct |
| --- | --- | --- | --- | --- | --- | --- |
| 2016-09 | 2 | 2 | 136.23 | 207.86 | 136.23 | nan |
| 2016-10 | 293 | 290 | 51657.53 | 44507.3 | 176.31 | 37819.35 |
| 2016-12 | 1 | 1 | 19.62 | 10.9 | 19.62 | -99.96 |
| 2017-01 | 787 | 753 | 137006.76 | 120098.27 | 174.09 | 698201.53 |
| 2017-02 | 1718 | 1693 | 283621.94 | 244959.35 | 165.09 | 107.01 |

## `q03_order_status_breakdown` — Order Count and Revenue by Order Status
- Returned rows: **8**, columns: `['order_status', 'order_count', 'order_share_pct', 'total_payment_value', 'avg_order_value']`

| order_status | order_count | order_share_pct | total_payment_value | avg_order_value |
| --- | --- | --- | --- | --- |
| delivered | 96478 | 97.02 | 15422461.77 | 159.85 |
| shipped | 1107 | 1.11 | 177213.96 | 160.08 |
| canceled | 625 | 0.63 | 143255.6 | 229.21 |
| unavailable | 609 | 0.61 | 126479.51 | 207.68 |
| invoiced | 314 | 0.32 | 69137.99 | 220.18 |

## `q04_average_order_value_by_month` — Monthly Average Order Value and Basket Size
- Returned rows: **24**, columns: `['month', 'valid_orders', 'avg_order_value', 'avg_product_value', 'avg_freight_value', 'avg_items_per_order']`

| month | valid_orders | avg_order_value | avg_product_value | avg_freight_value | avg_items_per_order |
| --- | --- | --- | --- | --- | --- |
| 2016-09 | 1 | 136.23 | 72.89 | 63.34 | 2.0 |
| 2016-10 | 293 | 176.31 | 153.47 | 23.61 | 1.18 |
| 2016-12 | 1 | 19.62 | 10.9 | 8.72 | 1.0 |
| 2017-01 | 787 | 174.09 | 152.6 | 21.4 | 1.21 |
| 2017-02 | 1718 | 165.09 | 142.58 | 22.47 | 1.13 |

## `q05_top_10_products_by_revenue` — Top 10 Products by Total Sales Revenue
- Returned rows: **10**, columns: `['product_id', 'category', 'units_sold', 'order_count', 'total_product_revenue', 'total_freight', 'avg_unit_price', 'avg_review_score']`

| product_id | category | units_sold | order_count | total_product_revenue | total_freight | avg_unit_price | avg_review_score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bb50f2e236e5eea0100680137654686c | Health Beauty | 195 | 187 | 63885.0 | 3721.1 | 327.62 | 4.22 |
| 6cdd53843498f92890544667809f1595 | Health Beauty | 156 | 151 | 54730.2 | 4363.79 | 350.83 | 4.32 |
| d6160fb7873f184099d9bc95e30376af | Computers | 35 | 35 | 48899.34 | 1426.84 | 1397.12 | 4.57 |
| d1c427060a0f73f6b889a5c7c61f2ac4 | Computers Accessories | 341 | 321 | 46916.51 | 13680.78 | 137.59 | 4.2 |
| 99a4788cb24856965c36a24e339b6058 | Bed Bath Table | 487 | 466 | 42938.66 | 8024.94 | 88.17 | 3.9 |

## `q06_top_10_products_by_volume` — Top 10 Products by Units Sold
- Returned rows: **10**, columns: `['product_id', 'category', 'units_sold', 'order_count', 'total_product_revenue', 'avg_unit_price', 'avg_review_score']`

| product_id | category | units_sold | order_count | total_product_revenue | avg_unit_price | avg_review_score |
| --- | --- | --- | --- | --- | --- | --- |
| aca2eb7d00ea1a7b8ebd4e68314663af | Furniture Decor | 527 | 431 | 37608.9 | 71.36 | 4.02 |
| 99a4788cb24856965c36a24e339b6058 | Bed Bath Table | 487 | 466 | 42938.66 | 88.17 | 3.9 |
| 422879e10f46682990de24d770e7f83d | Garden Tools | 484 | 352 | 26577.22 | 54.91 | 3.96 |
| 389d119b48cf3043d311335e499d9c6b | Garden Tools | 391 | 310 | 21390.69 | 54.71 | 4.13 |
| 368c6c730842d78016ad823897a372db | Garden Tools | 388 | 291 | 21056.8 | 54.27 | 3.92 |

## `q07_category_wise_sales` — Category-Wise Sales, Units, Share %, and Review Score
- Returned rows: **74**, columns: `['category', 'units_sold', 'order_count', 'unique_products', 'total_revenue', 'total_freight', 'avg_item_price', 'avg_review_score', 'revenue_share_pct']`

| category | units_sold | order_count | unique_products | total_revenue | total_freight | avg_item_price | avg_review_score | revenue_share_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Health Beauty | 9634 | 8800 | 2430 | 1255695.13 | 182152.27 | 130.34 | 4.15 | 9.31 |
| Watches Gifts | 5970 | 5604 | 1322 | 1198185.21 | 100107.26 | 200.7 | 4.03 | 8.88 |
| Bed Bath Table | 11097 | 9399 | 3022 | 1035964.06 | 204422.07 | 93.36 | 3.9 | 7.68 |
| Sports Leisure | 8590 | 7673 | 2850 | 979740.92 | 169170.43 | 114.06 | 4.12 | 7.26 |
| Computers Accessories | 7781 | 6654 | 1630 | 904322.02 | 146619.56 | 116.22 | 3.95 | 6.7 |

## `q08_customer_spending_top_20` — Top 20 Unique Customers by Lifetime Spend
- Returned rows: **20**, columns: `['customer_unique_id', 'customer_state', 'customer_city', 'total_orders', 'total_spend', 'avg_order_value', 'first_purchase_date', 'last_purchase_date']`

| customer_unique_id | customer_state | customer_city | total_orders | total_spend | avg_order_value | first_purchase_date | last_purchase_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0a0a92112bd4c708ca5fde585afaa872 | RJ | Rio De Janeiro | 1 | 13664.08 | 13664.08 | 2017-09-29 | 2017-09-29 |
| da122df9eeddfedc1dc1f5349a1a690c | RJ | Araruama | 2 | 7571.63 | 3785.82 | 2017-04-01 | 2017-04-01 |
| 763c8b1c9c68a0229c42c9fc6f662b93 | ES | Vila Velha | 1 | 7274.88 | 7274.88 | 2018-07-15 | 2018-07-15 |
| dc4802a71eae9be1dd28f5d788ceb526 | MS | Campo Grande | 1 | 6929.31 | 6929.31 | 2017-02-12 | 2017-02-12 |
| 459bef486812aa25204be022145caa62 | ES | Vitoria | 1 | 6922.21 | 6922.21 | 2018-07-25 | 2018-07-25 |

## `q09_customer_spending_tiers` — Customer Spend Distribution Tiers
- Returned rows: **5**, columns: `['spend_tier', 'customer_count', 'customer_share_pct', 'tier_revenue', 'revenue_share_pct', 'avg_spend']`

| spend_tier | customer_count | customer_share_pct | tier_revenue | revenue_share_pct | avg_spend |
| --- | --- | --- | --- | --- | --- |
| 1. Under R$50 | 15636 | 16.46 | 577463.08 | 3.67 | 36.93 |
| 2. R$50 - R$149 | 47166 | 49.65 | 4404315.92 | 27.98 | 93.38 |
| 3. R$150 - R$299 | 21602 | 22.74 | 4393831.69 | 27.92 | 203.4 |
| 4. R$300 - R$499 | 6202 | 6.53 | 2321012.21 | 14.75 | 374.24 |
| 5. R$500+ | 4384 | 4.62 | 4042514.11 | 25.68 | 922.11 |

## `q10_repeat_purchase_rate` — Repeat vs One-Time Buyer Metrics (by customer_unique_id)
- Returned rows: **1**, columns: `['total_unique_customers', 'one_time_customers', 'repeat_customers', 'repeat_purchase_rate_pct', 'repeat_customer_revenue', 'repeat_revenue_share_pct']`

| total_unique_customers | one_time_customers | repeat_customers | repeat_purchase_rate_pct | repeat_customer_revenue | repeat_revenue_share_pct |
| --- | --- | --- | --- | --- | --- |
| 94990.0 | 92102.0 | 2888.0 | 3.04 | 890534.12 | 5.66 |

## `q11_regional_sales_by_state` — Regional Sales, Orders, AOV, and Freight by State
- Returned rows: **27**, columns: `['customer_state', 'state_name', 'total_orders', 'unique_customers', 'total_revenue', 'revenue_share_pct', 'avg_order_value', 'avg_freight_cost']`

| customer_state | state_name | total_orders | unique_customers | total_revenue | revenue_share_pct | avg_order_value | avg_freight_cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SP | Sao Paulo | 41127 | 39749 | 5878935.99 | 37.35 | 142.95 | 17.42 |
| RJ | Rio de Janeiro | 12698 | 12242 | 2115994.28 | 13.44 | 166.64 | 23.96 |
| MG | Minas Gerais | 11496 | 11134 | 1843460.37 | 11.71 | 160.36 | 23.49 |
| RS | Rio Grande do Sul | 5417 | 5234 | 877803.8 | 5.58 | 162.05 | 24.92 |
| PR | Parana | 4983 | 4825 | 794653.2 | 5.05 | 159.47 | 23.57 |

## `q12_top_cities_by_sales` — Top 15 Cities by Total Sales Revenue
- Returned rows: **15**, columns: `['customer_city', 'customer_state', 'total_orders', 'unique_customers', 'total_revenue', 'avg_order_value']`

| customer_city | customer_state | total_orders | unique_customers | total_revenue | avg_order_value |
| --- | --- | --- | --- | --- | --- |
| Sao Paulo | SP | 15291 | 14761 | 2150534.77 | 140.64 |
| Rio De Janeiro | RJ | 6801 | 6546 | 1147675.81 | 168.75 |
| Belo Horizonte | MG | 2737 | 2641 | 411571.58 | 150.37 |
| Brasilia | DF | 2112 | 2052 | 350563.33 | 165.99 |
| Curitiba | PR | 1502 | 1447 | 240889.56 | 160.38 |

## `q13_payment_method_distribution` — Payment Method Mix, Revenue Share, and Installments
- Returned rows: **4**, columns: `['payment_type', 'payment_transactions', 'order_count', 'total_payment_value', 'revenue_share_pct', 'avg_payment_value', 'avg_installments']`

| payment_type | payment_transactions | order_count | total_payment_value | revenue_share_pct | avg_payment_value | avg_installments |
| --- | --- | --- | --- | --- | --- | --- |
| credit_card | 75905 | 75618 | 12350042.56 | 78.47 | 162.7 | 3.51 |
| boleto | 19539 | 19539 | 2826802.3 | 17.96 | 144.67 | 1.0 |
| voucher | 5613 | 3745 | 349874.4 | 2.22 | 62.33 | 1.0 |
| debit_card | 1516 | 1515 | 212417.75 | 1.35 | 140.12 | 1.0 |

## `q14_delivery_performance_by_state` — Delivery Timeliness and Delays by State
- Returned rows: **27**, columns: `['customer_state', 'state_name', 'delivered_orders_with_dates', 'avg_actual_delivery_days', 'avg_estimated_delivery_days', 'avg_delay_vs_estimate_days', 'late_orders', 'late_delivery_rate_pct', 'on_time_rate_pct']`

| customer_state | state_name | delivered_orders_with_dates | avg_actual_delivery_days | avg_estimated_delivery_days | avg_delay_vs_estimate_days | late_orders | late_delivery_rate_pct | on_time_rate_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AL | Alagoas | 397 | 24.54 | 32.58 | -8.03 | 95 | 23.93 | 76.07 |
| MA | Maranhao | 717 | 21.57 | 30.46 | -8.89 | 141 | 19.67 | 80.33 |
| PI | Piaui | 476 | 19.46 | 30.09 | -10.63 | 76 | 15.97 | 84.03 |
| CE | Ceara | 1279 | 21.27 | 31.38 | -10.11 | 196 | 15.32 | 84.68 |
| SE | Sergipe | 335 | 21.52 | 30.85 | -9.33 | 51 | 15.22 | 84.78 |

## `q15_delivery_delay_vs_review_score` — Customer Review Score Impact by Delivery Delay Bucket
- Returned rows: **4**, columns: `['delay_bucket', 'order_count', 'share_pct', 'avg_review_score', 'one_star_rate_pct', 'positive_review_pct']`

| delay_bucket | order_count | share_pct | avg_review_score | one_star_rate_pct | positive_review_pct |
| --- | --- | --- | --- | --- | --- |
| 1. Early / On-Time | 88163 | 92.01 | 4.29 | 6.55 | 82.77 |
| 2. 1-3 Days Late | 2636 | 2.75 | 3.77 | 13.69 | 66.27 |
| 3. 4-7 Days Late | 1773 | 1.85 | 2.32 | 53.02 | 27.86 |
| 4. >7 Days Late | 3252 | 3.39 | 1.73 | 68.63 | 12.52 |

## `q16_top_sellers_performance` — Top 15 Sellers by Revenue, Orders, and Review Score
- Returned rows: **15**, columns: `['seller_id', 'seller_state', 'seller_city', 'orders_fulfilled', 'items_sold', 'unique_products', 'total_product_revenue', 'avg_item_price', 'avg_review_score', 'late_delivery_rate_pct']`

| seller_id | seller_state | seller_city | orders_fulfilled | items_sold | unique_products | total_product_revenue | avg_item_price | avg_review_score | late_delivery_rate_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4869f7a5dfa277a7dca6462dcf3b52b2 | SP | Guariba | 1131 | 1155 | 95 | 229237.63 | 198.47 | 4.13 | 11.59 |
| 53243585a1d6dc2643021fd1853d8905 | BA | Lauro De Freitas | 358 | 410 | 23 | 222776.05 | 543.36 | 4.08 | 4.0 |
| 4a3ca9315b744ce9f8e9374361493884 | SP | Ibitinga | 1804 | 1985 | 399 | 200326.12 | 100.92 | 3.8 | 10.98 |
| fa1c13f2614d7b5c4749cbc52fecda94 | SP | Sumare | 584 | 585 | 289 | 192842.13 | 329.64 | 4.34 | 10.19 |
| 7c67e1448b00f6e969d365cea6b010ab | SP | Itaquaquecetuba | 982 | 1364 | 198 | 187923.89 | 137.77 | 3.34 | 9.59 |

## `q17_day_of_week_order_patterns` — Order Volume and Revenue by Day of Week
- Returned rows: **7**, columns: `['day_of_week', 'total_orders', 'total_revenue', 'avg_order_value']`

| day_of_week | total_orders | total_revenue | avg_order_value |
| --- | --- | --- | --- |
| Monday | 15979 | 2578309.03 | 161.36 |
| Tuesday | 15760 | 2522225.58 | 160.04 |
| Wednesday | 15353 | 2451565.92 | 159.68 |
| Thursday | 14571 | 2327351.54 | 159.72 |
| Friday | 13949 | 2270639.17 | 162.78 |
