"""Page 2: Sales Analytics & SQL Explorer."""

from __future__ import annotations

import streamlit as st

from dashboard.utils import render_kpi_card
from src.config import BUSINESS_QUERIES_SQL_PATH, DB_PATH
from src.database import execute_sql_query, parse_named_queries
from src.eda import (
    chart_aov_and_freight_trend,
    chart_day_hour_heatmap,
    chart_installment_distribution,
    chart_mom_growth,
    compute_executive_kpis,
)

st.title("Sales Analytics")
st.caption(
    "Revenue momentum, Month-over-Month growth, basket ticket trends, shopping cadence, and live SQL query explorer."
)

data = st.session_state.get("workspace_data", {})
orders_df = st.session_state.get("filtered_orders")
items_df = st.session_state.get("filtered_items")

if not data or orders_df is None or orders_df.empty:
    st.warning("No order data available for the active filter selection.")
    st.stop()

valid_orders = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])]
kpis = compute_executive_kpis(orders_df, items_df)
freight_ratio = (
    (kpis["freight_revenue"] * 100.0 / kpis["product_revenue"])
    if kpis["product_revenue"] > 0
    else 0.0
)

monthly_rev = (
    valid_orders.groupby("order_purchase_month")["payment_total"]
    .sum()
    .sort_values(ascending=False)
)
peak_month = monthly_rev.index[0] if not monthly_rev.empty else "N/A"
peak_val = float(monthly_rev.iloc[0]) if not monthly_rev.empty else 0.0

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Valid GMV",
        f"R$ {kpis['total_revenue']:,.2f}",
        f"{kpis['valid_orders']:,} non-canceled orders",
        accent="#1E3A8A",
    )
with c2:
    render_kpi_card(
        "Average Order Value",
        f"R$ {kpis['aov']:,.2f}",
        f"Avg delivery: {kpis['avg_delivery_days']:.1f} days",
        accent="#0EA5E9",
    )
with c3:
    render_kpi_card(
        "Freight-to-Product Ratio",
        f"{freight_ratio:.2f}%",
        f"Total freight: R$ {kpis['freight_revenue']:,.2f}",
        accent="#F59E0B",
    )
with c4:
    render_kpi_card(
        "Peak Revenue Month",
        str(peak_month),
        f"R$ {peak_val:,.2f} in peak month",
        accent="#10B981",
    )

col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(chart_mom_growth(orders_df), width="stretch")
with col2:
    st.plotly_chart(chart_aov_and_freight_trend(orders_df), width="stretch")

col3, col4 = st.columns(2)
with col3:
    st.plotly_chart(chart_day_hour_heatmap(orders_df), width="stretch")
with col4:
    valid_ids = set(valid_orders["order_id"].unique())
    st.plotly_chart(
        chart_installment_distribution(data["fact_payments"], valid_order_ids=valid_ids),
        width="stretch",
    )

st.divider()
st.subheader("Interactive SQLite Business Query Explorer (17 Analytical Queries)")
if DB_PATH.exists() and BUSINESS_QUERIES_SQL_PATH.exists():
    queries = parse_named_queries(BUSINESS_QUERIES_SQL_PATH)
    q_map = {f"{q.query_id} — {q.title}": q for q in queries}
    selected_label = st.selectbox("Select a Business SQL Query", list(q_map.keys()))
    nq = q_map[selected_label]

    with st.expander("View SQL Query", expanded=False):
        st.code(nq.sql, language="sql")

    q_df = execute_sql_query(nq.sql, db_path=DB_PATH)
    st.dataframe(q_df, width="stretch", hide_index=True)
    st.download_button(
        f"Download `{nq.query_id}` Result (CSV)",
        data=q_df.to_csv(index=False).encode("utf-8"),
        file_name=f"{nq.query_id}.csv",
        mime="text/csv",
    )
else:
    st.info("SQLite database not found. Run the pipeline from the sidebar to initialize it.")
