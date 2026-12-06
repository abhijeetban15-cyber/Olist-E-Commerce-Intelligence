"""Automated test suite for data processing, SQLite queries, RFM, and insights."""

from __future__ import annotations

from pathlib import Path
import sqlite3

import pandas as pd
import pytest

from src.config import BUSINESS_QUERIES_SQL_PATH, DB_PATH
from src.data_processing import (
    build_analytical_tables,
    identify_table_from_columns,
    validate_schemas,
)
from src.database import build_sqlite_database, parse_named_queries, run_all_business_queries
from src.eda import compute_executive_kpis
from src.insights import generate_business_insights
from src.rfm_segmentation import compute_rfm


def _make_sample_raw_tables() -> dict[str, pd.DataFrame]:
    """Build a small deterministic Olist-compatible synthetic fixture for unit tests."""
    orders = pd.DataFrame(
        {
            "order_id": ["o1", "o2", "o3", "o4", "o5", "o5"],  # o5 duplicate PK
            "customer_id": ["c1", "c2", "c3", "c4", "c5", "c5"],
            "order_status": [
                "delivered",
                "delivered",
                "delivered",
                "canceled",
                "delivered",
                "delivered",
            ],
            "order_purchase_timestamp": [
                "2018-01-10 10:00:00",
                "2018-05-15 14:30:00",
                "2018-08-20 09:15:00",
                "2018-08-22 11:00:00",
                "2018-08-25 18:00:00",
                "2018-08-25 18:00:00",
            ],
            "order_approved_at": [
                "2018-01-10 10:30:00",
                "2018-05-15 15:00:00",
                "2018-08-20 09:45:00",
                None,
                "2018-08-25 18:20:00",
                "2018-08-25 18:20:00",
            ],
            "order_delivered_carrier_date": [
                "2018-01-12 08:00:00",
                "2018-05-16 08:00:00",
                "2018-08-21 08:00:00",
                None,
                "2018-08-26 08:00:00",
                "2018-08-26 08:00:00",
            ],
            "order_delivered_customer_date": [
                "2018-01-15 12:00:00",
                "2018-05-25 12:00:00",  # late
                "2018-08-24 12:00:00",
                None,  # must remain NaT, not fabricated
                None,  # delivered missing timestamp -> must remain NaT
                None,
            ],
            "order_estimated_delivery_date": [
                "2018-01-20 00:00:00",
                "2018-05-22 00:00:00",
                "2018-08-30 00:00:00",
                "2018-09-01 00:00:00",
                "2018-09-02 00:00:00",
                "2018-09-02 00:00:00",
            ],
        }
    )
    order_items = pd.DataFrame(
        {
            "order_id": ["o1", "o2", "o3", "o5"],
            "order_item_id": [1, 1, 1, 1],
            "product_id": ["p1", "p2", "p1", "p2"],
            "seller_id": ["s1", "s1", "s2", "s2"],
            "shipping_limit_date": [
                "2018-01-14 00:00:00",
                "2018-05-19 00:00:00",
                "2018-08-24 00:00:00",
                "2018-08-29 00:00:00",
            ],
            "price": [100.0, 250.0, 120.0, 300.0],
            "freight_value": [15.0, 25.0, 15.0, 30.0],
        }
    )
    order_payments = pd.DataFrame(
        {
            "order_id": ["o1", "o2", "o3", "o4", "o5"],
            "payment_sequential": [1, 1, 1, 1, 1],
            "payment_type": ["credit_card", "boleto", "credit_card", "voucher", "credit_card"],
            "payment_installments": [1, 1, 6, 1, 8],
            "payment_value": [115.0, 275.0, 135.0, 50.0, 330.0],
        }
    )
    customers = pd.DataFrame(
        {
            "customer_id": ["c1", "c2", "c3", "c4", "c5"],
            "customer_unique_id": ["u1", "u2", "u1", "u3", "u4"],  # u1 is repeat buyer
            "customer_zip_code_prefix": [1001, 20040, 1001, 30110, 40020],
            "customer_city": ["sao paulo", "rio de janeiro", "sao paulo", "belo horizonte", "salvador"],
            "customer_state": ["sp", "rj", "sp", "mg", "ba"],
        }
    )
    products = pd.DataFrame(
        {
            "product_id": ["p1", "p2"],
            "product_category_name": ["beleza_saude", None],
            "product_name_lenght": [40, None],
            "product_description_lenght": [200, None],
            "product_photos_qty": [2, None],
            "product_weight_g": [500, 1200],
            "product_length_cm": [20, 30],
            "product_height_cm": [10, 15],
            "product_width_cm": [15, 20],
        }
    )
    sellers = pd.DataFrame(
        {
            "seller_id": ["s1", "s2"],
            "seller_zip_code_prefix": [1001, 80010],
            "seller_city": ["sao paulo", "curitiba"],
            "seller_state": ["SP", "PR"],
        }
    )
    reviews = pd.DataFrame(
        {
            "review_id": ["r1", "r2", "r3", "r5"],
            "order_id": ["o1", "o2", "o3", "o5"],
            "review_score": [5, 1, 5, 4],
            "review_comment_title": [None, "Atrasou", None, None],
            "review_comment_message": [None, "Chegou atrasado", None, None],
            "review_creation_date": [
                "2018-01-16 00:00:00",
                "2018-05-26 00:00:00",
                "2018-08-25 00:00:00",
                "2018-08-30 00:00:00",
            ],
            "review_answer_timestamp": [
                "2018-01-16 10:00:00",
                "2018-05-26 12:00:00",
                "2018-08-25 14:00:00",
                "2018-08-30 16:00:00",
            ],
        }
    )
    geolocation = pd.DataFrame(
        {
            "geolocation_zip_code_prefix": [1001, 1001, 20040],
            "geolocation_lat": [-23.55, -23.57, -22.90],
            "geolocation_lng": [-46.63, -46.65, -43.17],
            "geolocation_city": ["sao paulo", "sao paulo", "rio de janeiro"],
            "geolocation_state": ["SP", "SP", "RJ"],
        }
    )
    translation = pd.DataFrame(
        {
            "product_category_name": ["beleza_saude"],
            "product_category_name_english": ["health_beauty"],
        }
    )
    return {
        "orders": orders,
        "order_items": order_items,
        "order_payments": order_payments,
        "customers": customers,
        "products": products,
        "sellers": sellers,
        "order_reviews": reviews,
        "geolocation": geolocation,
        "category_translation": translation,
    }


def test_schema_validation_and_table_identification() -> None:
    raw = _make_sample_raw_tables()
    res = validate_schemas(raw)
    assert res.is_valid
    assert identify_table_from_columns(list(raw["orders"].columns)) == "orders"

    broken = {k: v for k, v in raw.items() if k != "orders"}
    res_missing = validate_schemas(broken)
    assert not res_missing.is_valid
    assert "orders" in res_missing.missing_core_tables


def test_cleaning_preserves_nulls_and_deduplicates() -> None:
    raw = _make_sample_raw_tables()
    tables, qr = build_analytical_tables(raw)

    orders = tables["fact_orders"]
    # Duplicate o5 removed -> 5 unique orders
    assert len(orders) == 5
    assert qr["table_summaries"]["orders"]["exact_duplicates_removed"] == 1

    # Missing delivery timestamps must remain NaT (never fabricated)
    o5 = orders[orders["order_id"] == "o5"].iloc[0]
    assert pd.isna(o5["order_delivered_customer_date"])
    assert pd.isna(o5["actual_delivery_days"])

    # Zip code zero-padded to 5 chars
    cust = tables["dim_customers"]
    assert set(cust["customer_zip_code_prefix"].str.len()) == {5}

    # Geolocation aggregated to 1 row per unique zip prefix
    geo = tables["dim_geolocation"]
    assert len(geo) == 2

    # Missing category labeled explicitly as 'uncategorized'
    prods = tables["dim_products"]
    p2 = prods[prods["product_id"] == "p2"].iloc[0]
    assert p2["product_category_name_english"] == "uncategorized"


def test_sqlite_build_queries_rfm_and_insights(tmp_path: Path) -> None:
    raw = _make_sample_raw_tables()
    tables, _ = build_analytical_tables(raw)
    db_file = tmp_path / "test_olist.db"
    build_sqlite_database(tables, db_path=db_file)

    queries = parse_named_queries(BUSINESS_QUERIES_SQL_PATH)
    assert len(queries) >= 15

    results = run_all_business_queries(db_path=db_file)
    assert len(results) == len(queries)
    repeat_df = results["q10_repeat_purchase_rate"]["data"]
    assert int(repeat_df.iloc[0]["repeat_customers"]) == 1  # u1

    rfm_df, rfm_summary, snapshot_date = compute_rfm(tables["fact_orders"])
    assert len(rfm_df) == 3  # u1, u2, u4 (u3 was canceled)
    assert snapshot_date > tables["fact_orders"]["order_purchase_timestamp"].max()
    assert not rfm_summary.empty

    kpis = compute_executive_kpis(tables["fact_orders"], tables["fact_order_items"])
    assert kpis["total_orders"] == 5

    insights = generate_business_insights(
        tables["fact_orders"],
        tables["fact_order_items"],
        tables["fact_payments"],
        rfm_summary,
    )
    assert len(insights) >= 5
    for ins in insights:
        assert ins.what_happened and ins.what_data_shows and ins.why_it_matters and ins.what_to_do


@pytest.mark.skipif(not DB_PATH.exists(), reason="Full Olist SQLite DB not built")
def test_real_olist_database_integrity() -> None:
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cnt = pd.read_sql_query("SELECT COUNT(*) AS n FROM fact_orders", conn).iloc[0]["n"]
        assert int(cnt) == 99441
    finally:
        conn.close()

    results = run_all_business_queries(db_path=DB_PATH)
    assert len(results) >= 15
    for qid, payload in results.items():
        df = payload["data"]
        assert isinstance(df, pd.DataFrame)
        assert not df.empty, f"Query {qid} returned empty DataFrame"


@pytest.mark.skipif(not DB_PATH.exists(), reason="Processed workspace not built")
def test_streamlit_all_six_pages_render() -> None:
    from streamlit.testing.v1 import AppTest

    pages = [
        "pages/2_sales_analytics.py",
        "pages/3_product_analytics.py",
        "pages/4_customer_analytics.py",
        "pages/5_regional_analytics.py",
        "pages/6_business_insights.py",
    ]
    app_path = Path(__file__).resolve().parent.parent / "dashboard" / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=45)
    at.run()
    assert not at.exception
    assert len(at.get("plotly_chart")) == 4

    for page_path in pages:
        at.switch_page(page_path).run()
        assert not at.exception, f"Streamlit exception on {page_path}: {at.exception}"

