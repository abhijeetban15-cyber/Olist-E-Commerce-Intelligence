"""Page 4: Customer Analytics & RFM Segmentation."""

from __future__ import annotations

import streamlit as st

from dashboard.utils import render_kpi_card
from src.config import REPORTS_DIR
from src.eda import chart_review_distribution, chart_rfm_scatter, chart_rfm_segments
from src.rfm_segmentation import compute_rfm

st.title("Customer Analytics & RFM Segmentation")
st.caption(
    "Buyer behavior, repeat purchase dynamics (`customer_unique_id`), RFM segments, and review sentiment."
)

orders_df = st.session_state.get("filtered_orders")
if orders_df is None or orders_df.empty:
    st.warning("No order data available for the active filter selection.")
    st.stop()

rfm_df, rfm_summary, snapshot_date = compute_rfm(orders_df)
if rfm_df.empty:
    st.warning("No valid paid orders available to compute RFM segmentation.")
    st.stop()

total_cust = len(rfm_df)
repeat_cust = int((rfm_df["frequency"] >= 2).sum())
repeat_pct = (repeat_cust * 100.0 / total_cust) if total_cust > 0 else 0.0
champions_cnt = int((rfm_df["segment"] == "Champions").sum())
avg_clv = float(rfm_df["monetary"].mean())

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Unique Customers",
        f"{total_cust:,}",
        f"Snapshot: {snapshot_date.strftime('%Y-%m-%d')}",
        accent="#1E3A8A",
    )
with c2:
    render_kpi_card(
        "Repeat Buyers (2+ Orders)",
        f"{repeat_cust:,}",
        f"Repeat rate: {repeat_pct:.2f}%",
        accent="#10B981",
    )
with c3:
    render_kpi_card(
        "Champions Segment",
        f"{champions_cnt:,}",
        "High Recency, Repeat, High Spend",
        accent="#0EA5E9",
    )
with c4:
    render_kpi_card(
        "Mean Customer Spend",
        f"R$ {avg_clv:,.2f}",
        f"Median spend: R$ {rfm_df['monetary'].median():,.2f}",
        accent="#8B5CF6",
    )

with st.expander("RFM Segmentation Logic & Methodology", expanded=False):
    st.markdown(
        """
        - **True Customer Identity**: Computed on `customer_unique_id` (since Olist generates a new `customer_id` per order).
        - **Recency (`R_score`, 1–5)**: Quintiles of days since last purchase relative to dataset snapshot date (`5` = most recent).
        - **Frequency (`F_score`, 1–5)**: Explicit rule-based tiers (`1 -> 1`, `2 -> 3`, `3 -> 4`, `4+ -> 5`) tailored for Olist's ~97% single-order skew.
        - **Monetary (`M_score`, 1–5)**: Quintiles of total customer payment spend (`5` = top 20% spenders).
        - **Segments**:
          - **Champions**: Repeat buyers (`F >= 2`) with `R >= 4` & `M >= 4`.
          - **Loyal Customers**: Repeat buyers (`F >= 2`) with `R >= 3`.
          - **New Customers**: First-time buyers (`F = 1`) in newest quintile (`R = 5`).
          - **Potential Loyalists**: First-time buyers (`F = 1`) with `R = 4`.
          - **Needs Attention**: First-time buyers (`F = 1`) with `R = 3` & `M <= 3`.
          - **At-Risk Customers**: Lapsing repeat buyers (`F >= 2, R <= 2`) or high-spend single buyers (`M >= 4, R in {2,3}`).
          - **Lost Customers**: Dormant single-order buyers (`R = 1`, or `R = 2` with `M <= 3`).
        """
    )

col1, col2 = st.columns([1.15, 1])
with col1:
    st.plotly_chart(chart_rfm_segments(rfm_summary), width="stretch")
with col2:
    st.plotly_chart(chart_review_distribution(orders_df), width="stretch")

st.plotly_chart(chart_rfm_scatter(rfm_df), width="stretch")

st.subheader("RFM Segment Summary & Retention Playbook")
st.dataframe(rfm_summary, width="stretch", hide_index=True)

dl1, dl2, dl3 = st.columns(3)
with dl1:
    st.download_button(
        "Download RFM Segment Summary (CSV)",
        data=rfm_summary.to_csv(index=False).encode("utf-8"),
        file_name="rfm_segment_summary.csv",
        mime="text/csv",
        width="stretch",
    )
with dl2:
    st.download_button(
        "Download Customer RFM Table (CSV)",
        data=rfm_df.to_csv(index=False).encode("utf-8"),
        file_name="rfm_customer_segments.csv",
        mime="text/csv",
        width="stretch",
    )
with dl3:
    doc_path = REPORTS_DIR / "rfm_segmentation_methodology.md"
    doc_text = doc_path.read_text(encoding="utf-8") if doc_path.exists() else ""
    st.download_button(
        "Download RFM Methodology (MD)",
        data=doc_text.encode("utf-8"),
        file_name="rfm_segmentation_methodology.md",
        mime="text/markdown",
        width="stretch",
    )
