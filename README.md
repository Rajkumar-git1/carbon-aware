# Carbon-Aware Big Data Analytics for Energy-Efficient Cloud and Data Center Workload Scheduling

A Python, Machine Learning, and analytics project for scheduling computing
workloads based on carbon intensity. The pipeline generates synthetic data,
trains a carbon predictor, creates schedules and reports, and exports a static
dashboard that can be hosted on Vercel. A Streamlit dashboard is also available
for local use.

## Local requirements

- Python 3.13
- Windows PowerShell

## Setup

```powershell
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the pipeline

```powershell
$env:ENABLE_PYSPARK = "0"
.\venv\Scripts\python.exe main.py
```

The pipeline writes CSV reports under `output/` and produces `public/data/`
for the static web dashboard. Java is not needed for this mode.

## Run the local Streamlit dashboard

```powershell
.\venv\Scripts\streamlit.exe run dashboard/app.py
```

## Deploy the static dashboard to Vercel

The Vercel deployment serves the pre-generated static assets in `public/`;
Python and Streamlit are not run on Vercel. Connect this GitHub repository to
the Vercel project in **Project Settings → Git**. Vercel then deploys pushes
to the production branch and creates preview deployments for other branches
and pull requests.

To publish refreshed dashboard data, run the pipeline and push the generated
static exports:

```powershell
$env:ENABLE_PYSPARK = "0"
.\venv\Scripts\python.exe main.py
git add public/data
git commit -m "Refresh dashboard data"
git push
```

For a one-off manual deployment, run `npx vercel deploy --project
carbon-aware-big-data --yes --prod` from the project root.

## Project structure

- `data/raw`: Generated workload and carbon datasets
- `data/processed`: Clean merged dataset
- `src`: Data, analytics, ML, energy, and scheduler modules
- `models`: Saved Random Forest model
- `output`: Scheduled workloads and reports
- `dashboard/app.py`: Interactive Streamlit application
- `public`: Static Vercel dashboard and generated dashboard data

## Data notice

The dataset is synthetic. It demonstrates project behavior and must not be
presented as real-world electricity measurements or verified emissions data.