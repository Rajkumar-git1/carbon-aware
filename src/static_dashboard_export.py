import json
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd

from config import (
    ANALYTICS_CSV,
    CARBON_CSV,
    HOURLY_CAPACITY_KW,
    PREDICTIONS_CSV,
    PUBLIC_DATA_DIR,
    PROCESSED_CSV,
    SCHEDULE_CSV,
    WORKLOADS_CSV,
)


def _json_value(value):
    if value is None or pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if hasattr(value, "item"):
        return value.item()
    return value


def _records(data: pd.DataFrame, columns: list[str] | None = None) -> list[dict]:
    available_columns = (
        [column for column in columns if column in data.columns]
        if columns is not None
        else None
    )
    selected = data[available_columns] if available_columns is not None else data
    return [
        {key: _json_value(value) for key, value in record.items()}
        for record in selected.to_dict(orient="records")
    ]


def export_static_dashboard(
    processed: pd.DataFrame,
    predictions: pd.DataFrame,
    schedule: pd.DataFrame,
    analytics: pd.DataFrame,
) -> Path:
    PUBLIC_DATA_DIR.mkdir(parents=True, exist_ok=True)

    hourly_carbon = (
        processed.groupby("submission_hour", as_index=False)
        .agg(
            carbon_intensity=("carbon_intensity", "mean"),
            renewable_energy_pct=("renewable_energy_pct", "mean"),
            workload_count=("workload_id", "count"),
            energy_kwh=("energy_kwh", "sum"),
            emissions_kgco2e=("emissions_kgco2e", "sum"),
        )
        .sort_values("submission_hour")
    )
    hourly_predictions = (
        predictions.groupby("submission_hour", as_index=False)
        .agg(
            actual=("actual_carbon_intensity", "mean"),
            predicted=("predicted_carbon_intensity", "mean"),
        )
        .sort_values("submission_hour")
    )
    energy_by_type = (
        processed.groupby("workload_type", as_index=False)
        .agg(
            workload_count=("workload_id", "count"),
            energy_kwh=("energy_kwh", "sum"),
            emissions_kgco2e=("emissions_kgco2e", "sum"),
        )
        .sort_values("energy_kwh", ascending=False)
    )

    processed_columns = [
        "workload_id",
        "workload_type",
        "power_kw",
        "execution_duration_hours",
        "submission_time",
        "deadline",
        "priority",
        "carbon_intensity",
        "renewable_energy_pct",
        "energy_kwh",
        "emissions_kgco2e",
    ]
    schedule_columns = [
        "workload_id",
        "workload_type",
        "power_kw",
        "execution_duration_hours",
        "submission_time",
        "deadline",
        "priority",
        "scheduled_start_optimized",
        "scheduled_end",
        "carbon_intensity",
        "energy_kwh",
        "emissions_kgco2e_optimized",
        "scheduled_start_baseline",
        "emissions_kgco2e_baseline",
        "schedule_status",
    ]
    prediction_columns = [
        "submission_hour",
        "actual_carbon_intensity",
        "predicted_carbon_intensity",
    ]

    payload = {
        "title": (
            "Carbon-Aware Big Data Analytics for Energy-Efficient Cloud "
            "and Data Center Workload Scheduling"
        ),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "data_notice": "Synthetic demonstration data; not live grid measurements.",
        "capacity_kw": HOURLY_CAPACITY_KW,
        "summary": {
            key: _json_value(value)
            for key, value in analytics.iloc[0].to_dict().items()
        },
        "hourly": _records(hourly_carbon),
        "predictions": _records(hourly_predictions),
        "energy_by_type": _records(energy_by_type),
        "workloads": _records(processed, processed_columns),
        "schedule": _records(schedule, schedule_columns),
        "prediction_rows": _records(predictions, prediction_columns),
    }

    dashboard_json = PUBLIC_DATA_DIR / "dashboard.json"
    dashboard_json.write_text(
        json.dumps(payload, separators=(",", ":"), allow_nan=False),
        encoding="utf-8",
    )

    for source in (
        ANALYTICS_CSV,
        PROCESSED_CSV,
        SCHEDULE_CSV,
        WORKLOADS_CSV,
        CARBON_CSV,
        PREDICTIONS_CSV,
    ):
        if source.exists():
            shutil.copy2(source, PUBLIC_DATA_DIR / source.name)

    return dashboard_json
