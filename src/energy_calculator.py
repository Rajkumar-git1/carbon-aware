import pandas as pd


def calculate_workload_energy(
    workloads: pd.DataFrame,
    carbon_column: str = "carbon_intensity",
) -> pd.DataFrame:
    result = workloads.copy()
    result["energy_kwh"] = (
        result["power_kw"] * result["execution_duration_hours"]
    )
    result["emissions_kgco2e"] = (
        result["energy_kwh"] * result[carbon_column] / 1000
    )
    return result


def calculate_totals(workloads: pd.DataFrame) -> dict:
    return {
        "total_energy_kwh": float(workloads["energy_kwh"].sum()),
        "total_emissions_kgco2e": float(
            workloads["emissions_kgco2e"].sum()
        ),
    }
