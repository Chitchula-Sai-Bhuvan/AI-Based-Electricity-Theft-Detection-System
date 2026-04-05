import json
from typing import Any, Dict, List

import joblib
import pandas as pd

model_bundle = None


def _feature_frame(df: pd.DataFrame, required_columns: List[str]) -> pd.DataFrame:
    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required input fields: {missing}")

    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
    out["hour"] = out["timestamp"].dt.hour.fillna(0).astype(int)
    out["dayofweek"] = out["timestamp"].dt.dayofweek.fillna(0).astype(int)
    return out


def init() -> None:
    global model_bundle
    model_bundle = joblib.load("iforest_pipeline.pkl")


def run(raw_data: Any) -> List[Dict[str, Any]]:
    try:
        payload = json.loads(raw_data) if isinstance(raw_data, str) else raw_data
        if isinstance(payload, dict):
            records = [payload]
        elif isinstance(payload, list):
            records = payload
        else:
            raise ValueError("Input must be a JSON object or array of objects")

        df = pd.DataFrame(records)
        feat_df = _feature_frame(df, model_bundle["required_columns"])
        X = feat_df[model_bundle["feature_columns"]]

        pipeline = model_bundle["pipeline"]
        preds = pipeline.predict(X)
        scores = pipeline.decision_function(X)

        response = []
        for i in range(len(df)):
            response.append(
                {
                    "meter_id": str(df.iloc[i]["meter_id"]),
                    "timestamp": str(df.iloc[i]["timestamp"]),
                    "is_anomaly": int(preds[i] == -1),
                    "anomaly_score": float(scores[i]),
                }
            )
        return response
    except Exception as ex:
        return [{"error": str(ex)}]
