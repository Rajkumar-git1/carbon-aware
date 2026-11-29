from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import (
    ANALYTICS_CSV,
    PREDICTIONS_CSV,
    PROCESSED_CSV,
    SCHEDULE_CSV,
)


PROJECT_TITLE = (
    "Carbon-Aware Big Data Analytics for Energy-Efficient Cloud "
    "and Data Center Workload Scheduling"
)

st.set_page_config(
    page_title="Carbon-aware operations console",
    page_icon=":material/energy_savings_leaf:",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def load_csv(path: Path, modified_at: float) -> pd.DataFrame:
    del modified_at
    if not path.exists():
        return pd.DataFrame()
    data = pd.read_csv(path)
    for column in (
        "timestamp",
        "submission_time",
        "deadline",
        "submission_hour",
        "scheduled_start",
        "scheduled_start_optimized",
        "scheduled_start_baseline",
        "scheduled_end",
    ):
        if column in data.columns:
            data[column] = pd.to_datetime(data[column], errors="coerce")
    return data


def read_output(path: Path) -> pd.DataFrame:
    modified_at = path.stat().st_mtime if path.exists() else 0.0
    return load_csv(path, modified_at)


def metric(label: str, value: str, help_text: str | None = None) -> None:
    st.metric(label, value, border=True, help=help_text)


def show_plot(figure: go.Figure, description: str, height: int = 360) -> None:
    figure.update_layout(
        height=height,
        margin={"l": 24, "r": 24, "t": 24, "b": 24},
        legend={"orientation": "h", "y": 1.08, "x": 0},
    )
    st.plotly_chart(
        figure,
        width="stretch",
        theme="streamlit",
        config={"displaylogo": False},
        alt=description,
    )


def header(title: str, description: str) -> None:
    st.title(title)
    st.caption(description)


analytics = read_output(ANALYTICS_CSV)
processed = read_output(PROCESSED_CSV)
predictions = read_output(PREDICTIONS_CSV)
schedule = read_output(SCHEDULE_CSV)

pages = [
    "Overview",
    "Data explorer",
    "Big data analytics",
    "Carbon prediction",
    "Scheduler",
    "Energy analytics",
    "Emissions",
    "Reports",
    "About",
]

with st.sidebar:
    st.title("CARBON / OPS")
    st.caption("Cloud & data center scheduling")
    page = st.radio("Workspace", pages, label_visibility="visible")
    st.divider()
    if not analytics.empty:
        status = str(analytics.iloc[0].get("spark_status", "Analytics ready"))
        st.badge(
            "Pandas mode" if "Pandas" in status else "Spark mode",
            icon=":material/monitoring:",
            color="blue" if "Pandas" in status else "green",
        )
        st.caption(status)
        st.caption(f"{len(processed):,} processed workload records")
    st.caption("Synthetic demonstration data")

if analytics.empty:
    st.warning(
        "Run `python main.py` to generate project outputs before opening the dashboard.",
        title="No pipeline output found",
    )
    st.stop()

summary = analytics.iloc[0]
run_time = pd.Timestamp(ANALYTICS_CSV.stat().st_mtime, unit="s")

st.caption(PROJECT_TITLE)

if page == "Overview":
    header(
        "Operations overview",
        f"Pipeline snapshot · last run {run_time:%Y-%m-%d %H:%M}",
    )
    columns = st.columns(2)
    with columns[0]:
        metric("Workloads", f"{int(summary.get('total_workloads', 0)):,}")
    with columns[1]:
        metric("Scheduled", f"{int(summary.get('scheduled_workloads', 0)):,}")
    columns = st.columns(2)
    with columns[0]:
        metric("Unscheduled", f"{int(summary.get('unscheduled_workloads', 0)):,}")
    with columns[1]:
        metric("Estimated reduction", f"{float(summary.get('emission_reduction_pct', 0)):.1f}%")

    if not processed.empty:
        with st.container(border=True):
            st.subheader("Grid carbon signal")
            hourly_carbon = (
                processed.groupby("submission_hour", as_index=False)
                .agg(carbon_intensity=("carbon_intensity", "mean"))
                .sort_values("submission_hour")
            )
            hourly_carbon["smoothed_intensity"] = (
                hourly_carbon["carbon_intensity"]
                .rolling(window=4, min_periods=1)
                .mean()
            )
            figure = go.Figure()
            figure.add_trace(go.Scatter(
                x=hourly_carbon["submission_hour"],
                y=hourly_carbon["carbon_intensity"],
                name="Hourly mean",
                mode="lines",
                line={"width": 1, "color": "#52717D"},
                opacity=0.55,
            ))
            figure.add_trace(go.Scatter(
                x=hourly_carbon["submission_hour"],
                y=hourly_carbon["smoothed_intensity"],
                name="4-hour rolling mean",
                mode="lines",
                line={"width": 2.5, "color": "#42D6B0"},
                fill="tozeroy",
                fillcolor="rgba(66, 214, 176, 0.08)",
            ))
            figure.update_yaxes(title_text="gCO₂e / kWh")
            show_plot(
                figure,
                "Hourly and smoothed carbon intensity at workload submission times",
                height=340,
            )

    columns = st.columns(2)
    with columns[0]:
        metric("Total energy", f"{float(summary.get('total_energy_kwh', 0)) / 1000:,.1f} MWh")
    with columns[1]:
        metric("Baseline emissions", f"{float(summary.get('baseline_emissions_kgco2e', 0)) / 1000:,.2f} tCO₂e")
    columns = st.columns(2)
    with columns[0]:
        metric("Optimized emissions", f"{float(summary.get('optimized_emissions_kgco2e', 0)) / 1000:,.2f} tCO₂e")
    with columns[1]:
        metric("Mean carbon intensity", f"{float(summary.get('average_carbon_intensity', 0)):.1f} gCO₂e/kWh")

    with st.container(border=True):
        st.subheader("Schedule emissions comparison")
        emissions = pd.DataFrame({
            "Schedule": ["Baseline", "Carbon-aware"],
            "Emissions (tCO₂e)": [
                float(summary.get("baseline_emissions_kgco2e", 0)) / 1000,
                float(summary.get("optimized_emissions_kgco2e", 0)) / 1000,
            ],
        })
        figure = px.bar(
            emissions,
            x="Schedule",
            y="Emissions (tCO₂e)",
            color="Schedule",
            color_discrete_map={
                "Baseline": "#718096",
                "Carbon-aware": "#42D6B0",
            },
        )
        figure.update_layout(showlegend=False)
        show_plot(figure, "Emissions for baseline and carbon-aware schedules", height=300)

    if not processed.empty:
        with st.container(border=True):
            st.subheader("Workload energy profile")
            by_type = (
                processed.groupby("workload_type", as_index=False)
                .agg(energy_kwh=("energy_kwh", "sum"))
                .sort_values("energy_kwh", ascending=False)
            )
            figure = px.bar(
                by_type,
                x="workload_type",
                y="energy_kwh",
                color="energy_kwh",
                color_continuous_scale=["#174A4A", "#42D6B0"],
            )
            figure.update_layout(coloraxis_showscale=False)
            show_plot(figure, "Total estimated energy consumption by workload type")

elif page == "Data explorer":
    header("Data explorer", "Inspect generated inputs and the processed workload feature set.")
    if not processed.empty:
        columns = st.columns(4)
        with columns[0]:
            metric("Processed rows", f"{len(processed):,}")
        with columns[1]:
            metric("Feature columns", f"{len(processed.columns):,}")
        with columns[2]:
            metric("Workload classes", f"{processed['workload_type'].nunique():,}")
        with columns[3]:
            missing_cells = int(processed.isna().sum().sum())
            metric("Missing cells", f"{missing_cells:,}")

        selected_types = st.multiselect(
            "Workload types",
            options=sorted(processed["workload_type"].dropna().unique()),
            default=sorted(processed["workload_type"].dropna().unique()),
        )
        filtered = processed[processed["workload_type"].isin(selected_types)]
        st.dataframe(
            filtered.head(500),
            width="stretch",
            hide_index=True,
            alt="Preview of processed workload records and engineered features",
        )
        st.caption(f"Showing up to 500 of {len(filtered):,} filtered records.")
    else:
        st.info("Processed workload data is not available.")

    upload = st.file_uploader("Inspect a workload CSV", type="csv")
    if upload is not None:
        uploaded = pd.read_csv(upload)
        st.caption("Preview only; this upload does not replace pipeline input files.")
        st.dataframe(
            uploaded.head(100),
            width="stretch",
            hide_index=True,
            alt="Preview of uploaded workload CSV",
        )

elif page == "Big data analytics":
    header("Big data analytics", "Hourly workload, energy, renewable, and carbon aggregates.")
    st.info(str(summary.get("spark_status", "Analytics status unavailable")))
    if not processed.empty:
        hourly = (
            processed.groupby("submission_hour", as_index=False)
            .agg(
                mean_carbon_intensity=("carbon_intensity", "mean"),
                mean_renewable_pct=("renewable_energy_pct", "mean"),
                workload_count=("workload_id", "count"),
                energy_kwh=("energy_kwh", "sum"),
            )
            .sort_values("submission_hour")
        )
        columns = st.columns(3)
        with columns[0]:
            metric("Hourly buckets", f"{len(hourly):,}")
        with columns[1]:
            metric("Mean carbon", f"{hourly['mean_carbon_intensity'].mean():.1f} gCO₂e/kWh")
        with columns[2]:
            metric("Mean renewable share", f"{hourly['mean_renewable_pct'].mean():.1f}%")

        left, right = st.columns(2, gap="medium")
        with left:
            with st.container(border=True):
                st.subheader("Carbon intensity by hour")
                figure = px.line(
                    hourly,
                    x="submission_hour",
                    y="mean_carbon_intensity",
                    markers=True,
                )
                show_plot(figure, "Hourly mean carbon intensity")
        with right:
            with st.container(border=True):
                st.subheader("Workload volume by hour")
                figure = px.area(
                    hourly,
                    x="submission_hour",
                    y="workload_count",
                )
                show_plot(figure, "Workload count by submission hour")
        st.dataframe(
            hourly,
            width="stretch",
            hide_index=True,
            alt="Hourly workload and carbon analytics",
        )

elif page == "Carbon prediction":
    header("Carbon prediction", "Time-ordered holdout evaluation for the Random Forest regressor.")
    columns = st.columns(2)
    with columns[0]:
        metric("MAE", f"{float(summary.get('mae', 0)):.2f} gCO₂e/kWh")
    with columns[1]:
        metric("RMSE", f"{float(summary.get('rmse', 0)):.2f} gCO₂e/kWh")
    columns = st.columns(2)
    with columns[0]:
        metric("R²", f"{float(summary.get('r2', 0)):.3f}")
    with columns[1]:
        metric("Holdout rows", f"{int(summary.get('test_records', 0)):,}")

    if not predictions.empty:
        hourly_prediction = (
            predictions.groupby("submission_hour", as_index=False)
            .agg(
                actual=("actual_carbon_intensity", "mean"),
                predicted=("predicted_carbon_intensity", "mean"),
            )
            .sort_values("submission_hour")
        )
        left, right = st.columns(2, gap="medium")
        with left:
            with st.container(border=True):
                st.subheader("Actual and predicted signal")
                figure = go.Figure()
                figure.add_trace(go.Scatter(
                    x=hourly_prediction["submission_hour"],
                    y=hourly_prediction["actual"],
                    name="Actual",
                    mode="lines",
                ))
                figure.add_trace(go.Scatter(
                    x=hourly_prediction["submission_hour"],
                    y=hourly_prediction["predicted"],
                    name="Predicted",
                    mode="lines",
                ))
                show_plot(
                    figure,
                    "Actual versus predicted carbon intensity over the holdout period",
                )
        with right:
            with st.container(border=True):
                st.subheader("Prediction residuals")
                residuals = hourly_prediction.assign(
                    residual=hourly_prediction["actual"] - hourly_prediction["predicted"]
                )
                figure = px.histogram(residuals, x="residual", nbins=30)
                figure.update_layout(xaxis_title="Actual - predicted (gCO₂e/kWh)")
                show_plot(figure, "Distribution of carbon prediction residuals")
        st.dataframe(
            hourly_prediction,
            width="stretch",
            hide_index=True,
            alt="Aggregated actual and predicted carbon intensity",
        )
    else:
        st.info("No held-out prediction records are available.")

elif page == "Scheduler":
    header("Workload scheduler", "Explore priority-aware placements and deadline/capacity outcomes.")
    if not schedule.empty:
        status_options = ["All"] + sorted(schedule["schedule_status"].dropna().unique())
        status_filter = st.selectbox("Execution status", status_options)
        priority_options = sorted(schedule["priority"].dropna().unique())
        priorities = st.multiselect(
            "Priority levels",
            options=priority_options,
            default=priority_options,
        )
        filtered = schedule[schedule["priority"].isin(priorities)]
        if status_filter != "All":
            filtered = filtered[filtered["schedule_status"].eq(status_filter)]

        scheduled = filtered[
            filtered["schedule_status"].eq("Scheduled")
        ].copy()
        columns = st.columns(3)
        with columns[0]:
            metric("Visible workloads", f"{len(filtered):,}")
        with columns[1]:
            metric("Visible scheduled", f"{len(scheduled):,}")
        with columns[2]:
            metric("Capacity limit", "500 kW / hour")

        if not scheduled.empty:
            start_column = (
                "scheduled_start_optimized"
                if "scheduled_start_optimized" in scheduled.columns
                else "scheduled_start"
            )
            timeline = scheduled.dropna(subset=[start_column, "scheduled_end"])
            if not timeline.empty:
                with st.container(border=True):
                    st.subheader("Optimized execution timeline · first 250")
                    timeline = timeline.head(250).sort_values(start_column)
                    figure = px.timeline(
                        timeline,
                        x_start=start_column,
                        x_end="scheduled_end",
                        y="workload_id",
                        color="priority",
                        hover_data=["workload_type", "power_kw", "carbon_intensity"],
                        color_continuous_scale=["#154E4B", "#42D6B0"],
                    )
                    figure.update_yaxes(autorange="reversed", title_text="Workload")
                    show_plot(figure, "Optimized workload start and end times", height=480)

        st.dataframe(
            filtered.head(1000),
            width="stretch",
            hide_index=True,
            alt="Scheduled and unscheduled workload results",
        )
        st.caption(f"Showing up to 1,000 of {len(filtered):,} filtered records.")
    else:
        st.info("Scheduler output is not available.")

elif page == "Energy analytics":
    header("Energy analytics", "Estimated electricity use and operational emissions by workload.")
    columns = st.columns(2)
    with columns[0]:
        metric("Total energy", f"{float(summary.get('total_energy_kwh', 0)) / 1000:,.1f} MWh")
    with columns[1]:
        metric("Estimated emissions", f"{float(summary.get('total_emissions_kgco2e', 0)) / 1000:,.1f} tCO₂e")
    columns = st.columns(2)
    with columns[0]:
        metric("Average carbon intensity", f"{float(summary.get('average_carbon_intensity', 0)):.1f} gCO₂e/kWh")
    with columns[1]:
        metric("Renewable share", f"{float(summary.get('average_renewable_pct', 0)):.1f}%")

    if not processed.empty:
        by_type = (
            processed.groupby("workload_type", as_index=False)
            .agg(
                energy_kwh=("energy_kwh", "sum"),
                emissions_kgco2e=("emissions_kgco2e", "sum"),
                workload_count=("workload_id", "count"),
            )
            .sort_values("energy_kwh", ascending=False)
        )
        left, right = st.columns(2, gap="medium")
        with left:
            with st.container(border=True):
                st.subheader("Energy by workload class")
                show_plot(
                    px.bar(by_type, x="workload_type", y="energy_kwh"),
                    "Estimated energy consumed by workload class",
                )
        with right:
            with st.container(border=True):
                st.subheader("Emissions by workload class")
                show_plot(
                    px.bar(by_type, x="workload_type", y="emissions_kgco2e"),
                    "Estimated emissions by workload class",
                )
        st.dataframe(
            by_type,
            width="stretch",
            hide_index=True,
            alt="Energy and emissions totals by workload class",
        )

elif page == "Emissions":
    header("Emission comparison", "Baseline and carbon-aware schedules compared on common scheduled jobs.")
    baseline = float(summary.get("baseline_emissions_kgco2e", 0))
    optimized = float(summary.get("optimized_emissions_kgco2e", 0))
    reduction = float(summary.get("emission_reduction_kgco2e", 0))
    reduction_pct = float(summary.get("emission_reduction_pct", 0))
    columns = st.columns(2)
    with columns[0]:
        metric("Baseline", f"{baseline / 1000:,.2f} tCO₂e")
    with columns[1]:
        metric("Optimized", f"{optimized / 1000:,.2f} tCO₂e")
    columns = st.columns(2)
    with columns[0]:
        metric("Avoided emissions", f"{reduction / 1000:,.2f} tCO₂e")
    with columns[1]:
        metric("Estimated reduction", f"{reduction_pct:.2f}%")

    comparison = pd.DataFrame({
        "Schedule": ["Baseline", "Carbon-aware"],
        "Emissions (tCO₂e)": [baseline / 1000, optimized / 1000],
    })
    with st.container(border=True):
        st.subheader("Like-for-like schedule comparison")
        show_plot(
            px.bar(
                comparison,
                x="Schedule",
                y="Emissions (tCO₂e)",
                color="Schedule",
                color_discrete_map={
                    "Baseline": "#718096",
                    "Carbon-aware": "#42D6B0",
                },
            ).update_layout(showlegend=False),
            "Baseline and carbon-aware emissions for workloads scheduled by both plans",
        )
    st.caption(
        "Emissions are estimates based on synthetic carbon-intensity data. "
        "The comparison uses workloads successfully scheduled by both plans."
    )

elif page == "Reports":
    header("Reports & exports", "Download generated pipeline artifacts for further analysis.")
    outputs = [
        ("Analytics summary", ANALYTICS_CSV),
        ("Processed workloads", PROCESSED_CSV),
        ("Model predictions", PREDICTIONS_CSV),
        ("Schedule results", SCHEDULE_CSV),
    ]
    for label, path in outputs:
        with st.container(border=True):
            left, right = st.columns([3, 1], vertical_alignment="center")
            with left:
                st.subheader(label)
                st.caption(
                    f"{path.name} · {path.stat().st_size / 1024:,.1f} KB"
                    if path.exists()
                    else "Not generated yet"
                )
            with right:
                if path.exists():
                    st.download_button(
                        "Download CSV",
                        data=path.read_bytes(),
                        file_name=path.name,
                        mime="text/csv",
                        width="stretch",
                        key=f"download_{path.stem}",
                    )

elif page == "About":
    header("System overview", "Architecture, assumptions, and technical scope.")
    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            st.subheader("Pipeline")
            st.markdown("""
            1. Generate synthetic workload and grid-carbon data
            2. Validate, clean, and engineer features
            3. Aggregate workload, energy, and carbon metrics
            4. Train a time-ordered Random Forest holdout model
            5. Schedule jobs against deadlines and hourly capacity
            6. Compare baseline and carbon-aware emissions
            """)
    with right:
        with st.container(border=True):
            st.subheader("Methods & constraints")
            st.markdown("""
            - **Prediction:** Random Forest regression
            - **Validation:** chronological 80/20 split
            - **Scheduler:** priority-ordered feasible-slot search
            - **Capacity:** configured per-hour power ceiling
            - **Energy:** power (kW) × execution time (hours)
            - **Emissions:** energy × intensity ÷ 1,000
            """)
    st.warning(
        "All workload and electricity-carbon records are synthetic. "
        "Predictions and emissions are demonstration estimates, not live grid measurements.",
        title="Data and model limitation",
    )
