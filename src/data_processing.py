"""Data ingestion, schema validation, cleaning, and analytical table builder for Olist."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Mapping, Optional, Tuple, Union

import numpy as np
import pandas as pd

from src.config import (
    BRAZIL_STATE_NAMES,
    CORE_TABLES,
    DATA_PROCESSED_DIR,
    DATA_RAW_DIR,
    DATASET_FILES,
    REPORTS_DIR,
    REQUIRED_SCHEMAS,
)

DataSource = Union[Path, str, BinaryIO]


@dataclass
class ValidationResult:
    """Result of validating uploaded or on-disk Olist CSV schemas."""

    is_valid: bool
    present_tables: List[str] = field(default_factory=list)
    missing_core_tables: List[str] = field(default_factory=list)
    missing_optional_tables: List[str] = field(default_factory=list)
    missing_columns: Dict[str, List[str]] = field(default_factory=dict)
    extra_columns: Dict[str, List[str]] = field(default_factory=dict)
    row_counts: Dict[str, int] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


def _clean_zip_prefix(series: pd.Series) -> pd.Series:
    """Convert Brazilian zip code prefixes to zero-padded 5-character strings."""
    cleaned = (
        series.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.replace(r"[^0-9]", "", regex=True)
    )
    return cleaned.where(cleaned.str.len() > 0, pd.NA).str.zfill(5)


def _parse_dates(
    df: pd.DataFrame, cols: List[str]
) -> Tuple[pd.DataFrame, Dict[str, Dict[str, int]]]:
    """Parse timestamp columns and track original nulls vs coerced invalid dates."""
    date_stats: Dict[str, Dict[str, int]] = {}
    for col in cols:
        if col not in df.columns:
            continue
        raw_non_null = int(df[col].notna().sum())
        df[col] = pd.to_datetime(df[col], errors="coerce")
        parsed_non_null = int(df[col].notna().sum())
        invalid_coerced = max(0, raw_non_null - parsed_non_null)
        date_stats[col] = {
            "raw_non_null": raw_non_null,
            "parsed_non_null": parsed_non_null,
            "invalid_coerced_to_nat": invalid_coerced,
            "missing_after": int(df[col].isna().sum()),
        }
    return df, date_stats


def _coerce_numeric(
    df: pd.DataFrame, cols: List[str], integer: bool = False
) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Coerce numeric columns safely without fabricating missing values."""
    coercion_counts: Dict[str, int] = {}
    for col in cols:
        if col not in df.columns:
            continue
        raw_non_null = int(df[col].notna().sum())
        numeric = pd.to_numeric(df[col], errors="coerce")
        parsed_non_null = int(numeric.notna().sum())
        coercion_counts[col] = max(0, raw_non_null - parsed_non_null)
        if integer:
            df[col] = numeric.round().astype("Int64")
        else:
            df[col] = numeric.astype("float64")
    return df, coercion_counts


def _missing_summary(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """Return column-level missing counts and percentages."""
    total = len(df)
    summary: Dict[str, Dict[str, Any]] = {}
    for col in df.columns:
        null_cnt = int(df[col].isna().sum())
        pct = round((null_cnt / total) * 100.0, 2) if total > 0 else 0.0
        summary[col] = {"missing_count": null_cnt, "missing_pct": pct}
    return summary


def identify_table_from_columns(columns: List[str]) -> Optional[str]:
    """Infer Olist table key from a CSV's column headers when filename differs."""
    col_set = set(columns)
    best_match: Optional[str] = None
    best_score = 0
    for table_key, req_cols in REQUIRED_SCHEMAS.items():
        req_set = set(req_cols)
        if req_set.issubset(col_set) and len(req_set) > best_score:
            best_match = table_key
            best_score = len(req_set)
    return best_match


def load_raw_tables(
    raw_dir: Path = DATA_RAW_DIR,
    uploaded_sources: Optional[Mapping[str, DataSource]] = None,
) -> Dict[str, pd.DataFrame]:
    """Load Olist CSV datasets from disk and/or uploaded file buffers.

    If `uploaded_sources` is provided, keys can be logical table names (e.g. 'orders'),
    standard filenames (e.g. 'olist_orders_dataset.csv'), or arbitrary filenames
    identified via column schema matching.
    """
    raw_tables: Dict[str, pd.DataFrame] = {}

    # 1. Load from uploaded_sources first if provided
    filename_to_key = {v: k for k, v in DATASET_FILES.items()}
    if uploaded_sources:
        for name, src in uploaded_sources.items():
            if hasattr(src, "seek"):
                src.seek(0)
            df = pd.read_csv(src, low_memory=False)
            if name in DATASET_FILES:
                key = name
            elif name in filename_to_key:
                key = filename_to_key[name]
            else:
                inferred = identify_table_from_columns(list(df.columns))
                key = inferred if inferred else Path(name).stem
            raw_tables[key] = df

    # 2. Fill any missing tables from raw_dir when available
    if raw_dir and raw_dir.exists():
        for key, filename in DATASET_FILES.items():
            if key in raw_tables:
                continue
            path = raw_dir / filename
            if path.exists() and path.stat().st_size > 0:
                raw_tables[key] = pd.read_csv(path, low_memory=False)

    return raw_tables


def validate_schemas(raw_tables: Mapping[str, pd.DataFrame]) -> ValidationResult:
    """Validate presence of required tables and expected columns."""
    present = sorted(raw_tables.keys())
    missing_core = [t for t in CORE_TABLES if t not in raw_tables]
    optional = [t for t in DATASET_FILES if t not in CORE_TABLES]
    missing_optional = [t for t in optional if t not in raw_tables]

    missing_cols: Dict[str, List[str]] = {}
    extra_cols: Dict[str, List[str]] = {}
    row_counts: Dict[str, int] = {}
    errors: List[str] = []

    if missing_core:
        errors.append(
            f"Missing core required Olist tables: {', '.join(missing_core)}"
        )

    for table_key, df in raw_tables.items():
        row_counts[table_key] = int(len(df))
        if len(df) == 0:
            errors.append(f"Table '{table_key}' is empty (0 rows).")
        expected = REQUIRED_SCHEMAS.get(table_key)
        if expected:
            actual_set = set(df.columns)
            exp_set = set(expected)
            missing = [c for c in expected if c not in actual_set]
            extra = [c for c in df.columns if c not in exp_set]
            if missing:
                missing_cols[table_key] = missing
                errors.append(
                    f"Table '{table_key}' is missing columns: {', '.join(missing)}"
                )
            if extra:
                extra_cols[table_key] = extra

    return ValidationResult(
        is_valid=len(errors) == 0,
        present_tables=present,
        missing_core_tables=missing_core,
        missing_optional_tables=missing_optional,
        missing_columns=missing_cols,
        extra_columns=extra_cols,
        row_counts=row_counts,
        errors=errors,
    )


def _clean_orders(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    pk_dups = int(df.duplicated(subset=["order_id"]).sum())
    df = df.drop_duplicates(subset=["order_id"], keep="first")

    df["order_status"] = df["order_status"].astype("string").str.strip().str.lower()
    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    df, date_stats = _parse_dates(df, date_cols)

    # Drop only rows without order_id or purchase timestamp (cannot place on timeline)
    missing_purchase_ts = int(df["order_purchase_timestamp"].isna().sum())
    df = df.dropna(subset=["order_id", "customer_id", "order_purchase_timestamp"]).copy()

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(df),
        "exact_duplicates_removed": exact_dups,
        "pk_duplicates_removed": pk_dups,
        "dropped_missing_purchase_ts": missing_purchase_ts,
        "date_parsing": date_stats,
        "missing_after": _missing_summary(df),
    }
    return df, stats


def _clean_order_items(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    pk_dups = int(df.duplicated(subset=["order_id", "order_item_id"]).sum())
    df = df.drop_duplicates(subset=["order_id", "order_item_id"], keep="first")

    df, date_stats = _parse_dates(df, ["shipping_limit_date"])
    df, int_coercions = _coerce_numeric(df, ["order_item_id"], integer=True)
    df, float_coercions = _coerce_numeric(df, ["price", "freight_value"], integer=False)

    negative_prices = int((df["price"] < 0).sum()) if "price" in df else 0
    negative_freight = int((df["freight_value"] < 0).sum()) if "freight_value" in df else 0
    df["item_total_value"] = df["price"] + df["freight_value"]

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(df),
        "exact_duplicates_removed": exact_dups,
        "pk_duplicates_removed": pk_dups,
        "numeric_coercions": {**int_coercions, **float_coercions},
        "anomalies": {
            "negative_price_rows": negative_prices,
            "negative_freight_rows": negative_freight,
        },
        "date_parsing": date_stats,
        "missing_after": _missing_summary(df),
    }
    return df, stats


def _clean_payments(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    pk_dups = int(df.duplicated(subset=["order_id", "payment_sequential"]).sum())
    df = df.drop_duplicates(subset=["order_id", "payment_sequential"], keep="first")

    df["payment_type"] = df["payment_type"].astype("string").str.strip().str.lower()
    df, int_coercions = _coerce_numeric(
        df, ["payment_sequential", "payment_installments"], integer=True
    )
    df, float_coercions = _coerce_numeric(df, ["payment_value"], integer=False)

    zero_or_neg_payments = int((df["payment_value"] <= 0).sum())
    not_defined_count = int((df["payment_type"] == "not_defined").sum())

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(df),
        "exact_duplicates_removed": exact_dups,
        "pk_duplicates_removed": pk_dups,
        "numeric_coercions": {**int_coercions, **float_coercions},
        "anomalies": {
            "zero_or_negative_payment_rows": zero_or_neg_payments,
            "not_defined_payment_type_rows": not_defined_count,
        },
        "missing_after": _missing_summary(df),
    }
    return df, stats


def _clean_reviews(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    df, date_stats = _parse_dates(df, ["review_creation_date", "review_answer_timestamp"])
    df, int_coercions = _coerce_numeric(df, ["review_score"], integer=True)

    # Sort by answer timestamp so duplicate (review_id, order_id) keeps latest record
    df = df.sort_values("review_answer_timestamp", na_position="first")
    pk_dups = int(df.duplicated(subset=["review_id", "order_id"]).sum())
    df = df.drop_duplicates(subset=["review_id", "order_id"], keep="last").copy()

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(df),
        "exact_duplicates_removed": exact_dups,
        "pk_duplicates_removed": pk_dups,
        "numeric_coercions": int_coercions,
        "date_parsing": date_stats,
        "missing_after": _missing_summary(df),
    }
    return df, stats


def _clean_customers(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    pk_dups = int(df.duplicated(subset=["customer_id"]).sum())
    df = df.drop_duplicates(subset=["customer_id"], keep="first")

    df["customer_zip_code_prefix"] = _clean_zip_prefix(df["customer_zip_code_prefix"])
    df["customer_city"] = df["customer_city"].astype("string").str.strip().str.title()
    df["customer_state"] = df["customer_state"].astype("string").str.strip().str.upper()
    df["customer_state_name"] = df["customer_state"].map(BRAZIL_STATE_NAMES).fillna("Unknown")

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(df),
        "exact_duplicates_removed": exact_dups,
        "pk_duplicates_removed": pk_dups,
        "unique_customer_ids": int(df["customer_id"].nunique()),
        "unique_customer_unique_ids": int(df["customer_unique_id"].nunique()),
        "missing_after": _missing_summary(df),
    }
    return df, stats


def _clean_products(
    df: pd.DataFrame, translation_df: Optional[pd.DataFrame]
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    pk_dups = int(df.duplicated(subset=["product_id"]).sum())
    df = df.drop_duplicates(subset=["product_id"], keep="first")

    # Fix well-known Olist source typos in exported columns while retaining clean names
    rename_map = {
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    }
    df = df.rename(columns=rename_map)

    numeric_cols = [
        "product_name_length",
        "product_description_length",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ]
    df, num_coercions = _coerce_numeric(df, numeric_cols, integer=False)

    missing_cat_before = int(df["product_category_name"].isna().sum())
    df["product_category_name"] = (
        df["product_category_name"]
        .astype("string")
        .str.strip()
        .fillna("uncategorized")
    )

    if translation_df is not None and not translation_df.empty:
        trans = translation_df.drop_duplicates(subset=["product_category_name"]).copy()
        trans["product_category_name"] = (
            trans["product_category_name"].astype("string").str.strip()
        )
        trans["product_category_name_english"] = (
            trans["product_category_name_english"].astype("string").str.strip()
        )
        df = df.merge(trans, on="product_category_name", how="left")
    else:
        df["product_category_name_english"] = pd.NA

    # Transparent fallback: uncategorized -> 'uncategorized'; untranslated Portuguese -> raw name
    df["product_category_name_english"] = np.where(
        df["product_category_name"] == "uncategorized",
        "uncategorized",
        df["product_category_name_english"].fillna(df["product_category_name"]),
    )
    df["product_category_english_clean"] = (
        pd.Series(df["product_category_name_english"], index=df.index)
        .astype("string")
        .str.replace("_", " ")
        .str.title()
    )

    zero_weight = int((df["product_weight_g"] <= 0).sum()) if "product_weight_g" in df else 0

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(df),
        "exact_duplicates_removed": exact_dups,
        "pk_duplicates_removed": pk_dups,
        "missing_category_labeled_uncategorized": missing_cat_before,
        "numeric_coercions": num_coercions,
        "anomalies": {"zero_or_negative_weight_products": zero_weight},
        "missing_after": _missing_summary(df),
    }
    return df, stats


def _clean_sellers(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    pk_dups = int(df.duplicated(subset=["seller_id"]).sum())
    df = df.drop_duplicates(subset=["seller_id"], keep="first")

    df["seller_zip_code_prefix"] = _clean_zip_prefix(df["seller_zip_code_prefix"])
    df["seller_city"] = df["seller_city"].astype("string").str.strip().str.title()
    df["seller_state"] = df["seller_state"].astype("string").str.strip().str.upper()
    df["seller_state_name"] = df["seller_state"].map(BRAZIL_STATE_NAMES).fillna("Unknown")

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(df),
        "exact_duplicates_removed": exact_dups,
        "pk_duplicates_removed": pk_dups,
        "missing_after": _missing_summary(df),
    }
    return df, stats


def _clean_geolocation(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    df["geolocation_zip_code_prefix"] = _clean_zip_prefix(
        df["geolocation_zip_code_prefix"]
    )
    df, num_coercions = _coerce_numeric(
        df, ["geolocation_lat", "geolocation_lng"], integer=False
    )
    df["geolocation_city"] = (
        df["geolocation_city"].astype("string").str.strip().str.title()
    )
    df["geolocation_state"] = (
        df["geolocation_state"].astype("string").str.strip().str.upper()
    )

    df = df.dropna(subset=["geolocation_zip_code_prefix"])

    # Aggregate to 1 row per zip prefix using median coordinates to prevent join fan-out
    dim_geo = (
        df.groupby("geolocation_zip_code_prefix", as_index=False)
        .agg(
            geolocation_lat=("geolocation_lat", "median"),
            geolocation_lng=("geolocation_lng", "median"),
            geolocation_city=("geolocation_city", "first"),
            geolocation_state=("geolocation_state", "first"),
            coordinate_samples=("geolocation_lat", "count"),
        )
    )

    stats = {
        "raw_rows": raw_rows,
        "clean_rows": len(dim_geo),
        "exact_duplicates_removed": exact_dups,
        "zip_prefix_deduplicated_rows": int(raw_rows - exact_dups - len(dim_geo)),
        "numeric_coercions": num_coercions,
        "missing_after": _missing_summary(dim_geo),
    }
    return dim_geo, stats


def build_analytical_tables(
    raw_tables: Mapping[str, pd.DataFrame],
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Any]]:
    """Clean raw Olist tables, construct analytical star-schema tables, and produce quality report."""
    validation = validate_schemas(raw_tables)
    if not validation.is_valid:
        raise ValueError("Schema validation failed: " + " | ".join(validation.errors))

    table_reports: Dict[str, Any] = {}

    orders_df, table_reports["orders"] = _clean_orders(raw_tables["orders"])
    order_items_df, table_reports["order_items"] = _clean_order_items(
        raw_tables["order_items"]
    )
    payments_df, table_reports["order_payments"] = _clean_payments(
        raw_tables["order_payments"]
    )
    customers_df, table_reports["customers"] = _clean_customers(raw_tables["customers"])
    products_df, table_reports["products"] = _clean_products(
        raw_tables["products"], raw_tables.get("category_translation")
    )
    sellers_df, table_reports["sellers"] = _clean_sellers(raw_tables["sellers"])

    if "order_reviews" in raw_tables:
        reviews_df, table_reports["order_reviews"] = _clean_reviews(
            raw_tables["order_reviews"]
        )
    else:
        reviews_df = pd.DataFrame(
            columns=[
                "review_id",
                "order_id",
                "review_score",
                "review_comment_title",
                "review_comment_message",
                "review_creation_date",
                "review_answer_timestamp",
            ]
        )

    if "geolocation" in raw_tables:
        geo_df, table_reports["geolocation"] = _clean_geolocation(
            raw_tables["geolocation"]
        )
    else:
        geo_df = pd.DataFrame(
            columns=[
                "geolocation_zip_code_prefix",
                "geolocation_lat",
                "geolocation_lng",
                "geolocation_city",
                "geolocation_state",
                "coordinate_samples",
            ]
        )

    # Order-level item aggregates
    items_agg = order_items_df.groupby("order_id", as_index=False).agg(
        item_count=("order_item_id", "count"),
        unique_products=("product_id", "nunique"),
        unique_sellers=("seller_id", "nunique"),
        items_price_total=("price", "sum"),
        freight_total=("freight_value", "sum"),
        order_items_total=("item_total_value", "sum"),
    )

    # Order-level payment aggregates
    pay_sorted = payments_df.sort_values(
        ["order_id", "payment_value", "payment_sequential"],
        ascending=[True, False, True],
    )
    primary_pay = pay_sorted.drop_duplicates(subset=["order_id"], keep="first")[
        ["order_id", "payment_type"]
    ].rename(columns={"payment_type": "primary_payment_type"})

    pay_agg = payments_df.groupby("order_id", as_index=False).agg(
        payment_total=("payment_value", "sum"),
        payment_installments_max=("payment_installments", "max"),
        payment_methods_count=("payment_sequential", "count"),
    )
    pay_agg = pay_agg.merge(primary_pay, on="order_id", how="left")

    # Order-level review aggregates (mean score when multiple reviews exist for one order)
    if not reviews_df.empty:
        rev_agg = reviews_df.groupby("order_id", as_index=False).agg(
            review_score=("review_score", "mean"),
            review_count=("review_id", "count"),
        )
    else:
        rev_agg = pd.DataFrame(columns=["order_id", "review_score", "review_count"])

    # Build fact_orders
    fact_orders = (
        orders_df.merge(
            customers_df[
                [
                    "customer_id",
                    "customer_unique_id",
                    "customer_zip_code_prefix",
                    "customer_city",
                    "customer_state",
                    "customer_state_name",
                ]
            ],
            on="customer_id",
            how="left",
        )
        .merge(items_agg, on="order_id", how="left")
        .merge(pay_agg, on="order_id", how="left")
        .merge(rev_agg, on="order_id", how="left")
    )

    # Delivery metrics computed strictly from real non-null timestamps (no fabrication)
    delivered_mask = (
        fact_orders["order_delivered_customer_date"].notna()
        & fact_orders["order_purchase_timestamp"].notna()
    )
    fact_orders["actual_delivery_days"] = np.where(
        delivered_mask,
        (
            fact_orders["order_delivered_customer_date"]
            - fact_orders["order_purchase_timestamp"]
        ).dt.total_seconds()
        / 86400.0,
        np.nan,
    )
    est_mask = (
        fact_orders["order_estimated_delivery_date"].notna()
        & fact_orders["order_purchase_timestamp"].notna()
    )
    fact_orders["estimated_delivery_days"] = np.where(
        est_mask,
        (
            fact_orders["order_estimated_delivery_date"]
            - fact_orders["order_purchase_timestamp"]
        ).dt.total_seconds()
        / 86400.0,
        np.nan,
    )
    delay_mask = (
        fact_orders["order_delivered_customer_date"].notna()
        & fact_orders["order_estimated_delivery_date"].notna()
    )
    fact_orders["delivery_delay_days"] = np.where(
        delay_mask,
        (
            fact_orders["order_delivered_customer_date"]
            - fact_orders["order_estimated_delivery_date"]
        ).dt.total_seconds()
        / 86400.0,
        np.nan,
    )
    fact_orders["is_late_delivery"] = np.where(
        delay_mask,
        (fact_orders["delivery_delay_days"] > 0).astype("float"),
        np.nan,
    )
    fact_orders["approval_hours"] = np.where(
        fact_orders["order_approved_at"].notna()
        & fact_orders["order_purchase_timestamp"].notna(),
        (
            fact_orders["order_approved_at"]
            - fact_orders["order_purchase_timestamp"]
        ).dt.total_seconds()
        / 3600.0,
        np.nan,
    )

    fact_orders["order_purchase_date"] = fact_orders[
        "order_purchase_timestamp"
    ].dt.strftime("%Y-%m-%d")
    fact_orders["order_purchase_month"] = fact_orders[
        "order_purchase_timestamp"
    ].dt.strftime("%Y-%m")
    fact_orders["order_purchase_year"] = fact_orders[
        "order_purchase_timestamp"
    ].dt.year
    fact_orders["order_purchase_dow"] = fact_orders[
        "order_purchase_timestamp"
    ].dt.day_name()
    fact_orders["order_purchase_hour"] = fact_orders[
        "order_purchase_timestamp"
    ].dt.hour

    # Build enriched fact_order_items
    fact_order_items = (
        order_items_df.merge(
            fact_orders[
                [
                    "order_id",
                    "customer_id",
                    "customer_unique_id",
                    "order_status",
                    "order_purchase_timestamp",
                    "order_purchase_date",
                    "order_purchase_month",
                    "customer_city",
                    "customer_state",
                    "customer_state_name",
                    "delivery_delay_days",
                    "is_late_delivery",
                    "review_score",
                ]
            ],
            on="order_id",
            how="left",
        )
        .merge(
            products_df[
                [
                    "product_id",
                    "product_category_name",
                    "product_category_name_english",
                    "product_category_english_clean",
                    "product_weight_g",
                ]
            ],
            on="product_id",
            how="left",
        )
        .merge(
            sellers_df[["seller_id", "seller_city", "seller_state"]],
            on="seller_id",
            how="left",
        )
    )

    # Referential integrity & completeness metrics
    orders_without_items = int(
        (~orders_df["order_id"].isin(order_items_df["order_id"])).sum()
    )
    orders_without_payments = int(
        (~orders_df["order_id"].isin(payments_df["order_id"])).sum()
    )
    items_without_product = int(
        (~order_items_df["product_id"].isin(products_df["product_id"])).sum()
    )
    items_without_seller = int(
        (~order_items_df["seller_id"].isin(sellers_df["seller_id"])).sum()
    )
    delivered_orders = int((fact_orders["order_status"] == "delivered").sum())
    delivered_missing_ts = int(
        (
            (fact_orders["order_status"] == "delivered")
            & fact_orders["order_delivered_customer_date"].isna()
        ).sum()
    )

    quality_report: Dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "schema_validation": {
            "is_valid": validation.is_valid,
            "present_tables": validation.present_tables,
            "missing_optional_tables": validation.missing_optional_tables,
        },
        "table_summaries": table_reports,
        "referential_integrity": {
            "orders_without_items": orders_without_items,
            "orders_without_payments": orders_without_payments,
            "order_items_without_product": items_without_product,
            "order_items_without_seller": items_without_seller,
            "delivered_orders_total": delivered_orders,
            "delivered_orders_missing_delivery_timestamp": delivered_missing_ts,
        },
        "analytical_tables": {
            "fact_orders_rows": int(len(fact_orders)),
            "fact_order_items_rows": int(len(fact_order_items)),
            "dim_customers_rows": int(len(customers_df)),
            "dim_products_rows": int(len(products_df)),
            "dim_sellers_rows": int(len(sellers_df)),
            "dim_geolocation_rows": int(len(geo_df)),
            "fact_payments_rows": int(len(payments_df)),
            "fact_reviews_rows": int(len(reviews_df)),
        },
    }

    tables: Dict[str, pd.DataFrame] = {
        "fact_orders": fact_orders,
        "fact_order_items": fact_order_items,
        "dim_customers": customers_df,
        "dim_products": products_df,
        "dim_sellers": sellers_df,
        "dim_geolocation": geo_df,
        "fact_payments": payments_df,
        "fact_reviews": reviews_df,
    }
    return tables, quality_report


def save_quality_report(
    quality_report: Mapping[str, Any], reports_dir: Path = REPORTS_DIR
) -> Tuple[Path, Path]:
    """Write the data quality report to JSON and Markdown files."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    json_path = reports_dir / "data_quality_report.json"
    md_path = reports_dir / "data_quality_report.md"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(quality_report, f, indent=2, default=str)

    lines: List[str] = [
        "# Olist E-Commerce Data Quality Report",
        "",
        f"Generated (UTC): `{quality_report['generated_at_utc']}`",
        "",
        "## 1. Table Cleaning & Deduplication Summary",
        "",
        "| Table | Raw Rows | Clean Rows | Exact Dups Removed | PK Dups Removed |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for t_name, stats in quality_report["table_summaries"].items():
        pk_or_zip = stats.get(
            "pk_duplicates_removed", stats.get("zip_prefix_deduplicated_rows", 0)
        )
        lines.append(
            f"| `{t_name}` | {stats['raw_rows']:,} | {stats['clean_rows']:,} | "
            f"{stats['exact_duplicates_removed']:,} | {pk_or_zip:,} |"
        )

    ri = quality_report["referential_integrity"]
    lines.extend(
        [
            "",
            "## 2. Referential Integrity & Completeness Checks",
            "",
            f"- Orders without line items: **{ri['orders_without_items']:,}** (e.g., canceled/unavailable orders)",
            f"- Orders without payment records: **{ri['orders_without_payments']:,}**",
            f"- Order items without matching product: **{ri['order_items_without_product']:,}**",
            f"- Order items without matching seller: **{ri['order_items_without_seller']:,}**",
            f"- Delivered orders missing delivery timestamp: **{ri['delivered_orders_missing_delivery_timestamp']:,}** / {ri['delivered_orders_total']:,} (kept as NULL/NaT; never fabricated)",
            "",
            "## 3. Missing Values by Table & Column (Post-Cleaning)",
            "",
        ]
    )

    for t_name, stats in quality_report["table_summaries"].items():
        missing_cols = {
            c: m
            for c, m in stats.get("missing_after", {}).items()
            if m["missing_count"] > 0
        }
        lines.append(f"### `{t_name}`")
        if not missing_cols:
            lines.append("- No missing values remaining.")
        else:
            lines.append("| Column | Missing Count | Missing % |")
            lines.append("| --- | ---: | ---: |")
            for col, m in missing_cols.items():
                lines.append(
                    f"| `{col}` | {m['missing_count']:,} | {m['missing_pct']:.2f}% |"
                )
        lines.append("")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return json_path, md_path


def save_processed_tables(
    tables: Mapping[str, pd.DataFrame],
    processed_dir: Path = DATA_PROCESSED_DIR,
) -> Dict[str, Path]:
    """Persist cleaned analytical tables as CSV files in data/processed/."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: Dict[str, Path] = {}
    for name, df in tables.items():
        out_path = processed_dir / f"{name}.csv"
        df.to_csv(out_path, index=False)
        saved_paths[name] = out_path
    return saved_paths


def run_processing_pipeline(
    raw_dir: Path = DATA_RAW_DIR,
    processed_dir: Path = DATA_PROCESSED_DIR,
    reports_dir: Path = REPORTS_DIR,
    uploaded_sources: Optional[Mapping[str, DataSource]] = None,
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Any]]:
    """Execute end-to-end loading, validation, cleaning, persistence, and reporting."""
    raw_tables = load_raw_tables(raw_dir=raw_dir, uploaded_sources=uploaded_sources)
    tables, quality_report = build_analytical_tables(raw_tables)
    save_processed_tables(tables, processed_dir=processed_dir)
    save_quality_report(quality_report, reports_dir=reports_dir)
    return tables, quality_report
