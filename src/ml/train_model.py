import argparse
import json
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


REQUIRED_COLUMNS = ["meter_id", "timestamp", "voltage", "current", "power_kwh", "pf"]
FEATURE_COLUMNS = ["voltage", "current", "power_kwh", "pf", "hour", "dayofweek"]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
    out["hour"] = out["timestamp"].dt.hour.fillna(0).astype(int)
    out["dayofweek"] = out["timestamp"].dt.dayofweek.fillna(0).astype(int)
    return out


def train(df: pd.DataFrame, contamination: float) -> Pipeline:
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[("num", numeric_transformer, FEATURE_COLUMNS)]
    )

    model = IsolationForest(
        n_estimators=250,
        contamination=contamination,
        random_state=42,
        n_jobs=-1,
    )

    pipeline = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("iforest", model),
        ]
    )

    X = df[FEATURE_COLUMNS].copy()
    pipeline.fit(X)
    return pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Isolation Forest for electricity theft anomalies")
    parser.add_argument("--input", required=True, help="Input CSV path")
    parser.add_argument("--model-out", default="artifacts/iforest_pipeline.pkl", help="Output model path")
    parser.add_argument("--metrics-out", default="artifacts/train_metrics.json", help="Output metrics path")
    parser.add_argument("--contamination", type=float, default=0.03, help="Expected anomaly ratio")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.model_out), exist_ok=True)
    os.makedirs(os.path.dirname(args.metrics_out), exist_ok=True)

    df = pd.read_csv(args.input)
    feat_df = build_features(df)
    pipeline = train(feat_df, args.contamination)

    X = feat_df[FEATURE_COLUMNS]
    preds = pipeline.predict(X)
    scores = pipeline.decision_function(X)

    anomalies = int((preds == -1).sum())
    total = len(preds)
    anomaly_rate = float(anomalies / max(total, 1))

    metrics = {
        "rows": total,
        "anomalies_predicted": anomalies,
        "anomaly_rate": anomaly_rate,
        "score_mean": float(np.mean(scores)),
        "score_std": float(np.std(scores)),
        "features": FEATURE_COLUMNS,
    }

    joblib.dump(
        {
            "pipeline": pipeline,
            "feature_columns": FEATURE_COLUMNS,
            "required_columns": REQUIRED_COLUMNS,
            "version": "1.0.0",
        },
        args.model_out,
    )

    with open(args.metrics_out, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Model saved to {args.model_out}")
    print(f"Metrics saved to {args.metrics_out}")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
