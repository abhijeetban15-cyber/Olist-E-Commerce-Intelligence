"""Shared data loading, filtering, styling, and CSV upload helpers for Streamlit."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DATA_PROCESSED_DIR, DATA_RAW_DIR, DB_PATH, REPORTS_DIR  # noqa: E402
from src.data_processing import (  # noqa: E402
    build_analytical_tables,
    load_raw_tables,
    save_processed_tables,
    save_quality_report,
    validate_schemas,
)
from src.database import (  # noqa: E402
    build_sqlite_database,
    export_sql_summary_report,
    run_all_business_queries,
)
from src.insights import (  # noqa: E402
    generate_business_insights,
    save_business_insights_report,
)
from src.rfm_segmentation import compute_rfm, save_rfm_outputs  # noqa: E402


CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    .kpi-card {
        background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFC 100%);
        border: 1px solid #E2E8F0;
        border-left: 4px solid #1E3A8A;
        border-radius: 10px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
        margin-bottom: 0.75rem;
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.25rem;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #475569;
        margin-top: 0.3rem;
    }
    .insight-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
    }
    .insight-badge {
        display: inline-block;
        background: #EFF6FF;
        color: #1D4ED8;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        margin-bottom: 0.45rem;
    }
</style>
"""


def inject_css() -> None:
    """Inject consistent custom CSS for KPI cards and executive layout."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_kpi_card(label: str, value: str, subtitle: str = "", accent: str = "#1E3A8A") -> None:
    """Render a styled KPI metric card."""
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left-color: {accent};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Loading analytical datasets...")
def load_processed_workspace(cache_buster: int = 0) -> Dict[str, Any]:
    """Load processed analytical tables, RFM outputs, and quality report from disk."""
    _ = cache_buster
    required_files = [
        DATA_PROCESSED_DIR / "fact_orders.csv",
        DATA_PROCESSED_DIR / "fact_order_items.csv",
        DATA_PROCESSED_DIR / "fact_payments.csv",
    ]
    if not all(p.exists() for p in required_files):
        return {}

    fact_orders = pd.read_csv(DATA_PROCESSED_DIR / "fact_orders.csv", low_memory=False)
    fact_orders["order_purchase_timestamp"] = pd.to_datetime(
        fact_orders["order_purchase_timestamp"], errors="coerce"
    )
    fact_orders["order_delivered_customer_date"] = pd.to_datetime(
        fact_orders["order_delivered_customer_date"], errors="coerce"
    )
    fact_orders["order_estimated_delivery_date"] = pd.to_datetime(
        fact_orders["order_estimated_delivery_date"], errors="coerce"
    )

    fact_items = pd.read_csv(DATA_PROCESSED_DIR / "fact_order_items.csv", low_memory=False)
    fact_items["order_purchase_timestamp"] = pd.to_datetime(
        fact_items["order_purchase_timestamp"], errors="coerce"
    )

    fact_payments = pd.read_csv(DATA_PROCESSED_DIR / "fact_payments.csv", low_memory=False)
    dim_customers = pd.read_csv(DATA_PROCESSED_DIR / "dim_customers.csv", low_memory=False)
    dim_products = pd.read_csv(DATA_PROCESSED_DIR / "dim_products.csv", low_memory=False)
    dim_sellers = pd.read_csv(DATA_PROCESSED_DIR / "dim_sellers.csv", low_memory=False)

    geo_path = DATA_PROCESSED_DIR / "dim_geolocation.csv"
    dim_geo = pd.read_csv(geo_path, low_memory=False) if geo_path.exists() else pd.DataFrame()

    rfm_path = DATA_PROCESSED_DIR / "rfm_customer_segments.csv"
    if rfm_path.exists():
        rfm_df = pd.read_csv(rfm_path, low_memory=False)
        rfm_summary_path = REPORTS_DIR / "rfm_segment_summary.csv"
        rfm_summary = (
            pd.read_csv(rfm_summary_path)
            if rfm_summary_path.exists()
            else compute_rfm(fact_orders)[1]
        )
        snapshot_date = fact_orders["order_purchase_timestamp"].max() + pd.Timedelta(days=1)
    else:
        rfm_df, rfm_summary, snapshot_date = compute_rfm(fact_orders)

    qr_path = REPORTS_DIR / "data_quality_report.json"
    quality_report = (
        json.loads(qr_path.read_text(encoding="utf-8")) if qr_path.exists() else {}
    )

    return {
        "fact_orders": fact_orders,
        "fact_order_items": fact_items,
        "fact_payments": fact_payments,
        "dim_customers": dim_customers,
        "dim_products": dim_products,
        "dim_sellers": dim_sellers,
        "dim_geolocation": dim_geo,
        "rfm_df": rfm_df,
        "rfm_summary": rfm_summary,
        "snapshot_date": snapshot_date,
        "quality_report": quality_report,
    }


def process_uploaded_csvs(uploaded_files: List[Any]) -> Tuple[bool, str]:
    """Validate, clean, and persist user-uploaded Olist CSV files."""
    if not uploaded_files:
        return False, "Please select at least one CSV file to upload."

    uploaded_sources = {f.name: f for f in uploaded_files}
    try:
        raw_tables = load_raw_tables(
            raw_dir=DATA_RAW_DIR, uploaded_sources=uploaded_sources
        )
        validation = validate_schemas(raw_tables)
        if not validation.is_valid:
            return False, "Schema validation failed: " + " | ".join(validation.errors)

        tables, quality_report = build_analytical_tables(raw_tables)
        save_processed_tables(tables, processed_dir=DATA_PROCESSED_DIR)
        save_quality_report(quality_report, reports_dir=REPORTS_DIR)
        build_sqlite_database(tables=tables, db_path=DB_PATH)
        sql_results = run_all_business_queries(
            db_path=DB_PATH, export_csv_dir=REPORTS_DIR / "sql_outputs"
        )
        export_sql_summary_report(sql_results, reports_dir=REPORTS_DIR)
        rfm_df, rfm_summary, snapshot_date = compute_rfm(tables["fact_orders"])
        save_rfm_outputs(rfm_df, rfm_summary, snapshot_date)
        insights = generate_business_insights(
            tables["fact_orders"],
            tables["fact_order_items"],
            tables["fact_payments"],
            rfm_summary,
        )
        save_business_insights_report(insights, reports_dir=REPORTS_DIR)
        return True, (
            f"Successfully validated and processed {len(uploaded_files)} uploaded CSV(s) "
            f"({len(tables['fact_orders']):,} orders, {len(tables['fact_order_items']):,} items)."
        )
    except Exception as exc:  # noqa: BLE001
        return False, f"Processing failed: {exc}"


def render_sidebar_and_filters(data: Dict[str, Any]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Render shared sidebar CSV uploader, global date/category filters, and return filtered data."""
    with st.sidebar:
        st.markdown("### Data Source & Upload")
        with st.expander("Upload Olist CSV Files", expanded=not bool(data)):
            st.caption(
                "Upload one or more Olist CSVs (e.g., `olist_orders_dataset.csv`). "
                "Missing tables fall back to `data/raw/` if present. Missing values are "
                "never fabricated."
            )
            uploaded = st.file_uploader(
                "Select CSV files",
                type=["csv"],
                accept_multiple_files=True,
                key="csv_uploader",
            )
            if st.button("Validate & Run Pipeline", width="stretch"):
                with st.spinner("Validating schemas, cleaning data, and rebuilding SQLite DB..."):
                    ok, msg = process_uploaded_csvs(uploaded)
                if ok:
                    st.session_state["cache_buster"] = (
                        st.session_state.get("cache_buster", 0) + 1
                    )
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        if not data:
            return pd.DataFrame(), pd.DataFrame()

        orders_df: pd.DataFrame = data["fact_orders"]
        items_df: pd.DataFrame = data["fact_order_items"]

        st.divider()
        st.markdown("### Global Filters")

        min_date = orders_df["order_purchase_timestamp"].min().date()
        max_date = orders_df["order_purchase_timestamp"].max().date()
        date_range = st.date_input(
            "Purchase Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key="global_date_range",
        )
        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
        else:
            start_dt, end_dt = pd.Timestamp(min_date), pd.Timestamp(max_date) + pd.Timedelta(days=1)

        all_categories = sorted(
            items_df["product_category_english_clean"].dropna().unique().tolist()
        )
        selected_cats = st.multiselect(
            "Product Categories (empty = all)",
            options=all_categories,
            default=[],
            key="global_categories",
        )

        all_statuses = sorted(orders_df["order_status"].dropna().unique().tolist())
        selected_statuses = st.multiselect(
            "Order Statuses (empty = all)",
            options=all_statuses,
            default=[],
            key="global_statuses",
        )

        # Apply filters consistently to orders and items
        mask_orders = (orders_df["order_purchase_timestamp"] >= start_dt) & (
            orders_df["order_purchase_timestamp"] < end_dt
        )
        if selected_statuses:
            mask_orders &= orders_df["order_status"].isin(selected_statuses)

        filtered_orders = orders_df[mask_orders].copy()

        mask_items = (items_df["order_purchase_timestamp"] >= start_dt) & (
            items_df["order_purchase_timestamp"] < end_dt
        )
        if selected_statuses:
            mask_items &= items_df["order_status"].isin(selected_statuses)
        if selected_cats:
            mask_items &= items_df["product_category_english_clean"].isin(selected_cats)

        filtered_items = items_df[mask_items].copy()

        # When category filter is active, restrict filtered_orders to orders containing those categories
        if selected_cats:
            matching_order_ids = set(filtered_items["order_id"].unique())
            filtered_orders = filtered_orders[
                filtered_orders["order_id"].isin(matching_order_ids)
            ].copy()

        st.divider()
        st.caption(
            f"Filtered scope: **{len(filtered_orders):,}** orders | "
            f"**{len(filtered_items):,}** items"
        )
        return filtered_orders, filtered_items
