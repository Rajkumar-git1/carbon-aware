from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODEL_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "output"
PUBLIC_DIR = BASE_DIR / "public"
PUBLIC_DATA_DIR = PUBLIC_DIR / "data"

WORKLOADS_CSV = RAW_DATA_DIR / "workloads.csv"
CARBON_CSV = RAW_DATA_DIR / "carbon_intensity.csv"
PROCESSED_CSV = PROCESSED_DATA_DIR / "processed_data.csv"
MODEL_PATH = MODEL_DIR / "carbon_model.pkl"
SCHEDULE_CSV = OUTPUT_DIR / "scheduled_workloads.csv"
ANALYTICS_CSV = OUTPUT_DIR / "analytics_report.csv"
PREDICTIONS_CSV = OUTPUT_DIR / "carbon_predictions.csv"

DATASET_SIZE = 10_000
RANDOM_SEED = 42
HOURLY_CAPACITY_KW = 500.0