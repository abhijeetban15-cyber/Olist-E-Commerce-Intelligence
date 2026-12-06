"""Page 6: Business Insights & Strategic Recommendations."""

from __future__ import annotations

import streamlit as st

from src.insights import generate_business_insights
from src.rfm_segmentation import compute_rfm

st.title("Business Insights & Strategic Action Plan")
st.caption(
    "Decision-ready executive insights computed dynamically from observed Olist metrics — zero fabricated numbers."
)

data = st.session_state.get("workspace_data", {})
filtered_orders = st.session_state.get("filtered_orders")
filtered_items = st.session_state.get("filtered_items")

if not data or filtered_orders is None or filtered_orders.empty:
    st.warning("No order data available to generate insights.")
    st.stop()

scope = st.radio(
    "Insight Computation Scope",
    options=["Full Dataset", "Currently Filtered Slice"],
    horizontal=True,
)

if scope == "Full Dataset":
    orders_for_ins = data["fact_orders"]
    items_for_ins = data["fact_order_items"]
    rfm_summary = data["rfm_summary"]
else:
    orders_for_ins = filtered_orders
    items_for_ins = filtered_items
    _, rfm_summary, _ = compute_rfm(orders_for_ins)

insights = generate_business_insights(
    fact_orders=orders_for_ins,
    fact_order_items=items_for_ins,
    fact_payments=data["fact_payments"],
    rfm_summary=rfm_summary,
)

for ins in insights:
    st.markdown(
        f"""
        <div class="insight-card">
            <div class="insight-badge">{ins.insight_id} · {ins.category}</div>
            <h4 style="margin: 0.2rem 0 0.7rem 0; color: #0F172A;">{ins.title}</h4>
            <p style="margin-bottom: 0.4rem;"><strong>What happened?</strong> {ins.what_happened}</p>
            <p style="margin-bottom: 0.4rem;"><strong>What does the data show?</strong> {ins.what_data_shows}</p>
            <p style="margin-bottom: 0.4rem;"><strong>Why does it matter?</strong> {ins.why_it_matters}</p>
            <p style="margin-bottom: 0;"><strong>What should the business do?</strong> {ins.what_to_do}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

md_lines = [
    f"# Olist E-Commerce Business Insights ({scope})",
    "",
]
for ins in insights:
    md_lines.extend(
        [
            f"## {ins.insight_id}: {ins.title}",
            f"**Category:** {ins.category}",
            f"- **What happened?** {ins.what_happened}",
            f"- **What does the data show?** {ins.what_data_shows}",
            f"- **Why does it matter?** {ins.why_it_matters}",
            f"- **What should the business do?** {ins.what_to_do}",
            "",
        ]
    )

st.download_button(
    "Download Business Insights Report (Markdown)",
    data="\n".join(md_lines).encode("utf-8"),
    file_name="business_insights_report.md",
    mime="text/markdown",
)
