"""Exploratory Data Analysis computations and interactive Plotly chart builders."""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PALETTE = [
    "#1E3A8A",  # Deep Indigo
    "#0EA5E9",  # Sky Blue
    "#10B981",  # Emerald
    "#F59E0B",  # Amber
    "#EF4444",  # Coral Red
    "#8B5CF6",  # Violet
    "#14B8A6",  # Teal
]

SEGMENT_COLORS: Dict[str, str] = {
    "Champions": "#10B981",
    "Loyal Customers": "#0EA5E9",
    "New Customers": "#6366F1",
    "Potential Loyalists": "#14B8A6",
    "Needs Attention": "#F59E0B",
    "At-Risk Customers": "#F97316",
    "Lost Customers": "#EF4444",
}


def _apply_layout(fig: go.Figure, title: str, height: int = 420) -> go.Figure:
    """Apply consistent, clean styling across all Plotly figures."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#0F172A")),
        template="plotly_white",
        height=height,
        margin=dict(l=40, r=24, t=56, b=40),
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#334155"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF"),
    )
    return fig


def compute_executive_kpis(
    orders_df: pd.DataFrame, items_df: pd.DataFrame
) -> Dict[str, float]:
    """Compute core KPI metrics on a (potentially filtered) orders & items slice."""
    valid_orders = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])]
    total_orders = int(orders_df["order_id"].nunique())
    valid_order_count = int(valid_orders["order_id"].nunique())
    delivered_count = int((orders_df["order_status"] == "delivered").sum())
    unique_customers = int(valid_orders["customer_unique_id"].nunique())

    total_revenue = float(valid_orders["payment_total"].fillna(0).sum())
    product_revenue = float(items_df.loc[
        ~items_df["order_status"].isin(["canceled", "unavailable"]), "price"
    ].fillna(0).sum()) if not items_df.empty else 0.0
    freight_revenue = float(items_df.loc[
        ~items_df["order_status"].isin(["canceled", "unavailable"]), "freight_value"
    ].fillna(0).sum()) if not items_df.empty else 0.0

    aov = total_revenue / valid_order_count if valid_order_count > 0 else 0.0

    # Repeat purchase rate on valid orders
    cust_counts = valid_orders.groupby("customer_unique_id")["order_id"].nunique()
    repeat_rate = (
        float((cust_counts >= 2).sum()) * 100.0 / len(cust_counts)
        if len(cust_counts) > 0
        else 0.0
    )

    delivered_valid = orders_df[
        (orders_df["order_status"] == "delivered")
        & orders_df["is_late_delivery"].notna()
    ]
    late_rate = (
        float(delivered_valid["is_late_delivery"].mean()) * 100.0
        if len(delivered_valid) > 0
        else 0.0
    )
    avg_delivery_days = (
        float(delivered_valid["actual_delivery_days"].mean())
        if len(delivered_valid) > 0
        else 0.0
    )
    avg_review = (
        float(valid_orders["review_score"].mean())
        if valid_orders["review_score"].notna().any()
        else 0.0
    )

    return {
        "total_orders": total_orders,
        "valid_orders": valid_order_count,
        "delivered_orders": delivered_count,
        "unique_customers": unique_customers,
        "total_revenue": round(total_revenue, 2),
        "product_revenue": round(product_revenue, 2),
        "freight_revenue": round(freight_revenue, 2),
        "aov": round(aov, 2),
        "repeat_rate_pct": round(repeat_rate, 2),
        "late_delivery_rate_pct": round(late_rate, 2),
        "avg_delivery_days": round(avg_delivery_days, 2),
        "avg_review_score": round(avg_review, 2),
    }


def chart_monthly_revenue_and_orders(orders_df: pd.DataFrame) -> go.Figure:
    """Dual-axis chart of Monthly Revenue (bar) and Order Volume (line)."""
    valid = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])]
    monthly = (
        valid.groupby("order_purchase_month", as_index=False)
        .agg(
            total_revenue=("payment_total", "sum"),
            total_orders=("order_id", "nunique"),
            aov=("payment_total", "mean"),
        )
        .sort_values("order_purchase_month")
    )

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=monthly["order_purchase_month"],
            y=monthly["total_revenue"],
            name="Revenue (R$)",
            marker_color=PALETTE[0],
            opacity=0.85,
            hovertemplate="Month: %{x}<br>Revenue: R$ %{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["order_purchase_month"],
            y=monthly["total_orders"],
            name="Orders",
            mode="lines+markers",
            line=dict(color=PALETTE[2], width=2.5),
            marker=dict(size=6),
            hovertemplate="Month: %{x}<br>Orders: %{y:,}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Revenue (R$)", secondary_y=False)
    fig.update_yaxes(title_text="Order Count", secondary_y=True)
    fig.update_xaxes(title_text="Month")
    return _apply_layout(fig, "Monthly Revenue & Order Volume Trend")


def chart_mom_growth(orders_df: pd.DataFrame) -> go.Figure:
    """Bar chart showing Month-over-Month Revenue Growth %."""
    valid = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])]
    monthly = (
        valid.groupby("order_purchase_month", as_index=False)["payment_total"]
        .sum()
        .sort_values("order_purchase_month")
    )
    monthly["mom_pct"] = monthly["payment_total"].pct_change() * 100.0
    monthly = monthly.dropna(subset=["mom_pct"])
    colors = [PALETTE[2] if v >= 0 else PALETTE[4] for v in monthly["mom_pct"]]

    fig = go.Figure(
        go.Bar(
            x=monthly["order_purchase_month"],
            y=monthly["mom_pct"],
            marker_color=colors,
            hovertemplate="Month: %{x}<br>MoM Growth: %{y:.2f}%<extra></extra>",
        )
    )
    fig.update_xaxes(title_text="Month")
    fig.update_yaxes(title_text="MoM Revenue Growth (%)")
    return _apply_layout(fig, "Month-over-Month Revenue Growth (%)")


def chart_order_status_breakdown(orders_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of orders by status."""
    status_df = (
        orders_df.groupby("order_status", as_index=False)["order_id"]
        .nunique()
        .rename(columns={"order_id": "order_count"})
        .sort_values("order_count", ascending=True)
    )
    status_df["share_pct"] = (
        status_df["order_count"] * 100.0 / status_df["order_count"].sum()
    ).round(2)

    fig = px.bar(
        status_df,
        x="order_count",
        y="order_status",
        orientation="h",
        text=status_df.apply(
            lambda r: f"{int(r['order_count']):,} ({r['share_pct']:.2f}%)", axis=1
        ),
        color_discrete_sequence=[PALETTE[1]],
    )
    fig.update_traces(textposition="outside")
    fig.update_xaxes(title_text="Orders")
    fig.update_yaxes(title_text="Order Status")
    return _apply_layout(fig, "Order Status Distribution")


def chart_aov_and_freight_trend(orders_df: pd.DataFrame) -> go.Figure:
    """Line chart tracking monthly Average Order Value and average freight cost."""
    valid = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])]
    monthly = (
        valid.groupby("order_purchase_month", as_index=False)
        .agg(
            aov=("payment_total", "mean"),
            avg_freight=("freight_total", "mean"),
        )
        .sort_values("order_purchase_month")
    )
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly["order_purchase_month"],
            y=monthly["aov"],
            name="Avg Order Value (R$)",
            mode="lines+markers",
            line=dict(color=PALETTE[0], width=2.5),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["order_purchase_month"],
            y=monthly["avg_freight"],
            name="Avg Freight per Order (R$)",
            mode="lines+markers",
            line=dict(color=PALETTE[3], width=2.5),
        )
    )
    fig.update_xaxes(title_text="Month")
    fig.update_yaxes(title_text="Value (R$)")
    return _apply_layout(fig, "Monthly Average Order Value vs Average Freight")


def chart_day_hour_heatmap(orders_df: pd.DataFrame) -> go.Figure:
    """Heatmap of order volume by Day of Week and Hour of Day."""
    valid = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])].copy()
    dow_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    pivot = (
        valid.groupby(["order_purchase_dow", "order_purchase_hour"])["order_id"]
        .nunique()
        .unstack(fill_value=0)
        .reindex(dow_order)
        .fillna(0)
    )
    fig = px.imshow(
        pivot,
        labels=dict(x="Hour of Day", y="Day of Week", color="Orders"),
        color_continuous_scale="Blues",
        aspect="auto",
    )
    return _apply_layout(fig, "Order Activity Heatmap (Day of Week vs Hour)")


def chart_payment_distribution(
    payments_df: pd.DataFrame, valid_order_ids: Optional[set] = None
) -> go.Figure:
    """Donut chart of payment revenue share by payment method."""
    df = payments_df.copy()
    if valid_order_ids is not None:
        df = df[df["order_id"].isin(valid_order_ids)]
    pay_agg = (
        df.groupby("payment_type", as_index=False)
        .agg(
            total_value=("payment_value", "sum"),
            transactions=("order_id", "count"),
            avg_installments=("payment_installments", "mean"),
        )
        .sort_values("total_value", ascending=False)
    )
    fig = px.pie(
        pay_agg,
        names="payment_type",
        values="total_value",
        hole=0.45,
        color_discrete_sequence=PALETTE,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return _apply_layout(fig, "Payment Method Share by Revenue")


def chart_installment_distribution(
    payments_df: pd.DataFrame, valid_order_ids: Optional[set] = None
) -> go.Figure:
    """Bar chart of credit card installment counts vs average payment value."""
    df = payments_df[payments_df["payment_type"] == "credit_card"].copy()
    if valid_order_ids is not None:
        df = df[df["order_id"].isin(valid_order_ids)]
    inst = (
        df.groupby("payment_installments", as_index=False)
        .agg(
            transactions=("order_id", "count"),
            avg_value=("payment_value", "mean"),
        )
        .sort_values("payment_installments")
    )
    inst = inst[inst["payment_installments"] > 0]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=inst["payment_installments"],
            y=inst["transactions"],
            name="Transactions",
            marker_color=PALETTE[1],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=inst["payment_installments"],
            y=inst["avg_value"],
            name="Avg Order Value (R$)",
            mode="lines+markers",
            line=dict(color=PALETTE[3], width=2.5),
        ),
        secondary_y=True,
    )
    fig.update_xaxes(title_text="Installment Plan (Months)")
    fig.update_yaxes(title_text="Credit Card Transactions", secondary_y=False)
    fig.update_yaxes(title_text="Avg Payment Value (R$)", secondary_y=True)
    return _apply_layout(fig, "Credit Card Installment Behavior vs Ticket Size")


def chart_top_categories(items_df: pd.DataFrame, top_n: int = 12) -> go.Figure:
    """Horizontal bar chart of top product categories by revenue."""
    valid = items_df[~items_df["order_status"].isin(["canceled", "unavailable"])]
    cat = (
        valid.groupby("product_category_english_clean", as_index=False)
        .agg(
            revenue=("price", "sum"),
            units=("order_item_id", "count"),
            avg_review=("review_score", "mean"),
        )
        .sort_values("revenue", ascending=False)
        .head(top_n)
        .sort_values("revenue", ascending=True)
    )
    fig = px.bar(
        cat,
        x="revenue",
        y="product_category_english_clean",
        orientation="h",
        color="avg_review",
        color_continuous_scale="Tealgrn",
        hover_data={"units": ":,", "avg_review": ":.2f"},
    )
    fig.update_xaxes(title_text="Product Revenue (R$)")
    fig.update_yaxes(title_text="Category")
    fig.update_coloraxes(colorbar_title="Avg Rating")
    return _apply_layout(fig, f"Top {top_n} Product Categories by Revenue", height=480)


def chart_category_pareto(items_df: pd.DataFrame, top_n: int = 20) -> go.Figure:
    """Pareto chart showing category revenue and cumulative revenue share %."""
    valid = items_df[~items_df["order_status"].isin(["canceled", "unavailable"])]
    cat = (
        valid.groupby("product_category_english_clean", as_index=False)["price"]
        .sum()
        .sort_values("price", ascending=False)
    )
    total = cat["price"].sum()
    cat["cum_pct"] = (cat["price"].cumsum() * 100.0 / total) if total > 0 else 0.0
    top_cat = cat.head(top_n)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=top_cat["product_category_english_clean"],
            y=top_cat["price"],
            name="Revenue (R$)",
            marker_color=PALETTE[0],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=top_cat["product_category_english_clean"],
            y=top_cat["cum_pct"],
            name="Cumulative %",
            mode="lines+markers",
            line=dict(color=PALETTE[4], width=2.5),
        ),
        secondary_y=True,
    )
    fig.update_xaxes(tickangle=-35, title_text="Category")
    fig.update_yaxes(title_text="Revenue (R$)", secondary_y=False)
    fig.update_yaxes(title_text="Cumulative Share (%)", range=[0, 105], secondary_y=True)
    return _apply_layout(fig, f"Category Revenue Pareto (Top {top_n} Categories)", height=470)


def chart_top_products(
    items_df: pd.DataFrame, metric: str = "revenue", top_n: int = 10
) -> go.Figure:
    """Top N products by revenue or units sold."""
    valid = items_df[~items_df["order_status"].isin(["canceled", "unavailable"])]
    prod = valid.groupby(["product_id", "product_category_english_clean"], as_index=False).agg(
        revenue=("price", "sum"),
        units=("order_item_id", "count"),
        avg_price=("price", "mean"),
        avg_review=("review_score", "mean"),
    )
    sort_col = "revenue" if metric == "revenue" else "units"
    top_prod = prod.sort_values(sort_col, ascending=False).head(top_n).copy()
    top_prod["label"] = (
        top_prod["product_category_english_clean"].astype(str)
        + " ("
        + top_prod["product_id"].str[:8]
        + ")"
    )
    top_prod = top_prod.sort_values(sort_col, ascending=True)

    fig = px.bar(
        top_prod,
        x=sort_col,
        y="label",
        orientation="h",
        color="avg_price",
        color_continuous_scale="Blues",
        hover_data={"revenue": ":,.2f", "units": ":,", "avg_review": ":.2f"},
    )
    x_label = "Product Revenue (R$)" if metric == "revenue" else "Units Sold"
    title = (
        f"Top {top_n} Products by Revenue"
        if metric == "revenue"
        else f"Top {top_n} Products by Units Sold"
    )
    fig.update_xaxes(title_text=x_label)
    fig.update_yaxes(title_text="Category (Product ID)")
    return _apply_layout(fig, title, height=440)


def chart_category_price_vs_rating(items_df: pd.DataFrame) -> go.Figure:
    """Bubble scatter: Category Average Price vs Average Review Score (size = Revenue)."""
    valid = items_df[~items_df["order_status"].isin(["canceled", "unavailable"])]
    cat = valid.groupby("product_category_english_clean", as_index=False).agg(
        revenue=("price", "sum"),
        units=("order_item_id", "count"),
        avg_price=("price", "mean"),
        avg_review=("review_score", "mean"),
    )
    cat = cat[cat["units"] >= 30].dropna(subset=["avg_review"])
    fig = px.scatter(
        cat,
        x="avg_price",
        y="avg_review",
        size="revenue",
        color="units",
        hover_name="product_category_english_clean",
        color_continuous_scale="Viridis",
        size_max=45,
    )
    fig.update_xaxes(title_text="Average Item Price (R$)")
    fig.update_yaxes(title_text="Average Review Score (1-5)")
    return _apply_layout(fig, "Category Price vs Customer Satisfaction (min 30 units)")


def chart_rfm_segments(summary_df: pd.DataFrame) -> go.Figure:
    """Grouped comparison of Customer Share % vs Revenue Share % across RFM segments."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=summary_df["segment"],
            y=summary_df["customer_share_pct"],
            name="Customer Share (%)",
            marker_color=PALETTE[1],
        )
    )
    fig.add_trace(
        go.Bar(
            x=summary_df["segment"],
            y=summary_df["revenue_share_pct"],
            name="Revenue Share (%)",
            marker_color=PALETTE[0],
        )
    )
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="RFM Segment")
    fig.update_yaxes(title_text="Share (%)")
    return _apply_layout(fig, "RFM Segments: Customer Share vs Revenue Share")


def chart_rfm_scatter(rfm_df: pd.DataFrame, max_points: int = 5000) -> go.Figure:
    """Recency vs Monetary scatter colored by RFM segment (deterministic sample for speed)."""
    sample = (
        rfm_df.sample(n=max_points, random_state=42)
        if len(rfm_df) > max_points
        else rfm_df
    )
    fig = px.scatter(
        sample,
        x="recency_days",
        y="monetary",
        color="segment",
        color_discrete_map=SEGMENT_COLORS,
        opacity=0.65,
        hover_data=["frequency", "avg_order_value", "rfm_code"],
        log_y=True,
    )
    fig.update_xaxes(title_text="Recency (Days Since Last Purchase)")
    fig.update_yaxes(title_text="Monetary Spend (R$, Log Scale)")
    return _apply_layout(fig, "RFM Customer Distribution (Recency vs Spend)", height=450)


def chart_review_distribution(orders_df: pd.DataFrame) -> go.Figure:
    """Bar chart of customer review scores (1 to 5)."""
    rev = orders_df.dropna(subset=["review_score"]).copy()
    rev["score_star"] = rev["review_score"].round().astype(int)
    dist = (
        rev.groupby("score_star", as_index=False)["order_id"]
        .nunique()
        .rename(columns={"order_id": "orders"})
        .sort_values("score_star")
    )
    colors = ["#EF4444", "#F97316", "#F59E0B", "#0EA5E9", "#10B981"]
    fig = go.Figure(
        go.Bar(
            x=dist["score_star"].astype(str) + " ★",
            y=dist["orders"],
            marker_color=colors[: len(dist)],
            text=dist["orders"].apply(lambda x: f"{x:,}"),
            textposition="outside",
        )
    )
    fig.update_xaxes(title_text="Review Score")
    fig.update_yaxes(title_text="Orders")
    return _apply_layout(fig, "Customer Review Score Distribution")


def chart_regional_sales(orders_df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """Bar chart of Top N Brazilian states by revenue."""
    valid = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])]
    state_df = (
        valid.groupby(["customer_state", "customer_state_name"], as_index=False)
        .agg(
            revenue=("payment_total", "sum"),
            orders=("order_id", "nunique"),
            aov=("payment_total", "mean"),
        )
        .sort_values("revenue", ascending=False)
        .head(top_n)
        .sort_values("revenue", ascending=True)
    )
    fig = px.bar(
        state_df,
        x="revenue",
        y="customer_state",
        orientation="h",
        color="aov",
        color_continuous_scale="Blues",
        hover_data={"customer_state_name": True, "orders": ":,", "aov": ":,.2f"},
    )
    fig.update_xaxes(title_text="Total Revenue (R$)")
    fig.update_yaxes(title_text="State")
    return _apply_layout(fig, f"Top {top_n} States by Revenue", height=470)


def chart_brazil_geo_map(
    orders_df: pd.DataFrame, geo_df: pd.DataFrame
) -> go.Figure:
    """Geographic bubble map across Brazil combining state/zip centroids and revenue."""
    valid = orders_df[~orders_df["order_status"].isin(["canceled", "unavailable"])].copy()
    if geo_df.empty:
        return chart_regional_sales(valid)

    # Map order zip prefixes to coordinates for city-level bubbles
    geo_clean = geo_df[
        ["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"]
    ].copy()
    geo_clean["geolocation_zip_code_prefix"] = geo_clean[
        "geolocation_zip_code_prefix"
    ].astype(str).str.zfill(5)
    valid["customer_zip_code_prefix"] = valid["customer_zip_code_prefix"].astype(str).str.zfill(5)

    merged = valid.merge(
        geo_clean,
        left_on="customer_zip_code_prefix",
        right_on="geolocation_zip_code_prefix",
        how="inner",
    )
    # Filter outlier coordinates outside Brazil bounding box
    merged = merged[
        merged["geolocation_lat"].between(-35.0, 6.0)
        & merged["geolocation_lng"].between(-75.0, -32.0)
    ]

    city_geo = (
        merged.groupby(["customer_city", "customer_state"], as_index=False)
        .agg(
            lat=("geolocation_lat", "mean"),
            lng=("geolocation_lng", "mean"),
            revenue=("payment_total", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("revenue", ascending=False)
        .head(250)
    )

    fig = px.scatter_geo(
        city_geo,
        lat="lat",
        lon="lng",
        size="revenue",
        color="orders",
        hover_name="customer_city",
        hover_data={"customer_state": True, "revenue": ":,.2f", "orders": ":,"},
        color_continuous_scale="Turbo",
        size_max=34,
        scope="south america",
    )
    fig.update_geos(
        center=dict(lat=-14.2, lon=-51.9),
        projection_scale=2.2,
        showcountries=True,
        countrycolor="#CBD5E1",
        showland=True,
        landcolor="#F8FAFC",
    )
    return _apply_layout(fig, "Geographic Revenue Hotspots (Top 250 Brazilian Cities)", height=500)


def chart_delivery_performance_by_state(orders_df: pd.DataFrame) -> go.Figure:
    """State-level average delivery days vs late delivery rate %."""
    delivered = orders_df[
        (orders_df["order_status"] == "delivered")
        & orders_df["actual_delivery_days"].notna()
        & orders_df["is_late_delivery"].notna()
    ]
    state_del = (
        delivered.groupby("customer_state", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_actual_days=("actual_delivery_days", "mean"),
            late_rate_pct=("is_late_delivery", lambda s: float(s.mean()) * 100.0),
        )
        .sort_values("late_rate_pct", ascending=False)
    )
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=state_del["customer_state"],
            y=state_del["late_rate_pct"],
            name="Late Delivery Rate (%)",
            marker_color=PALETTE[4],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=state_del["customer_state"],
            y=state_del["avg_actual_days"],
            name="Avg Delivery Days",
            mode="lines+markers",
            line=dict(color=PALETTE[0], width=2.5),
        ),
        secondary_y=True,
    )
    fig.update_xaxes(title_text="State")
    fig.update_yaxes(title_text="Late Delivery Rate (%)", secondary_y=False)
    fig.update_yaxes(title_text="Avg Actual Delivery Days", secondary_y=True)
    return _apply_layout(fig, "Delivery Delay Rate & Transit Time by State", height=450)


def chart_delay_vs_review(orders_df: pd.DataFrame) -> go.Figure:
    """Show how delivery delays degrade customer review scores and spike 1-star rates."""
    delivered = orders_df[
        (orders_df["order_status"] == "delivered")
        & orders_df["delivery_delay_days"].notna()
        & orders_df["review_score"].notna()
    ].copy()
    delivered["delay_bucket"] = np.select(
        [
            delivered["delivery_delay_days"] <= 0,
            delivered["delivery_delay_days"] <= 3,
            delivered["delivery_delay_days"] <= 7,
        ],
        [
            "1. Early / On-Time",
            "2. 1-3 Days Late",
            "3. 4-7 Days Late",
        ],
        default="4. >7 Days Late",
    )
    agg = (
        delivered.groupby("delay_bucket", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_review=("review_score", "mean"),
            one_star_pct=("review_score", lambda s: float((s.round() == 1).mean()) * 100.0),
        )
        .sort_values("delay_bucket")
    )
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=agg["delay_bucket"],
            y=agg["avg_review"],
            name="Avg Review Score (1-5)",
            marker_color=PALETTE[2],
            text=agg["avg_review"].round(2),
            textposition="outside",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=agg["delay_bucket"],
            y=agg["one_star_pct"],
            name="1-Star Review Rate (%)",
            mode="lines+markers",
            line=dict(color=PALETTE[4], width=3),
            marker=dict(size=9),
        ),
        secondary_y=True,
    )
    fig.update_xaxes(title_text="Delivery Timeliness Bucket")
    fig.update_yaxes(title_text="Avg Review Score", range=[0, 5.5], secondary_y=False)
    fig.update_yaxes(title_text="1-Star Review Rate (%)", range=[0, 100], secondary_y=True)
    return _apply_layout(fig, "Impact of Delivery Delays on Customer Review Score")
