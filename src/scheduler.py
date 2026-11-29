import math
from pathlib import Path
import pandas as pd

from config import HOURLY_CAPACITY_KW, SCHEDULE_CSV


def _feasible_slot(
    workload: pd.Series,
    carbon_lookup: pd.Series,
    capacity: dict[pd.Timestamp, float],
    baseline: bool,
) -> tuple[pd.Timestamp | None, float | None]:
    submission = pd.Timestamp(workload["submission_time"]).floor("h")
    deadline = pd.Timestamp(workload["deadline"]).floor("h")
    duration = float(workload["execution_duration_hours"])
    power = float(workload["power_kw"])
    required_hours = max(1, math.ceil(duration))

    candidates = []
    current = submission
    while current + pd.Timedelta(hours=required_hours) <= deadline + pd.Timedelta(hours=1):
        hours = [
            current + pd.Timedelta(hours=offset)
            for offset in range(required_hours)
        ]
        if all(
            hour in carbon_lookup.index
            and capacity.get(hour, 0.0) + power
            <= HOURLY_CAPACITY_KW
            for hour in hours
        ):
            intensities = [float(carbon_lookup.loc[hour]) for hour in hours]
            candidates.append((current, sum(intensities) / len(intensities)))
        current += pd.Timedelta(hours=1)

    if not candidates:
        return None, None
    if baseline:
        return candidates[0][0], candidates[0][1]
    return min(candidates, key=lambda item: item[1])


def _schedule(
    workloads: pd.DataFrame,
    carbon_lookup: pd.Series,
    baseline: bool,
) -> pd.DataFrame:
    capacity = {}
    scheduled_rows = []
    ordered = workloads.sort_values(
        ["priority", "submission_time"],
        ascending=[False, True],
    )

    for _, workload in ordered.iterrows():
        slot, average_intensity = _feasible_slot(
            workload,
            carbon_lookup,
            capacity,
            baseline,
        )
        if slot is None:
            continue

        duration = float(workload["execution_duration_hours"])
        required_hours = max(1, math.ceil(duration))
        for offset in range(required_hours):
            hour = slot + pd.Timedelta(hours=offset)
            capacity[hour] = capacity.get(hour, 0.0) + float(workload["power_kw"])

        energy = float(workload["power_kw"] * duration)
        emissions = energy * float(average_intensity) / 1000
        scheduled_rows.append({
            "workload_id": workload["workload_id"],
            "workload_type": workload["workload_type"],
            "power_kw": float(workload["power_kw"]),
            "execution_duration_hours": duration,
            "submission_time": workload["submission_time"],
            "deadline": workload["deadline"],
            "priority": int(workload["priority"]),
            "scheduled_start": slot,
            "scheduled_end": slot + pd.Timedelta(hours=duration),
            "carbon_intensity": float(average_intensity),
            "energy_kwh": energy,
            "emissions_kgco2e": emissions,
        })
    return pd.DataFrame(scheduled_rows)


def run_scheduling(
    processed: pd.DataFrame,
    carbon_data: pd.DataFrame,
    hourly_capacity_kw: float = HOURLY_CAPACITY_KW,
    path: str | Path = SCHEDULE_CSV,
) -> tuple[pd.DataFrame, dict]:
    global HOURLY_CAPACITY_KW
    HOURLY_CAPACITY_KW = hourly_capacity_kw

    predicted_column = (
        "predicted_carbon_intensity"
        if "predicted_carbon_intensity" in processed.columns
        else "carbon_intensity"
    )

    prediction_lookup = processed.groupby("submission_hour")[predicted_column].mean()
    carbon_lookup = carbon_data.copy()
    carbon_lookup["timestamp"] = pd.to_datetime(
        carbon_lookup["timestamp"], errors="coerce"
    ).dt.floor("h")
    actual_lookup = carbon_lookup.set_index("timestamp")["carbon_intensity"]
    combined_lookup = prediction_lookup.copy()
    combined_lookup.index = pd.to_datetime(combined_lookup.index).floor("h")
    for timestamp, value in actual_lookup.items():
        if timestamp not in combined_lookup.index:
            combined_lookup.loc[timestamp] = float(value)

    horizon_start = pd.Timestamp(processed["submission_time"].min()).floor("h")
    horizon_end = pd.Timestamp(processed["deadline"].max()).floor("h")
    current = horizon_start
    if len(combined_lookup) > 0:
        reference_values = combined_lookup.sort_index()
        while current <= horizon_end:
            if current not in combined_lookup.index:
                cycle_position = int(current.timestamp() // 3600) % len(reference_values)
                combined_lookup.loc[current] = float(
                    reference_values.iloc[
                        cycle_position % len(reference_values)
                    ]
                )
            current += pd.Timedelta(hours=1)
    combined_lookup = combined_lookup.sort_index()

    baseline = _schedule(processed, combined_lookup, baseline=True)
    optimized = _schedule(processed, combined_lookup, baseline=False)

    common_ids = set(baseline["workload_id"]).intersection(
        optimized["workload_id"]
    )
    optimized_full = optimized.copy()
    optimized_common = optimized[
        optimized["workload_id"].isin(common_ids)
    ].copy()
    baseline_common = baseline[
        baseline["workload_id"].isin(common_ids)
    ][["workload_id", "scheduled_start", "emissions_kgco2e"]].copy()
    optimized_common = optimized_common.merge(
        baseline_common,
        on="workload_id",
        how="left",
        suffixes=("_optimized", "_baseline"),
    )
    optimized_full = optimized_full.merge(
        baseline_common,
        on="workload_id",
        how="left",
        suffixes=("_optimized", "_baseline"),
    )

    baseline_emissions = float(
        baseline_common["emissions_kgco2e"].sum()
    )
    optimized_emissions = float(
        optimized_common["emissions_kgco2e_optimized"].sum()
    )
    reduction = baseline_emissions - optimized_emissions
    reduction_pct = (
        reduction / baseline_emissions * 100
        if baseline_emissions > 0
        else 0.0
    )

    optimized_full["schedule_status"] = "Scheduled"
    scheduled_ids = set(optimized["workload_id"])
    unscheduled = processed[
        ~processed["workload_id"].isin(scheduled_ids)
    ][[
        "workload_id",
        "workload_type",
        "power_kw",
        "execution_duration_hours",
        "submission_time",
        "deadline",
        "priority",
    ]].copy()
    unscheduled["schedule_status"] = "Unscheduled"

    output = pd.concat([optimized_full, unscheduled], ignore_index=True, sort=False)
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)

    summary = {
        "total_workloads": int(processed["workload_id"].nunique()),
        "scheduled_workloads": int(len(optimized)),
        "unscheduled_workloads": int(len(processed) - len(optimized)),
        "baseline_emissions_kgco2e": baseline_emissions,
        "optimized_emissions_kgco2e": optimized_emissions,
        "emission_reduction_kgco2e": reduction,
        "emission_reduction_pct": reduction_pct,
    }
    return output, summary
