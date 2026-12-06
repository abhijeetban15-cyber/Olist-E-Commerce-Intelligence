# E-Commerce Business Insights & Strategic Recommendations

All findings below are computed directly from the cleaned Olist analytical dataset.

## INS-01: Severe One-Time Buyer Skew Creates High Customer Acquisition Dependency
**Domain:** Customer Retention

- **What happened?** Despite acquiring tens of thousands of buyers, the marketplace relies overwhelmingly on first-time transactions rather than repeat purchasing.
- **What does the data show?** Across 94,990 unique buyers (`customer_unique_id`), only 2,888 (3.04%) placed 2 or more orders, generating 5.66% of total valid revenue. Over 96.96% of buyers never returned for a second purchase.
- **Why does it matter?** Acquiring new customers is substantially costlier than retaining existing ones. Low repeat purchase rates suppress Customer Lifetime Value (CLV) and cap sustainable margin growth once paid acquisition saturates.
- **What should the business do?** Launch automated post-delivery lifecycle flows (day-14 and day-30 vouchers) targeting 'New Customers' and 'Potential Loyalists', and bundle cross-category recommendations on replenishment-friendly categories.

## INS-02: Late Deliveries Trigger a Sharp Collapse in Customer Satisfaction
**Domain:** Logistics & CX

- **What happened?** Customer review scores drop precipitously the moment actual delivery passes the promised estimated delivery date.
- **What does the data show?** Out of 95,824 delivered orders with timestamps and reviews, 7,661 (7.99%) arrived late. On-time orders averaged 4.29/5.00 stars with only 6.55% 1-star reviews, whereas late orders averaged 2.57/5.00 with 46.12% 1-star reviews (rising to 68.63% when >7 days late).
- **Why does it matter?** Delivery reliability is the single clearest controllable driver of negative sentiment and churn. Dissatisfied buyers rarely return and hurt seller ratings.
- **What should the business do?** Calibrate estimated delivery promises on long-haul lanes using historical transit percentiles, penalize sellers with chronic dispatch delays, and proactively notify buyers before an SLA breach occurs.

## INS-03: Southeastern Revenue Concentration Contrasts with Northern Logistics Friction
**Domain:** Regional Strategy

- **What happened?** Sales are heavily concentrated in Brazil's Southeast, while peripheral states experience substantially higher freight costs and slower, less reliable delivery.
- **What does the data show?** The top 3 states (SP, RJ, MG) drive 62.51% of total marketplace revenue. In Sao Paulo (SP), average delivery takes 8.8 days with R$ 17.42 avg freight, whereas AL experiences a 23.93% late rate and 24.5-day average transit.
- **Why does it matter?** High shipping fees and multi-week delivery windows suppress conversion and repeat demand outside the Southeast, leaving regional growth untapped.
- **What should the business do?** Expand regional seller onboarding and fulfillment hubs in the Northeast and Midwest, and negotiate carrier SLAs for high-delay states.

## INS-04: Revenue Follows a Strong Pareto Curve Driven by Core Home & Lifestyle Categories
**Domain:** Merchandising & Product

- **What happened?** A compact core of product categories captures the majority of GMV across the catalog.
- **What does the data show?** Out of 74 product categories, the top 5 generate 39.82% of item revenue, and 18 categories account for ~80% of sales. The #1 category is 'Health Beauty' with R$ 1,255,695.13 across 9,634 units sold.
- **Why does it matter?** Inventory availability, seller quality, and conversion optimization in these anchor categories disproportionately dictate top-line performance.
- **What should the business do?** Prioritize stock depth, search merchandising, and cross-sell bundles in the top 10 anchor categories while auditing low-margin long-tail SKUs with high freight ratios.

## INS-05: Installment Financing on Credit Cards Unlocks Higher-Ticket Purchases
**Domain:** Payments & Pricing

- **What happened?** Brazilian shoppers heavily favor credit cards with multi-month installment plans for higher-priced baskets, while Boleto remains a key secondary channel.
- **What does the data show?** Credit cards represent 78.47% of total payment value (and Boleto 17.96%). Single-installment credit card payments average R$ 95.78, whereas 6+ installment purchases average R$ 302.30 (3.2x larger ticket).
- **Why does it matter?** Removing or restricting interest-free installment tiers would directly shrink average order value in higher-ticket categories like electronics, furniture, and appliances.
- **What should the business do?** Keep flexible installment options prominent on high-AOV product pages and offer instant Boleto/Pix conversion nudges to reduce unpaid checkout drop-offs.

## INS-06: Peak Promotional Month Drives Extraordinary Demand Surge Requiring Capacity Planning
**Domain:** Sales Seasonality

- **What happened?** Order volume and revenue display pronounced seasonality around peak retail promotional periods (notably Black Friday in November 2017).
- **What does the data show?** Peak month `2017-11` generated R$ 1,172,639.23 across 7,423 orders — 70.0% above the monthly median of R$ 689,633.49.
- **Why does it matter?** Without pre-positioned carrier capacity and seller dispatch SLAs, demand spikes create fulfillment bottlenecks that erode post-holiday customer retention.
- **What should the business do?** Pre-allocate carrier capacity 4 weeks ahead of November promotions, enforce stricter seller handling cutoffs during peak weeks, and convert holiday buyers via January follow-ups.
