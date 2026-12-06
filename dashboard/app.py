"""Main Streamlit entrypoint for the Olist E-Commerce Sales & Customer Intelligence Dashboard."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.utils import (  # noqa: E402
    inject_css,
    load_processed_workspace,
    render_sidebar_and_filters,
)
from src.config import DATA_RAW_DIR  # noqa: E402
from src.pipeline import run_full_pipeline  # noqa: E402

st.set_page_config(
    page_title="Olist E-Commerce Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()

cache_buster = st.session_state.get("cache_buster", 0)
data = load_processed_workspace(cache_buster=cache_buster)

# Auto-build processed tables on first launch if raw CSVs are already on disk
if not data and (DATA_RAW_DIR / "olist_orders_dataset.csv").exists():
    with st.spinner("Running initial data processing and SQLite build..."):
        run_full_pipeline()
    data = load_processed_workspace(cache_buster=cache_buster + 1)

filtered_orders, filtered_items = render_sidebar_and_filters(data)

st.session_state["workspace_data"] = data
st.session_state["filtered_orders"] = filtered_orders
st.session_state["filtered_items"] = filtered_items

pages = [
    st.Page("pages/1_executive_overview.py", title="Executive Overview", icon="🏛️"),
    st.Page("pages/2_sales_analytics.py", title="Sales Analytics", icon="📈"),
    st.Page("pages/3_product_analytics.py", title="Product Analytics", icon="📦"),
    st.Page("pages/4_customer_analytics.py", title="Customer Analytics", icon="👥"),
    st.Page("pages/5_regional_analytics.py", title="Regional Analytics", icon="🗺️"),
    st.Page("pages/6_business_insights.py", title="Business Insights", icon="💡"),
]

pg = st.navigation(pages)
pg.run()
