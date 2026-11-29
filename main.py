import pandas as pd

from config import (
    ANALYTICS_CSV,
    CARBON_CSV,
    DATASET_SIZE,
    HOURLY_CAPACITY_KW,
    PUBLIC_DIR,
    WORKLOADS_CSV,
)
from src.carbon_prediction import load_carbon_model, predict_full_dataset, train_carbon_model
from src.data_generator import generate_datasets
from src.data_ingestion import ingest_data
from src.data_processing import clean_and_merge, save_processed_data
from src.energy_calculator import calculate_totals, calculate_workload_energy
from src.static_dashboard_export import export_static_dashboard
from src.scheduler import run_scheduling
from src.spark_analytics import run_spark_analytics


def run_pipeline(dataset_size: int = DATASET_SIZE) -> dict:
    print("1/7 Generating datasets...")
    generate_datasets(dataset_size)

    print("2/7 Ingesting CSV data...")
    workloads, carbon = ingest_data(WORKLOADS_CSV, CARBON_CSV)

    print("3/7 Cleaning and processing data...")
    processed = clean_and_merge(workloads, carbon)
    processed = calculate_workload_energy(processed)
    save_processed_data(processed)

    print("4/7 Running Spark/Pandas analytics...")
    hourly, spark_summary = run_spark_analytics(processed)

    print("5/7 Training carbon prediction model...")
    model_metrics, predictions = train_carbon_model(processed)
    model_bundle = load_carbon_model()
    predicted = predict_full_dataset(processed, model_bundle)

    print("6/7 Calculating energy and running scheduler...")
    totals = calculate_totals(predicted)
    schedule, schedule_summary = run_scheduling(
        predicted,
        carbon,
        hourly_capacity_kw=HOURLY_CAPACITY_KW,
    )

    analytics = pd.DataFrame([{
        **spark_summary,
        **model_metrics,
        **totals,
        **schedule_summary,
    }])
    ANALYTICS_CSV.parent.mkdir(parents=True, exist_ok=True)
    analytics.to_csv(ANALYTICS_CSV, index=False)
    export_static_dashboard(
        processed=processed,
        predictions=predictions,
        schedule=schedule,
        analytics=analytics,
    )

    print("7/7 Generating reports...")
    print(f"Processed workloads: {len(processed):,}")
    print(f"Scheduled workloads: {schedule_summary['scheduled_workloads']:,}")
    print(
        "Estimated emission reduction: "
        f"{schedule_summary['emission_reduction_pct']:.2f}%"
    )
    print(f"Analytics report: {ANALYTICS_CSV}")
    print(f"Vercel dashboard bundle: {PUBLIC_DIR}")
    print(f"Scheduled workload report: {schedule.columns.tolist()}")

    return {
        "processed": processed,
        "hourly": hourly,
        "predictions": predictions,
        "schedule": schedule,
        "analytics": analytics,
        "model_metrics": model_metrics,
        "schedule_summary": schedule_summary,
    }


if __name__ == "__main__":
    run_pipeline()