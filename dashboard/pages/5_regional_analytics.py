"""Page 5: Regional & Logistics Analytics."""

from __future__ import annotations

import streamlit as st

from dashboard.utils import render_kpi_card
from src.eda import (
    chart_brazil_geo_map,
    chart_delay_vs_review,
    chart_delivery_performance_by_state,
    chart_regional_sales,
)

st.title("Regional & Delivery Performance Analytics")
st.caption(
    "Geographic revenue footprint across Brazil, state-level logistics transit times, and delivery delay impact on ratings."
)

data = st.session_state.get("workspace_data", {})
orders_df = st.session_state.get("filtered_orders")
if not data or orders_df is None or orders_df.empty:
    st.warning("No order data available for the active filter selection.")
    st.stop()

valid = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])].copy()
delivered = orders_df[
    (orders_df["order_status"] == "delivered")
    & orders_df["actual_delivery_days"].notna()
    & orders_df["is_late_delivery"].notna()
]

state_summary = (
    valid.groupby(["customer_state", "customer_state_name"], as_index=False)
    .agg(
        orders=("order_id", "nunique"),
        customers=("customer_unique_id", "nunique"),
        revenue=("payment_total", "sum"),
        aov=("payment_total", "mean"),
        avg_freight=("freight_total", "mean"),
        avg_actual_days=("actual_delivery_days", "mean"),
        avg_estimated_days=("estimated_delivery_days", "mean"),
        late_rate_pct=("is_late_delivery", lambda s: float(s.mean()) * 100.0 if s.notna().any() else 0.0),
        avg_review=("review_score", "mean"),
    )
    .sort_values("revenue", ascending=False)
)
total_rev = state_summary["revenue"].sum()
state_summary["revenue_share_pct"] = (
    state_summary["revenue"] * 100.0 / total_rev if total_rev > 0 else 0.0
).round(2)

top_state = state_summary.iloc[0] if not state_summary.empty else None
avg_deliv = float(delivered["actual_delivery_days"].mean()) if not delivered.empty else 0.0
late_pct = float(delivered["is_late_delivery"].mean() * 100.0) if not delivered.empty else 0.0

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Active States",
        f"{len(state_summary)}",
        f"{valid['customer_city'].nunique():,} cities",
        accent="#1E3A8A",
    )
with c2:
    render_kpi_card(
        "Top Revenue State",
        f"{top_state['customer_state'] if top_state is not None else 'N/A'}",
        f"{top_state['revenue_share_pct']:.2f}% of revenue" if top_state is not None else "",
        accent="#10B981",
    )
with c3:
    render_kpi_card(
        "Avg Actual Delivery",
        f"{avg_deliv:.1f} days",
        f"Estimated avg: {delivered['estimated_delivery_days'].mean():.1f}d" if not delivered.empty else "",
        accent="#0EA5E9",
    )
with c4:
    render_kpi_card(
        "Late Delivery Rate",
        f"{late_pct:.2f}%",
        f"On-time SLA: {100.0 - late_pct:.2f}%",
        accent="#EF4444",
    )

col1, col2 = st.columns([1.2, 1])
with col1:
    st.plotly_chart(
        chart_brazil_geo_map(orders_df, data.get("dim_geolocation")),
        width="stretch",
    )
with col2:
    st.plotly_chart(chart_regional_sales(orders_df, top_n=15), width="stretch")

col3, col4 = st.columns([1.25, 1])
with col3:
    st.plotly_chart(chart_delivery_performance_by_state(orders_df), width="stretch")
with col4:
    st.plotly_chart(chart_delay_vs_review(orders_df), width="stretch")

st.subheader("State-Level Sales & Delivery Scorecard")
st.dataframe(state_summary.round(2), width="stretch", hide_index=True)
st.download_button(
    "Download State Scorecard (CSV)",
    data=state_summary.round(2).to_csv(index=False).encode("utf-8"),
    file_name="olist_regional_scorecard.csv",
    mime="text/csv",
)
