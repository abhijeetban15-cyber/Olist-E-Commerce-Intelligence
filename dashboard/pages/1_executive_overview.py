"""Page 1: Executive Overview."""

from __future__ import annotations

import json
import streamlit as st

from dashboard.utils import render_kpi_card
from src.config import REPORTS_DIR
from src.eda import (
    chart_monthly_revenue_and_orders,
    chart_order_status_breakdown,
    chart_payment_distribution,
    chart_top_categories,
    compute_executive_kpis,
)

st.title("Executive Overview")
st.caption(
    "High-level marketplace health across revenue, order fulfillment, category leadership, and data quality."
)

data = st.session_state.get("workspace_data", {})
orders_df = st.session_state.get("filtered_orders")
items_df = st.session_state.get("filtered_items")

if not data or orders_df is None or orders_df.empty:
    st.warning(
        "No matching order data found for the current filters or dataset. "
        "Upload Olist CSV files in the sidebar or widen your filters."
    )
    st.stop()

kpis = compute_executive_kpis(orders_df, items_df)

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    render_kpi_card(
        "Total Revenue (GMV)",
        f"R$ {kpis['total_revenue']:,.0f}",
        f"Product: R$ {kpis['product_revenue']:,.0f}",
        accent="#1E3A8A",
    )
with c2:
    render_kpi_card(
        "Total Orders",
        f"{kpis['total_orders']:,}",
        f"Delivered: {kpis['delivered_orders']:,}",
        accent="#0EA5E9",
    )
with c3:
    render_kpi_card(
        "Unique Customers",
        f"{kpis['unique_customers']:,}",
        f"Repeat rate: {kpis['repeat_rate_pct']:.2f}%",
        accent="#10B981",
    )
with c4:
    render_kpi_card(
        "Average Order Value",
        f"R$ {kpis['aov']:,.2f}",
        f"Freight: R$ {kpis['freight_revenue']:,.0f}",
        accent="#8B5CF6",
    )
with c5:
    render_kpi_card(
        "Avg Review & SLA",
        f"{kpis['avg_review_score']:.2f} / 5.0",
        f"Late rate: {kpis['late_delivery_rate_pct']:.2f}% ({kpis['avg_delivery_days']:.1f}d avg)",
        accent="#F59E0B",
    )

col_left, col_right = st.columns([1.45, 1])
with col_left:
    st.plotly_chart(chart_monthly_revenue_and_orders(orders_df), width="stretch")
with col_right:
    st.plotly_chart(chart_order_status_breakdown(orders_df), width="stretch")

col_a, col_b = st.columns([1.25, 1])
with col_a:
    st.plotly_chart(chart_top_categories(items_df, top_n=10), width="stretch")
with col_b:
    valid_ids = set(
        orders_df.loc[
            ~orders_df["order_status"].isin(["canceled", "unavailable"]), "order_id"
        ]
    )
    st.plotly_chart(
        chart_payment_distribution(data["fact_payments"], valid_order_ids=valid_ids),
        width="stretch",
    )

st.subheader("Data Quality & Pipeline Audit")
qr = data.get("quality_report", {})
if qr:
    ri = qr.get("referential_integrity", {})
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Orders w/o Items", f"{ri.get('orders_without_items', 0):,}")
    q2.metric("Orders w/o Payments", f"{ri.get('orders_without_payments', 0):,}")
    q3.metric(
        "Delivered Missing Timestamp",
        f"{ri.get('delivered_orders_missing_delivery_timestamp', 0):,}",
    )
    geo_stats = qr.get("table_summaries", {}).get("geolocation", {})
    q4.metric(
        "Geo Rows Deduplicated",
        f"{geo_stats.get('exact_duplicates_removed', 0) + geo_stats.get('zip_prefix_deduplicated_rows', 0):,}",
    )

    with st.expander("View Full Data Quality Summary Table"):
        rows = []
        for tbl, stats in qr.get("table_summaries", {}).items():
            rows.append(
                {
                    "Table": tbl,
                    "Raw Rows": stats.get("raw_rows", 0),
                    "Clean Rows": stats.get("clean_rows", 0),
                    "Exact Dups Removed": stats.get("exact_duplicates_removed", 0),
                    "PK / Zip Deduplicated": stats.get(
                        "pk_duplicates_removed",
                        stats.get("zip_prefix_deduplicated_rows", 0),
                    ),
                }
            )
        st.dataframe(rows, width="stretch", hide_index=True)

dl1, dl2, dl3 = st.columns(3)
with dl1:
    st.download_button(
        "Download Filtered Orders (CSV)",
        data=orders_df.to_csv(index=False).encode("utf-8"),
        file_name="olist_filtered_orders.csv",
        mime="text/csv",
        width="stretch",
    )
with dl2:
    qr_json_str = json.dumps(qr, indent=2, default=str) if qr else "{}"
    st.download_button(
        "Download Data Quality Report (JSON)",
        data=qr_json_str.encode("utf-8"),
        file_name="data_quality_report.json",
        mime="application/json",
        width="stretch",
    )
with dl3:
    md_path = REPORTS_DIR / "data_quality_report.md"
    md_content = md_path.read_text(encoding="utf-8") if md_path.exists() else ""
    st.download_button(
        "Download Data Quality Report (MD)",
        data=md_content.encode("utf-8"),
        file_name="data_quality_report.md",
        mime="text/markdown",
        width="stretch",
    )
