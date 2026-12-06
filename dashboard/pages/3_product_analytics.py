"""Page 3: Product Analytics."""

from __future__ import annotations

import streamlit as st

from dashboard.utils import render_kpi_card
from src.eda import (
    chart_category_pareto,
    chart_category_price_vs_rating,
    chart_top_products,
)

st.title("Product & Category Analytics")
st.caption(
    "SKU performance, category revenue Pareto concentration, pricing vs customer rating, and catalog breakdown."
)

items_df = st.session_state.get("filtered_items")
if items_df is None or items_df.empty:
    st.warning("No order item records found for the current filters.")
    st.stop()

valid_items = items_df[~items_df["order_status"].isin(["canceled", "unavailable"])].copy()
if valid_items.empty:
    st.warning("No non-canceled order items in the active selection.")
    st.stop()

unique_products = int(valid_items["product_id"].nunique())
unique_cats = int(valid_items["product_category_english_clean"].nunique())
avg_price = float(valid_items["price"].mean())
avg_freight = float(valid_items["freight_value"].mean())

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Units Sold",
        f"{len(valid_items):,}",
        f"Across {valid_items['order_id'].nunique():,} orders",
        accent="#1E3A8A",
    )
with c2:
    render_kpi_card(
        "Unique SKUs Sold",
        f"{unique_products:,}",
        f"{unique_cats} product categories",
        accent="#0EA5E9",
    )
with c3:
    render_kpi_card(
        "Average Item Price",
        f"R$ {avg_price:,.2f}",
        f"Total item sales: R$ {valid_items['price'].sum():,.0f}",
        accent="#10B981",
    )
with c4:
    render_kpi_card(
        "Average Item Freight",
        f"R$ {avg_freight:,.2f}",
        f"Freight / Price: {(avg_freight * 100 / avg_price) if avg_price > 0 else 0:.1f}%",
        accent="#F59E0B",
    )

col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(chart_top_products(valid_items, metric="revenue", top_n=10), width="stretch")
with col2:
    st.plotly_chart(chart_top_products(valid_items, metric="units", top_n=10), width="stretch")

col3, col4 = st.columns([1.15, 1])
with col3:
    st.plotly_chart(chart_category_pareto(valid_items, top_n=20), width="stretch")
with col4:
    st.plotly_chart(chart_category_price_vs_rating(valid_items), width="stretch")

st.subheader("Category Performance Table")
cat_table = (
    valid_items.groupby("product_category_english_clean", as_index=False)
    .agg(
        units_sold=("order_item_id", "count"),
        orders=("order_id", "nunique"),
        unique_products=("product_id", "nunique"),
        total_revenue=("price", "sum"),
        total_freight=("freight_value", "sum"),
        avg_price=("price", "mean"),
        avg_review_score=("review_score", "mean"),
    )
    .sort_values("total_revenue", ascending=False)
)
total_rev = cat_table["total_revenue"].sum()
cat_table["revenue_share_pct"] = (
    cat_table["total_revenue"] * 100.0 / total_rev if total_rev > 0 else 0.0
).round(2)
cat_table = cat_table.rename(columns={"product_category_english_clean": "category"})

search = st.text_input("Filter categories by name", "")
if search.strip():
    cat_table = cat_table[
        cat_table["category"].str.contains(search.strip(), case=False, na=False)
    ]

st.dataframe(
    cat_table.round(2),
    width="stretch",
    hide_index=True,
)
st.download_button(
    "Download Category Performance (CSV)",
    data=cat_table.round(2).to_csv(index=False).encode("utf-8"),
    file_name="olist_category_performance.csv",
    mime="text/csv",
)
