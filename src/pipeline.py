"""End-to-end orchestration pipeline: Data Cleaning -> SQLite -> SQL -> RFM -> Insights."""

from __future__ import annotations

from pathlib import Path
from typing import Any, BinaryIO, Dict, Mapping, Optional, Union

from src.config import DATA_PROCESSED_DIR, DATA_RAW_DIR, DB_PATH, REPORTS_DIR
from src.data_processing import run_processing_pipeline
from src.database import (
    build_sqlite_database,
    export_sql_summary_report,
    run_all_business_queries,
)
from src.insights import generate_business_insights, save_business_insights_report
from src.rfm_segmentation import compute_rfm, save_rfm_outputs

DataSource = Union[Path, str, BinaryIO]


def run_full_pipeline(
    raw_dir: Path = DATA_RAW_DIR,
    processed_dir: Path = DATA_PROCESSED_DIR,
    reports_dir: Path = REPORTS_DIR,
    db_path: Path = DB_PATH,
    uploaded_sources: Optional[Mapping[str, DataSource]] = None,
) -> Dict[str, Any]:
    """Execute the complete analytics pipeline from CSV ingestion to reports."""
    tables, quality_report = run_processing_pipeline(
        raw_dir=raw_dir,
        processed_dir=processed_dir,
        reports_dir=reports_dir,
        uploaded_sources=uploaded_sources,
    )

    build_sqlite_database(tables=tables, db_path=db_path)

    sql_results = run_all_business_queries(
        db_path=db_path,
        export_csv_dir=reports_dir / "sql_outputs",
    )
    export_sql_summary_report(sql_results, reports_dir=reports_dir)

    rfm_df, rfm_summary, snapshot_date = compute_rfm(tables["fact_orders"])
    save_rfm_outputs(
        rfm_df=rfm_df,
        summary_df=rfm_summary,
        snapshot_date=snapshot_date,
        processed_dir=processed_dir,
        reports_dir=reports_dir,
    )

    insights = generate_business_insights(
        fact_orders=tables["fact_orders"],
        fact_order_items=tables["fact_order_items"],
        fact_payments=tables["fact_payments"],
        rfm_summary=rfm_summary,
    )
    save_business_insights_report(insights, reports_dir=reports_dir)

    return {
        "tables": tables,
        "quality_report": quality_report,
        "sql_results": sql_results,
        "rfm_df": rfm_df,
        "rfm_summary": rfm_summary,
        "snapshot_date": snapshot_date,
        "insights": insights,
    }


if __name__ == "__main__":
    summary = run_full_pipeline()
    print("Pipeline completed successfully.")
    print("RFM segments summary:")
    print(summary["rfm_summary"][["segment", "customer_count", "customer_share_pct", "revenue_share_pct"]])
    print("\nGenerated Insights:")
    for ins in summary["insights"]:
        print(f"- {ins.insight_id}: {ins.title}")
