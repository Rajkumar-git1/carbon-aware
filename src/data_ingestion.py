from pathlib import Path
import pandas as pd


WORKLOAD_COLUMNS = [
    "workload_id",
    "workload_type",
    "power_kw",
    "execution_duration_hours",
    "submission_time",
    "deadline",
    "priority",
]

CARBON_COLUMNS = [
    "timestamp",
    "carbon_intensity",
    "renewable_energy_pct",
    "temperature",
]


def read_csv(path: str | Path, required_columns: list[str]) -> pd.DataFrame:
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(f"Required CSV file not found: {csv_path}")
    data = pd.read_csv(csv_path)
    missing = [column for column in required_columns if column not in data.columns]
    if missing:
        raise ValueError(
            f"Missing required columns in {csv_path.name}: {', '.join(missing)}"
        )
    if data.empty:
        raise ValueError(f"CSV file contains no records: {csv_path}")
    return data


def ingest_data(
    workloads_csv: str | Path,
    carbon_csv: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    return (
        read_csv(workloads_csv, WORKLOAD_COLUMNS),
        read_csv(carbon_csv, CARBON_COLUMNS),
    )
