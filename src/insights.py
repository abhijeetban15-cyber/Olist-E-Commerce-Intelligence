"""Dynamic data-driven business insight generator based strictly on computed metrics."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

from src.config import REPORTS_DIR


@dataclass
class BusinessInsight:
    """Structured business insight adhering to the 4-part executive framework."""

    insight_id: str
    title: str
    category: str
    what_happened: str
    what_data_shows: str
    why_it_matters: str
    what_to_do: str


def generate_business_insights(
    fact_orders: pd.DataFrame,
    fact_order_items: pd.DataFrame,
    fact_payments: pd.DataFrame,
    rfm_summary: pd.DataFrame,
) -> List[BusinessInsight]:
    """Compute 6 verifiable business insights directly from observed dataset metrics."""
    valid_orders = fact_orders[
        ~fact_orders["order_status"].isin(["canceled", "unavailable"])
    ].copy()
    valid_items = fact_order_items[
        ~fact_order_items["order_status"].isin(["canceled", "unavailable"])
    ].copy()

    insights: List[BusinessInsight] = []

    # 1. Repeat Purchase Deficit (Retention vs Acquisition)
    cust_orders = valid_orders.groupby("customer_unique_id")["order_id"].nunique()
    total_cust = len(cust_orders)
    repeat_cust = int((cust_orders >= 2).sum())
    repeat_pct = (repeat_cust * 100.0 / total_cust) if total_cust > 0 else 0.0
    cust_spend = valid_orders.groupby("customer_unique_id").agg(
        orders=("order_id", "nunique"),
        spend=("payment_total", "sum"),
    )
    repeat_rev_pct = (
        cust_spend.loc[cust_spend["orders"] >= 2, "spend"].sum()
        * 100.0
        / cust_spend["spend"].sum()
        if cust_spend["spend"].sum() > 0
        else 0.0
    )
    insights.append(
        BusinessInsight(
            insight_id="INS-01",
            title="Severe One-Time Buyer Skew Creates High Customer Acquisition Dependency",
            category="Customer Retention",
            what_happened=(
                "Despite acquiring tens of thousands of buyers, the marketplace relies "
                "overwhelmingly on first-time transactions rather than repeat purchasing."
            ),
            what_data_shows=(
                f"Across {total_cust:,} unique buyers (`customer_unique_id`), only "
                f"{repeat_cust:,} ({repeat_pct:.2f}%) placed 2 or more orders, generating "
                f"{repeat_rev_pct:.2f}% of total valid revenue. Over {100 - repeat_pct:.2f}% "
                f"of buyers never returned for a second purchase."
            ),
            why_it_matters=(
                "Acquiring new customers is substantially costlier than retaining existing ones. "
                "Low repeat purchase rates suppress Customer Lifetime Value (CLV) and cap "
                "sustainable margin growth once paid acquisition saturates."
            ),
            what_to_do=(
                "Launch automated post-delivery lifecycle flows (day-14 and day-30 vouchers) "
                "targeting 'New Customers' and 'Potential Loyalists', and bundle cross-category "
                "recommendations on replenishment-friendly categories."
            ),
        )
    )

    # 2. Delivery Delays vs Review Score Cliff
    deliv = valid_orders[
        (valid_orders["order_status"] == "delivered")
        & valid_orders["delivery_delay_days"].notna()
        & valid_orders["review_score"].notna()
    ].copy()
    if not deliv.empty:
        on_time = deliv[deliv["delivery_delay_days"] <= 0]
        late = deliv[deliv["delivery_delay_days"] > 0]
        very_late = deliv[deliv["delivery_delay_days"] > 7]
        late_pct = len(late) * 100.0 / len(deliv)
        on_time_score = on_time["review_score"].mean() if not on_time.empty else 0.0
        late_score = late["review_score"].mean() if not late.empty else 0.0
        on_time_1star = (
            (on_time["review_score"].round() == 1).mean() * 100.0
            if not on_time.empty
            else 0.0
        )
        late_1star = (
            (late["review_score"].round() == 1).mean() * 100.0
            if not late.empty
            else 0.0
        )
        very_late_1star = (
            (very_late["review_score"].round() == 1).mean() * 100.0
            if not very_late.empty
            else 0.0
        )
        insights.append(
            BusinessInsight(
                insight_id="INS-02",
                title="Late Deliveries Trigger a Sharp Collapse in Customer Satisfaction",
                category="Logistics & CX",
                what_happened=(
                    "Customer review scores drop precipitously the moment actual delivery "
                    "passes the promised estimated delivery date."
                ),
                what_data_shows=(
                    f"Out of {len(deliv):,} delivered orders with timestamps and reviews, "
                    f"{len(late):,} ({late_pct:.2f}%) arrived late. On-time orders averaged "
                    f"{on_time_score:.2f}/5.00 stars with only {on_time_1star:.2f}% 1-star reviews, "
                    f"whereas late orders averaged {late_score:.2f}/5.00 with {late_1star:.2f}% "
                    f"1-star reviews (rising to {very_late_1star:.2f}% when >7 days late)."
                ),
                why_it_matters=(
                    "Delivery reliability is the single clearest controllable driver of negative "
                    "sentiment and churn. Dissatisfied buyers rarely return and hurt seller ratings."
                ),
                what_to_do=(
                    "Calibrate estimated delivery promises on long-haul lanes using historical transit "
                    "percentiles, penalize sellers with chronic dispatch delays, and proactively notify "
                    "buyers before an SLA breach occurs."
                ),
            )
        )

    # 3. Geographic Concentration & Logistics Divide
    state_agg = valid_orders.groupby("customer_state", as_index=False).agg(
        revenue=("payment_total", "sum"),
        orders=("order_id", "nunique"),
        avg_freight=("freight_total", "mean"),
        avg_delivery=("actual_delivery_days", "mean"),
        late_rate=("is_late_delivery", "mean"),
    )
    if not state_agg.empty:
        total_rev = state_agg["revenue"].sum()
        state_agg = state_agg.sort_values("revenue", ascending=False)
        top3 = state_agg.head(3)
        top3_states = ", ".join(top3["customer_state"].tolist())
        top3_share = (top3["revenue"].sum() * 100.0 / total_rev) if total_rev > 0 else 0.0
        sp_row = state_agg[state_agg["customer_state"] == "SP"]
        sp_deliv = float(sp_row["avg_delivery"].iloc[0]) if not sp_row.empty else np.nan
        sp_freight = float(sp_row["avg_freight"].iloc[0]) if not sp_row.empty else np.nan
        worst_late = state_agg[state_agg["orders"] >= 100].sort_values(
            "late_rate", ascending=False
        )
        worst_state = worst_late.iloc[0] if not worst_late.empty else state_agg.iloc[-1]
        insights.append(
            BusinessInsight(
                insight_id="INS-03",
                title="Southeastern Revenue Concentration Contrasts with Northern Logistics Friction",
                category="Regional Strategy",
                what_happened=(
                    "Sales are heavily concentrated in Brazil's Southeast, while peripheral states "
                    "experience substantially higher freight costs and slower, less reliable delivery."
                ),
                what_data_shows=(
                    f"The top 3 states ({top3_states}) drive {top3_share:.2f}% of total marketplace "
                    f"revenue. In Sao Paulo (SP), average delivery takes {sp_deliv:.1f} days with "
                    f"R$ {sp_freight:.2f} avg freight, whereas {worst_state['customer_state']} "
                    f"experiences a {worst_state['late_rate']*100:.2f}% late rate and "
                    f"{worst_state['avg_delivery']:.1f}-day average transit."
                ),
                why_it_matters=(
                    "High shipping fees and multi-week delivery windows suppress conversion and "
                    "repeat demand outside the Southeast, leaving regional growth untapped."
                ),
                what_to_do=(
                    "Expand regional seller onboarding and fulfillment hubs in the Northeast and "
                    "Midwest, and negotiate carrier SLAs for high-delay states."
                ),
            )
        )

    # 4. Category Pareto Concentration
    cat_agg = (
        valid_items.groupby("product_category_english_clean", as_index=False)
        .agg(revenue=("price", "sum"), units=("order_item_id", "count"))
        .sort_values("revenue", ascending=False)
    )
    if not cat_agg.empty:
        total_item_rev = cat_agg["revenue"].sum()
        cat_agg["cum_pct"] = cat_agg["revenue"].cumsum() * 100.0 / total_item_rev
        n_cats_80 = int((cat_agg["cum_pct"] <= 80.0).sum()) + 1
        top5_share = cat_agg.head(5)["revenue"].sum() * 100.0 / total_item_rev
        top_cat = cat_agg.iloc[0]
        insights.append(
            BusinessInsight(
                insight_id="INS-04",
                title="Revenue Follows a Strong Pareto Curve Driven by Core Home & Lifestyle Categories",
                category="Merchandising & Product",
                what_happened=(
                    "A compact core of product categories captures the majority of GMV across the catalog."
                ),
                what_data_shows=(
                    f"Out of {len(cat_agg)} product categories, the top 5 generate {top5_share:.2f}% "
                    f"of item revenue, and {n_cats_80} categories account for ~80% of sales. "
                    f"The #1 category is '{top_cat['product_category_english_clean']}' with "
                    f"R$ {top_cat['revenue']:,.2f} across {int(top_cat['units']):,} units sold."
                ),
                why_it_matters=(
                    "Inventory availability, seller quality, and conversion optimization in these "
                    "anchor categories disproportionately dictate top-line performance."
                ),
                what_to_do=(
                    "Prioritize stock depth, search merchandising, and cross-sell bundles in the "
                    "top 10 anchor categories while auditing low-margin long-tail SKUs with high freight ratios."
                ),
            )
        )

    # 5. Credit Card Installments Drive Larger Ticket Sizes
    valid_ids = set(valid_orders["order_id"].unique())
    pay_valid = fact_payments[fact_payments["order_id"].isin(valid_ids)].copy()
    if not pay_valid.empty:
        pay_by_type = pay_valid.groupby("payment_type", as_index=False).agg(
            val=("payment_value", "sum"),
            cnt=("order_id", "count"),
        )
        total_pay_val = pay_by_type["val"].sum()
        cc = pay_valid[pay_valid["payment_type"] == "credit_card"]
        bol = pay_valid[pay_valid["payment_type"] == "boleto"]
        cc_share = (cc["payment_value"].sum() * 100.0 / total_pay_val) if total_pay_val > 0 else 0.0
        bol_share = (bol["payment_value"].sum() * 100.0 / total_pay_val) if total_pay_val > 0 else 0.0
        cc_1x = cc.loc[cc["payment_installments"] == 1, "payment_value"].mean()
        cc_multi = cc.loc[cc["payment_installments"] >= 6, "payment_value"].mean()
        insights.append(
            BusinessInsight(
                insight_id="INS-05",
                title="Installment Financing on Credit Cards Unlocks Higher-Ticket Purchases",
                category="Payments & Pricing",
                what_happened=(
                    "Brazilian shoppers heavily favor credit cards with multi-month installment "
                    "plans for higher-priced baskets, while Boleto remains a key secondary channel."
                ),
                what_data_shows=(
                    f"Credit cards represent {cc_share:.2f}% of total payment value (and Boleto "
                    f"{bol_share:.2f}%). Single-installment credit card payments average "
                    f"R$ {cc_1x:,.2f}, whereas 6+ installment purchases average R$ {cc_multi:,.2f} "
                    f"({(cc_multi / cc_1x) if cc_1x > 0 else 0:.1f}x larger ticket)."
                ),
                why_it_matters=(
                    "Removing or restricting interest-free installment tiers would directly shrink "
                    "average order value in higher-ticket categories like electronics, furniture, and appliances."
                ),
                what_to_do=(
                    "Keep flexible installment options prominent on high-AOV product pages and offer "
                    "instant Boleto/Pix conversion nudges to reduce unpaid checkout drop-offs."
                ),
            )
        )

    # 6. Seasonality & Peak Event Spike (Black Friday / Q4)
    monthly = (
        valid_orders.groupby("order_purchase_month", as_index=False)
        .agg(rev=("payment_total", "sum"), orders=("order_id", "nunique"))
        .sort_values("order_purchase_month")
    )
    if len(monthly) >= 3:
        peak_row = monthly.sort_values("rev", ascending=False).iloc[0]
        median_rev = monthly["rev"].median()
        lift_pct = ((peak_row["rev"] - median_rev) * 100.0 / median_rev) if median_rev > 0 else 0.0
        insights.append(
            BusinessInsight(
                insight_id="INS-06",
                title="Peak Promotional Month Drives Extraordinary Demand Surge Requiring Capacity Planning",
                category="Sales Seasonality",
                what_happened=(
                    "Order volume and revenue display pronounced seasonality around peak retail "
                    "promotional periods (notably Black Friday in November 2017)."
                ),
                what_data_shows=(
                    f"Peak month `{peak_row['order_purchase_month']}` generated "
                    f"R$ {peak_row['rev']:,.2f} across {int(peak_row['orders']):,} orders — "
                    f"{lift_pct:.1f}% above the monthly median of R$ {median_rev:,.2f}."
                ),
                why_it_matters=(
                    "Without pre-positioned carrier capacity and seller dispatch SLAs, demand spikes "
                    "create fulfillment bottlenecks that erode post-holiday customer retention."
                ),
                what_to_do=(
                    "Pre-allocate carrier capacity 4 weeks ahead of November promotions, enforce stricter "
                    "seller handling cutoffs during peak weeks, and convert holiday buyers via January follow-ups."
                ),
            )
        )

    return insights


def save_business_insights_report(
    insights: List[BusinessInsight],
    reports_dir: Path = REPORTS_DIR,
) -> Path:
    """Persist structured business insights to reports/business_insights.md."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    out_path = reports_dir / "business_insights.md"

    lines: List[str] = [
        "# E-Commerce Business Insights & Strategic Recommendations",
        "",
        "All findings below are computed directly from the cleaned Olist analytical dataset.",
        "",
    ]
    for ins in insights:
        lines.extend(
            [
                f"## {ins.insight_id}: {ins.title}",
                f"**Domain:** {ins.category}",
                "",
                f"- **What happened?** {ins.what_happened}",
                f"- **What does the data show?** {ins.what_data_shows}",
                f"- **Why does it matter?** {ins.why_it_matters}",
                f"- **What should the business do?** {ins.what_to_do}",
                "",
            ]
        )

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path
