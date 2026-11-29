from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from config import MODEL_PATH, PREDICTIONS_CSV


FEATURE_COLUMNS = [
    "hour",
    "day",
    "month",
    "day_of_week",
    "temperature",
    "renewable_energy_pct",
    "previous_hour_carbon",
]


def train_carbon_model(processed: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    ordered = processed.sort_values("submission_hour").copy()
    features = ordered[FEATURE_COLUMNS]
    target = ordered["carbon_intensity"]

    split_index = int(len(ordered) * 0.8)
    if split_index < 20 or len(ordered) - split_index < 5:
        raise ValueError("Not enough records for time-aware model training.")

    x_train = features.iloc[:split_index]
    x_test = features.iloc[split_index:]
    y_train = target.iloc[:split_index]
    y_test = target.iloc[split_index:]

    model = RandomForestRegressor(
        n_estimators=150,
        max_depth=12,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)

    rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
    metrics = {
        "mae": float(mean_absolute_error(y_test, predictions)),
        "rmse": rmse,
        "r2": float(r2_score(y_test, predictions)),
        "train_records": int(len(x_train)),
        "test_records": int(len(x_test)),
    }

    prediction_output = pd.DataFrame({
        "submission_hour": ordered["submission_hour"].iloc[split_index:].values,
        "actual_carbon_intensity": y_test.values,
        "predicted_carbon_intensity": predictions,
    })
    PREDICTIONS_CSV.parent.mkdir(parents=True, exist_ok=True)
    prediction_output.to_csv(PREDICTIONS_CSV, index=False)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({
        "model": model,
        "features": FEATURE_COLUMNS,
        "metrics": metrics,
    }, MODEL_PATH)
    return metrics, prediction_output


def load_carbon_model(path: str | Path = MODEL_PATH) -> dict:
    model_path = Path(path)
    if not model_path.exists():
        raise FileNotFoundError(f"Carbon model not found: {model_path}")
    return joblib.load(model_path)


def predict_full_dataset(
    processed: pd.DataFrame,
    model_bundle: dict,
) -> pd.DataFrame:
    model = model_bundle["model"]
    features = model_bundle["features"]
    result = processed.copy()
    result["predicted_carbon_intensity"] = model.predict(result[features])
    return result
