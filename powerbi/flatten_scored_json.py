import argparse
import json
import os
from glob import glob

import pandas as pd


def flatten_record(doc: dict) -> dict:
    prediction = doc.get("prediction", {})
    source = doc.get("input", {})

    return {
        "processed_timestamp": doc.get("processed_timestamp"),
        "meter_id": prediction.get("meter_id", source.get("meter_id")),
        "event_timestamp": prediction.get("timestamp", source.get("timestamp")),
        "voltage": source.get("voltage"),
        "current": source.get("current"),
        "power_kwh": source.get("power_kwh"),
        "pf": source.get("pf"),
        "is_anomaly": prediction.get("is_anomaly", 0),
        "anomaly_score": prediction.get("anomaly_score", 0.0),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Flatten scored JSON files for Power BI")
    parser.add_argument("--input-dir", required=True, help="Directory with scored JSON files")
    parser.add_argument("--out", default="data/powerbi/scored_flat.csv", help="Output CSV path")
    args = parser.parse_args()

    files = sorted(glob(os.path.join(args.input_dir, "*.json")))
    if not files:
        raise FileNotFoundError(f"No JSON files found in {args.input_dir}")

    rows = []
    for path in files:
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        rows.append(flatten_record(doc))

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    df = pd.DataFrame(rows)
    df["processed_timestamp"] = pd.to_datetime(df["processed_timestamp"], errors="coerce")
    df["event_timestamp"] = pd.to_datetime(df["event_timestamp"], errors="coerce")
    df.to_csv(args.out, index=False)

    print(f"Flattened {len(df)} records to {args.out}")


if __name__ == "__main__":
    main()
