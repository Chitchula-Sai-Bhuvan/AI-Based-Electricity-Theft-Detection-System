import argparse
import os
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd


def generate_rows(n_rows: int, start_time: datetime) -> pd.DataFrame:
    rows = []
    meter_ids = [f"meter-{i:03d}" for i in range(1, 51)]

    for i in range(n_rows):
        meter_id = random.choice(meter_ids)
        timestamp = start_time + timedelta(seconds=30 * i)

        voltage = np.random.normal(228, 6)
        current = np.random.normal(10, 2.5)
        pf = np.clip(np.random.normal(0.92, 0.05), 0.65, 0.99)
        power_kwh = max(0.05, (voltage * current * pf) / 1000.0)

        theft = np.random.rand() < 0.04
        if theft:
            power_kwh = power_kwh * np.random.uniform(0.10, 0.35)
            current = current * np.random.uniform(0.2, 0.5)
            pf = np.clip(pf * np.random.uniform(0.7, 0.95), 0.5, 0.95)

        rows.append(
            {
                "meter_id": meter_id,
                "timestamp": timestamp.isoformat(),
                "voltage": round(float(voltage), 3),
                "current": round(float(current), 3),
                "power_kwh": round(float(power_kwh), 3),
                "pf": round(float(pf), 3),
                "synthetic_theft_flag": int(theft),
            }
        )

    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic smart meter dataset")
    parser.add_argument("--rows", type=int, default=20000, help="Number of rows")
    parser.add_argument("--out", type=str, default="data/smart_meter_data.csv", help="Output CSV path")
    args = parser.parse_args()

    start_time = datetime.utcnow() - timedelta(days=30)
    df = generate_rows(args.rows, start_time)

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    df.to_csv(args.out, index=False)
    print(f"Saved {len(df)} rows to {args.out}")


if __name__ == "__main__":
    main()
