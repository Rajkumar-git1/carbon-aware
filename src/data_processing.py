from pathlib import Path
import pandas as pd

from config import PROCESSED_CSV


def clean_and_merge(
    workloads: pd.DataFrame,
    carbon: pd.DataFrame,
) -> pd.DataFrame:
    workloads = workloads.copy()
    carbon = carbon.copy()

    workloads["submission_time"] = pd.to_datetime(
        workloads["submission_time"], errors="coerce"
    )
    workloads["deadline"] = pd.to_datetime(workloads["deadline"], errors="coerce")
    carbon["timestamp"] = pd.to_datetime(carbon["timestamp"], errors="coerce")

    for column in ("power_kw", "execution_duration_hours", "priority"):
        workloads[column] = pd.to_numeric(workloads[column], errors="coerce")
    for column in (
        "carbon_intensity",
        "renewable_energy_pct",
        "temperature",
    ):
        carbon[column] = pd.to_numeric(carbon[column], errors="coerce")

    workloads = workloads.drop_duplicates(subset="workload_id")
    workloads = workloads.dropna(subset=[
        "workload_id",
        "submission_time",
        "deadline",
        "power_kw",
        "execution_duration_hours",
        "priority",
    ])
    carbon = carbon.dropna(subset=["timestamp", "carbon_intensity"])
    carbon = carbon.sort_values("timestamp").drop_duplicates(subset="timestamp")
    workloads = workloads[
        (workloads["power_kw"] > 0)
        & (workloads["execution_duration_hours"] > 0)
        & (workloads["deadline"] >= workloads["submission_time"])
    ].copy()

    workloads["submission_hour"] = workloads["submission_time"].dt.floor("h")
    carbon["timestamp"] = carbon["timestamp"].dt.floor("h")
    carbon_lookup = carbon.groupby("timestamp", as_index=False).agg(
        carbon_intensity=("carbon_intensity", "mean"),
        renewable_energy_pct=("renewable_energy_pct", "mean"),
        temperature=("temperature", "mean"),
    )

    processed = workloads.merge(
        carbon_lookup,
        left_on="submission_hour",
        right_on="timestamp",
        how="left",
    )
    processed = processed.dropna(subset=[
        "carbon_intensity",
        "renewable_energy_pct",
        "temperature",
    ]).copy()

    if processed.empty:
        raise ValueError("No valid rows remain after data processing.")

    carbon_by_hour = carbon_lookup.set_index("timestamp")["carbon_intensity"]
    processed["previous_hour_carbon"] = processed["submission_hour"].map(
        lambda timestamp: (
            carbon_by_hour.loc[timestamp - pd.Timedelta(hours=1)]
            if timestamp - pd.Timedelta(hours=1) in carbon_by_hour.index
            else carbon_by_hour.loc[timestamp]
        )
    )
    processed["energy_kwh"] = (
        processed["power_kw"] * processed["execution_duration_hours"]
    )
    processed["emissions_kgco2e"] = (
        processed["energy_kwh"] * processed["carbon_intensity"] / 1000
    )
    processed["hour"] = processed["submission_hour"].dt.hour
    processed["day"] = processed["submission_hour"].dt.day
    processed["month"] = processed["submission_hour"].dt.month
    processed["day_of_week"] = processed["submission_hour"].dt.dayofweek
    return processed


def save_processed_data(
    processed: pd.DataFrame,
    path: str | Path = PROCESSED_CSV,
) -> pd.DataFrame:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    processed.to_csv(output_path, index=False)
    return processed
