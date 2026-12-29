"""Generate a deterministic, entirely synthetic Black Sea port-call dataset."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

def generate(n=1800, seed=42):
    rng = np.random.default_rng(seed)
    ports = ["Batumi", "Poti", "Constanta", "Varna", "Burgas"]
    # Arbitrary simulation parameters, NOT actual capacity or performance.
    vessel_types = ["Container", "General cargo", "Dry bulk", "Tanker"]
    units = {"Container": "TEU", "General cargo": "tonnes", "Dry bulk": "tonnes", "Tanker": "tonnes"}
    mean_rate = {"Container": 25, "General cargo": 200, "Dry bulk": 480, "Tanker": 650}
    rows = []
    for i in range(n):
        year = int(rng.choice([2024, 2025]))
        month = int(rng.integers(1, 13))
        port = str(rng.choice(ports))
        vessel = str(rng.choice(vessel_types))
        arrival = pd.Timestamp(year=year, month=month, day=int(rng.integers(1, 28)),
                               hour=int(rng.integers(0, 24)), minute=int(rng.integers(0, 60)))
        season = 1.35 if month in (11, 12, 1, 2) else 1.0
        congestion = 1.2 if port in ("Poti", "Constanta") else 1.0
        improvement = 0.87 if year == 2025 else 1.0
        wait = max(0.1, float(rng.gamma(1.8, 3.0) * season * congestion * improvement))
        cause = str(rng.choice(["Berth congestion", "Weather", "Documentation", "Tug/pilot availability"],
                               p=[.48, .25, .16, .11])) if wait > 6 else "None"
        service = max(4.0, float(rng.lognormal(3.15, .53) * (0.96 if year == 2025 else 1)))
        planned = arrival + pd.Timedelta(hours=2)
        berth = arrival + pd.Timedelta(minutes=round(wait * 60))
        departure = berth + pd.Timedelta(minutes=round(service * 60))
        rate = max(1, mean_rate[vessel] * float(rng.lognormal(0, .2)))
        volume = max(1, int(round(rate * service)))
        rows.append([f"PC-{i+1:05d}", port, vessel, arrival, planned, berth,
                     departure, volume, units[vessel], cause])
    return pd.DataFrame(rows, columns=["call_id", "port", "vessel_type", "arrival_utc",
        "planned_berth_utc", "berth_utc", "departure_utc", "cargo_volume", "cargo_unit", "delay_cause"])

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=1800)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=ROOT / "data/port_calls.csv")
    args = parser.parse_args()
    if args.n < 1:
        parser.error("--n must be positive")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    generate(args.n, args.seed).to_csv(args.output, index=False)
    print(f"Generated {args.n:,} synthetic port calls: {args.output}")
