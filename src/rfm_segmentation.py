"""RFM (Recency, Frequency, Monetary) Customer Segmentation for Olist E-Commerce.

Methodology:
1. Grain: `customer_unique_id` (Note: Olist `customer_id` is per-order; true customer
   identity across repeat orders requires `customer_unique_id`).
2. Scope: Non-canceled, non-unavailable orders with valid purchase timestamp and positive payment.
3. Snapshot Date: `max(order_purchase_timestamp) + 1 day` derived strictly from dataset.
4. Scoring:
   - R_score (1-5): Quintiles of `recency_days` (5 = most recent, 1 = oldest).
   - F_score (1-5): Explicit rule-based tiers because ~97% of Olist buyers have Frequency = 1,
     making naive quintiles degenerate (`1 -> 1`, `2 -> 3`, `3 -> 4`, `4+ -> 5`).
   - M_score (1-5): Quintiles of `monetary` total spend (5 = highest spend, 1 = lowest).
5. Segments:
   - Champions: Repeat buyers (F >= 2) with high recency (R >= 4) and high spend (M >= 4).
   - Loyal Customers: Repeat buyers (F >= 2) with recent/moderate recency (R >= 3).
   - New Customers: First-time buyers (F = 1) in the most recent recency quintile (R = 5).
   - Potential Loyalists: First-time buyers (F = 1) with recent purchase (R = 4).
   - Needs Attention: First-time buyers (F = 1) with cooling recency (R = 3) and moderate spend (M <= 3).
   - At-Risk Customers: Lapsing repeat buyers (F >= 2, R <= 2) OR high-spend single buyers (M >= 4, R in {2, 3}).
   - Lost Customers: Dormant single buyers (F = 1, R = 1, or R = 2 with M <= 3).
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd

from src.config import DATA_PROCESSED_DIR, REPORTS_DIR

SEGMENT_ORDER = [
    "Champions",
    "Loyal Customers",
    "New Customers",
    "Potential Loyalists",
    "Needs Attention",
    "At-Risk Customers",
    "Lost Customers",
]

SEGMENT_RECOMMENDATIONS: Dict[str, str] = {
    "Champions": "Reward with VIP perks, early access, and referral incentives to sustain advocacy.",
    "Loyal Customers": "Upsell complementary categories and offer loyalty tier benefits to grow basket size.",
    "New Customers": "Trigger post-delivery onboarding and second-purchase voucher within 30 days.",
    "Potential Loyalists": "Send personalized category recommendations before the 90-day drop-off window.",
    "Needs Attention": "Re-engage with targeted seasonal promotions and free-shipping thresholds.",
    "At-Risk Customers": "Launch win-back campaigns addressing delivery friction and high-value incentives.",
    "Lost Customers": "Use low-cost automated reactivation tests; avoid heavy paid retargeting spend.",
}


def compute_rfm(fact_orders: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Compute customer-level RFM metrics, scores, and segment summary.

    Args:
        fact_orders: Cleaned order-level fact table.

    Returns:
        Tuple of (rfm_customers_df, rfm_segment_summary_df, snapshot_date).
    """
    df = fact_orders.copy()
    df["order_purchase_timestamp"] = pd.to_datetime(
        df["order_purchase_timestamp"], errors="coerce"
    )

    valid = df[
        (~df["order_status"].isin(["canceled", "unavailable"]))
        & df["customer_unique_id"].notna()
        & df["order_purchase_timestamp"].notna()
        & (df["payment_total"].fillna(0) > 0)
    ].copy()

    if valid.empty:
        empty_rfm = pd.DataFrame(
            columns=[
                "customer_unique_id",
                "recency_days",
                "frequency",
                "monetary",
                "avg_order_value",
                "R_score",
                "F_score",
                "M_score",
                "rfm_code",
                "rfm_total_score",
                "segment",
            ]
        )
        return empty_rfm, pd.DataFrame(), pd.Timestamp.now()

    snapshot_date = valid["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

    rfm = valid.groupby("customer_unique_id", as_index=False).agg(
        last_purchase_date=("order_purchase_timestamp", "max"),
        first_purchase_date=("order_purchase_timestamp", "min"),
        frequency=("order_id", "nunique"),
        monetary=("payment_total", "sum"),
        avg_order_value=("payment_total", "mean"),
        customer_state=("customer_state", "first"),
        avg_review_score=("review_score", "mean"),
    )

    rfm["recency_days"] = (snapshot_date - rfm["last_purchase_date"]).dt.days.astype(int)
    rfm["monetary"] = rfm["monetary"].round(2)
    rfm["avg_order_value"] = rfm["avg_order_value"].round(2)

    # Quintile scoring using rank(method="first") to handle ties deterministically
    n_cust = len(rfm)
    if n_cust >= 5:
        rfm["R_score"] = pd.qcut(
            rfm["recency_days"].rank(method="first"),
            q=5,
            labels=[5, 4, 3, 2, 1],
        ).astype(int)
        rfm["M_score"] = pd.qcut(
            rfm["monetary"].rank(method="first"),
            q=5,
            labels=[1, 2, 3, 4, 5],
        ).astype(int)
    else:
        rfm["R_score"] = 3
        rfm["M_score"] = 3

    # Explicit rule-based Frequency score for heavily 1-order skewed marketplace
    rfm["F_score"] = np.select(
        [
            rfm["frequency"] >= 4,
            rfm["frequency"] == 3,
            rfm["frequency"] == 2,
        ],
        [5, 4, 3],
        default=1,
    ).astype(int)

    rfm["rfm_code"] = (
        rfm["R_score"].astype(str)
        + rfm["F_score"].astype(str)
        + rfm["M_score"].astype(str)
    )
    rfm["rfm_total_score"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]

    # Mutually exclusive, collectively exhaustive segmentation
    conditions = [
        (rfm["frequency"] >= 2) & (rfm["R_score"] >= 4) & (rfm["M_score"] >= 4),
        (rfm["frequency"] >= 2) & (rfm["R_score"] >= 3),
        (rfm["frequency"] >= 2) & (rfm["R_score"] <= 2),
        (rfm["frequency"] == 1) & (rfm["R_score"] == 5),
        (rfm["frequency"] == 1) & (rfm["R_score"] == 4),
        (rfm["frequency"] == 1) & (rfm["R_score"].isin([2, 3])) & (rfm["M_score"] >= 4),
        (rfm["frequency"] == 1) & (rfm["R_score"] == 3) & (rfm["M_score"] <= 3),
    ]
    choices = [
        "Champions",
        "Loyal Customers",
        "At-Risk Customers",
        "New Customers",
        "Potential Loyalists",
        "At-Risk Customers",
        "Needs Attention",
    ]
    rfm["segment"] = np.select(conditions, choices, default="Lost Customers")

    # Summary table
    total_customers = len(rfm)
    total_revenue = float(rfm["monetary"].sum())

    summary = (
        rfm.groupby("segment", as_index=False)
        .agg(
            customer_count=("customer_unique_id", "count"),
            total_revenue=("monetary", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            avg_order_value=("avg_order_value", "mean"),
            avg_review_score=("avg_review_score", "mean"),
        )
    )
    summary["customer_share_pct"] = (
        summary["customer_count"] * 100.0 / total_customers
    ).round(2)
    summary["revenue_share_pct"] = (
        summary["total_revenue"] * 100.0 / total_revenue if total_revenue > 0 else 0.0
    ).round(2)
    summary["total_revenue"] = summary["total_revenue"].round(2)
    summary["avg_recency_days"] = summary["avg_recency_days"].round(1)
    summary["avg_frequency"] = summary["avg_frequency"].round(2)
    summary["avg_monetary"] = summary["avg_monetary"].round(2)
    summary["avg_order_value"] = summary["avg_order_value"].round(2)
    summary["avg_review_score"] = summary["avg_review_score"].round(2)
    summary["recommended_action"] = summary["segment"].map(SEGMENT_RECOMMENDATIONS)

    order_map = {name: i for i, name in enumerate(SEGMENT_ORDER)}
    summary["_sort"] = summary["segment"].map(order_map).fillna(99)
    summary = summary.sort_values("_sort").drop(columns=["_sort"]).reset_index(drop=True)

    return rfm, summary, snapshot_date


def save_rfm_outputs(
    rfm_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    snapshot_date: pd.Timestamp,
    processed_dir: Path = DATA_PROCESSED_DIR,
    reports_dir: Path = REPORTS_DIR,
) -> Tuple[Path, Path, Path]:
    """Save customer-level RFM CSV, summary CSV, and segmentation methodology report."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    rfm_csv = processed_dir / "rfm_customer_segments.csv"
    summary_csv = reports_dir / "rfm_segment_summary.csv"
    doc_md = reports_dir / "rfm_segmentation_methodology.md"

    rfm_df.to_csv(rfm_csv, index=False)
    summary_df.to_csv(summary_csv, index=False)

    lines = [
        "# RFM Customer Segmentation Methodology & Results",
        "",
        f"- **Snapshot Reference Date**: `{snapshot_date.strftime('%Y-%m-%d %H:%M:%S')}` (max order date + 1 day)",
        f"- **Total Unique Customers Segmented**: **{len(rfm_df):,}**",
        "- **Customer Identifier**: `customer_unique_id` (resolves Olist's per-order `customer_id` design)",
        "",
        "## Scoring Logic",
        "- **Recency (`R_score`, 1–5)**: Quintiles of days since last purchase (5 = most recent).",
        "- **Frequency (`F_score`, 1–5)**: Explicit rule-based tiers tailored for Olist's ~97% single-order skew (`1 -> 1`, `2 -> 3`, `3 -> 4`, `4+ -> 5`).",
        "- **Monetary (`M_score`, 1–5)**: Quintiles of lifetime payment spend (5 = highest spend).",
        "",
        "## Segment Definitions",
        "- **Champions**: Repeat buyers (`F >= 2`) with `R >= 4` and `M >= 4`.",
        "- **Loyal Customers**: Repeat buyers (`F >= 2`) with `R >= 3` (excluding Champions).",
        "- **New Customers**: Single-order buyers (`F = 1`) in the newest quintile (`R = 5`).",
        "- **Potential Loyalists**: Single-order buyers (`F = 1`) with `R = 4`.",
        "- **Needs Attention**: Single-order buyers (`F = 1`) with `R = 3` and `M <= 3`.",
        "- **At-Risk Customers**: Lapsing repeat buyers (`F >= 2, R <= 2`) or high-value single buyers (`F = 1, M >= 4, R in {2,3}`).",
        "- **Lost Customers**: Dormant single-order buyers (`F = 1, R = 1`, or `R = 2` with `M <= 3`).",
        "",
        "## Observed Segment Distribution",
        "",
        "| Segment | Customers | Share % | Total Revenue (R$) | Revenue Share % | Avg Recency (d) | Avg Freq | Avg Spend (R$) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for _, row in summary_df.iterrows():
        lines.append(
            f"| {row['segment']} | {int(row['customer_count']):,} | {row['customer_share_pct']:.2f}% | "
            f"{row['total_revenue']:,.2f} | {row['revenue_share_pct']:.2f}% | "
            f"{row['avg_recency_days']:.1f} | {row['avg_frequency']:.2f} | {row['avg_monetary']:,.2f} |"
        )

    doc_md.write_text("\n".join(lines), encoding="utf-8")
    return rfm_csv, summary_csv, doc_md
