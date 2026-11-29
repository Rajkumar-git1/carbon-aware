import numpy as np
import pandas as pd

from config import CARBON_CSV, RANDOM_SEED, WORKLOADS_CSV


WORKLOAD_TYPES = [
    "Data Processing",
    "Machine Learning",
    "Report Generation",
    "Backup",
    "Video Rendering",
]


def generate_carbon_data(record_count: int, seed: int = RANDOM_SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    timestamps = pd.date_range("2026-01-01 00:00:00", periods=record_count, freq="h")
    hour = timestamps.hour
    daily_profile = 520 - 180 * np.cos((hour - 6) * np.pi / 12)
    renewable = np.clip(
        78 - (daily_profile - 340) / 5 + rng.normal(0, 5, record_count),
        15,
        95,
    )
    carbon = np.clip(
        daily_profile - renewable * 2.2 + rng.normal(0, 35, record_count),
        150,
        850,
    )
    temperature = 20 + 8 * np.sin((hour - 8) * np.pi / 12) + rng.normal(0, 2, record_count)

    return pd.DataFrame({
        "timestamp": timestamps,
        "carbon_intensity": carbon.round(2),
        "renewable_energy_pct": renewable.round(2),
        "temperature": temperature.round(2),
    })


def generate_workloads(record_count: int, seed: int = RANDOM_SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    submission_offsets = rng.integers(0, 168, record_count)
    submission = pd.Timestamp("2026-01-01 00:00:00") + pd.to_timedelta(
        submission_offsets, unit="h"
    )
    deadline_extension = rng.integers(1, 49, record_count)

    return pd.DataFrame({
        "workload_id": [f"WL-{index:06d}" for index in range(1, record_count + 1)],
        "workload_type": rng.choice(WORKLOAD_TYPES, size=record_count),
        "power_kw": rng.uniform(0.5, 20.0, record_count).round(3),
        "execution_duration_hours": rng.uniform(0.25, 8.0, record_count).round(3),
        "submission_time": submission,
        "deadline": submission + pd.to_timedelta(deadline_extension, unit="h"),
        "priority": rng.integers(1, 6, record_count),
    })


def generate_datasets(
    workload_count: int = 10_000,
    carbon_count: int = 7 * 24,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    workloads = generate_workloads(workload_count)
    carbon = generate_carbon_data(carbon_count)

    WORKLOADS_CSV.parent.mkdir(parents=True, exist_ok=True)
    workloads.to_csv(WORKLOADS_CSV, index=False)
    carbon.to_csv(CARBON_CSV, index=False)
    return workloads, carbon
