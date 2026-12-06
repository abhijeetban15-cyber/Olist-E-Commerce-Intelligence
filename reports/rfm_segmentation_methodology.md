# RFM Customer Segmentation Methodology & Results

- **Snapshot Reference Date**: `2018-09-04 09:06:57` (max order date + 1 day)
- **Total Unique Customers Segmented**: **94,989**
- **Customer Identifier**: `customer_unique_id` (resolves Olist's per-order `customer_id` design)

## Scoring Logic
- **Recency (`R_score`, 1–5)**: Quintiles of days since last purchase (5 = most recent).
- **Frequency (`F_score`, 1–5)**: Explicit rule-based tiers tailored for Olist's ~97% single-order skew (`1 -> 1`, `2 -> 3`, `3 -> 4`, `4+ -> 5`).
- **Monetary (`M_score`, 1–5)**: Quintiles of lifetime payment spend (5 = highest spend).

## Segment Definitions
- **Champions**: Repeat buyers (`F >= 2`) with `R >= 4` and `M >= 4`.
- **Loyal Customers**: Repeat buyers (`F >= 2`) with `R >= 3` (excluding Champions).
- **New Customers**: Single-order buyers (`F = 1`) in the newest quintile (`R = 5`).
- **Potential Loyalists**: Single-order buyers (`F = 1`) with `R = 4`.
- **Needs Attention**: Single-order buyers (`F = 1`) with `R = 3` and `M <= 3`.
- **At-Risk Customers**: Lapsing repeat buyers (`F >= 2, R <= 2`) or high-value single buyers (`F = 1, M >= 4, R in {2,3}`).
- **Lost Customers**: Dormant single-order buyers (`F = 1, R = 1`, or `R = 2` with `M <= 3`).

## Observed Segment Distribution

| Segment | Customers | Share % | Total Revenue (R$) | Revenue Share % | Avg Recency (d) | Avg Freq | Avg Spend (R$) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Champions | 1,013 | 1.07% | 377,022.54 | 2.40% | 93.8 | 2.19 | 372.18 |
| Loyal Customers | 840 | 0.88% | 207,653.23 | 1.32% | 187.8 | 2.07 | 247.21 |
| New Customers | 18,357 | 19.33% | 3,006,110.12 | 19.10% | 50.3 | 1.00 | 163.76 |
| Potential Loyalists | 18,397 | 19.37% | 3,048,921.78 | 19.37% | 140.7 | 1.00 | 165.73 |
| Needs Attention | 11,323 | 11.92% | 815,795.21 | 5.18% | 225.2 | 1.00 | 72.05 |
| At-Risk Customers | 15,182 | 15.98% | 4,479,866.92 | 28.46% | 281.2 | 1.07 | 295.08 |
| Lost Customers | 29,877 | 31.45% | 3,803,767.21 | 24.17% | 419.7 | 1.00 | 127.31 |