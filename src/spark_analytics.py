from pathlib import Path
import os
import pandas as pd


def run_spark_analytics(
    processed: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    hourly = (
        processed.groupby("submission_hour", as_index=False)
        .agg(
            average_carbon_intensity=("carbon_intensity", "mean"),
            average_renewable_pct=("renewable_energy_pct", "mean"),
            workload_count=("workload_id", "count"),
            total_energy_kwh=("energy_kwh", "sum"),
            total_emissions_kgco2e=("emissions_kgco2e", "sum"),
        )
        .sort_values("submission_hour")
    )

    spark_status = "Java-free Pandas analytics"
    if os.getenv("ENABLE_PYSPARK", "").strip() != "1":
        return hourly, {
            "spark_status": spark_status,
            "average_carbon_intensity": float(processed["carbon_intensity"].mean()),
            "average_renewable_pct": float(processed["renewable_energy_pct"].mean()),
            "total_energy_kwh": float(processed["energy_kwh"].sum()),
            "total_emissions_kgco2e": float(processed["emissions_kgco2e"].sum()),
            "workload_count": int(processed["workload_id"].nunique()),
        }

    spark_status = "Pandas fallback"
    try:
        from pyspark.sql import SparkSession

        spark = (
            SparkSession.builder.appName("CarbonAwareScheduler")
            .master("local[2]")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "4")
            .getOrCreate()
        )
        spark_df = spark.createDataFrame(
            processed[
                [
                    "submission_hour",
                    "workload_id",
                    "carbon_intensity",
                    "renewable_energy_pct",
                    "energy_kwh",
                    "emissions_kgco2e",
                ]
            ].rename(columns={"submission_hour": "timestamp"})
        )
        hourly_spark = (
            spark_df.groupBy("timestamp")
            .agg(
                {"carbon_intensity": "avg",
                 "renewable_energy_pct": "avg",
                 "workload_id": "count",
                 "energy_kwh": "sum",
                 "emissions_kgco2e": "sum"}
            )
        )
        hourly = hourly_spark.toPandas()
        hourly = hourly.rename(columns={
            "avg(carbon_intensity)": "average_carbon_intensity",
            "avg(renewable_energy_pct)": "average_renewable_pct",
            "count(workload_id)": "workload_count",
            "sum(energy_kwh)": "total_energy_kwh",
            "sum(emissions_kgco2e)": "total_emissions_kgco2e",
        }).sort_values("timestamp")
        spark_status = "PySpark active"
        spark.stop()
    except Exception as exc:
        spark_status = f"Pandas fallback: {type(exc).__name__}: {str(exc)[:160]}"

    summary = {
        "spark_status": spark_status,
        "average_carbon_intensity": float(
            processed["carbon_intensity"].mean()
        ),
        "average_renewable_pct": float(
            processed["renewable_energy_pct"].mean()
        ),
        "total_energy_kwh": float(processed["energy_kwh"].sum()),
        "total_emissions_kgco2e": float(
            processed["emissions_kgco2e"].sum()
        ),
        "workload_count": int(processed["workload_id"].nunique()),
    }
    return hourly, summary
