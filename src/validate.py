from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

import pandas as pd


def _normalize_set(values: Iterable[str]) -> Tuple[str, ...]:
    return tuple(sorted({value for value in values if value}))


def _mode_set(sets: List[Tuple[str, ...]]) -> Tuple[str, ...]:
    counts = Counter(sets)
    if not counts:
        return tuple()
    return max(counts.items(), key=lambda item: (item[1], item[0]))[0]


def _split_flight_instance_id(flight_instance_id: Optional[str]) -> tuple[Optional[str], Optional[str], Optional[str]]:
    if not flight_instance_id:
        return None, None, None
    parts = flight_instance_id.split("|")
    if len(parts) != 3:
        return None, None, None
    return parts[0], parts[1], parts[2]


def main() -> None:
    parquet_path = Path("data/events.parquet")
    report_path = Path("reports/incomplete_flights.csv")

    if not parquet_path.exists():
        print("No data/events.parquet found.")
        return

    df = pd.read_parquet(parquet_path)
    if df.empty:
        print("No rows in data/events.parquet.")
        return

    df = df.dropna(subset=["flight_instance_id"])
    if df.empty:
        print("No valid flight_instance_id rows.")
        return

    sets_by_flight = (
        df.groupby("flight_instance_id")["message_type"]
        .apply(_normalize_set)
        .reset_index(name="seen_set")
    )
    expected_set = _mode_set(sets_by_flight["seen_set"].tolist())

    rows = []
    for _, row in sets_by_flight.iterrows():
        seen_set = set(row["seen_set"])
        expected = set(expected_set)
        missing = sorted(expected - seen_set)
        extra = sorted(seen_set - expected)
        flight_date, flight_number, city_pair = _split_flight_instance_id(row["flight_instance_id"])
        if missing or extra:
            rows.append(
                {
                    "flight_instance_id": row["flight_instance_id"],
                    "flight_date": flight_date,
                    "flight_number": flight_number,
                    "city_pair": city_pair,
                    "seen_types": ",".join(sorted(seen_set)),
                    "missing_types": ",".join(missing),
                    "extra_types": ",".join(extra),
                }
            )

    report_df = pd.DataFrame(rows)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_df.to_csv(report_path, index=False)

    print(f"Expected message types: {','.join(expected_set) if expected_set else 'N/A'}")
    print(f"Wrote {len(report_df)} rows to {report_path}")


if __name__ == "__main__":
    main()
