from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from parse_headers import parse_subject


def _load_existing(parquet_path: Path) -> pd.DataFrame:
    if parquet_path.exists():
        return pd.read_parquet(parquet_path)
    return pd.DataFrame()


def _write_parquet(df: pd.DataFrame, parquet_path: Path) -> None:
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(parquet_path, index=False, compression="snappy")


def _row_from_csv(row: pd.Series) -> Dict[str, str | None]:
    subject = str(row.get("subject") or "")
    parsed = parse_subject(subject)
    flight_date = parsed.get("flight_date")
    flight_number = parsed.get("flight_number")
    city_pair = parsed.get("city_pair")

    flight_instance_id = None
    if flight_date and flight_number and city_pair:
        flight_instance_id = f"{flight_date}|{flight_number}|{city_pair}"

    return {
        "gmail_message_id": row.get("gmail_message_id"),
        "received_iso": row.get("received_iso"),
        "sender": row.get("sender"),
        "subject": subject,
        "flight_date": flight_date,
        "flight_number": flight_number,
        "dep": parsed.get("dep"),
        "arr": parsed.get("arr"),
        "city_pair": city_pair,
        "flight_instance_id": flight_instance_id,
        "message_type": parsed.get("message_type"),
    }


def main() -> None:
    input_path = Path("data/sample_emails.csv")
    output_path = Path("data/events.parquet")

    if not input_path.exists():
        print("No data/sample_emails.csv found.")
        return

    source_df = pd.read_csv(input_path)
    if source_df.empty:
        print("No rows in data/sample_emails.csv.")
        return

    rows: List[Dict[str, str | None]] = []
    for _, row in source_df.iterrows():
        rows.append(_row_from_csv(row))

    new_df = pd.DataFrame(rows)
    existing_df = _load_existing(output_path)

    if not existing_df.empty:
        combined = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        combined = new_df

    if not combined.empty:
        combined = combined.drop_duplicates(subset=["gmail_message_id"], keep="first")

    _write_parquet(combined, output_path)
    print(f"Wrote {len(combined)} rows to {output_path}")


if __name__ == "__main__":
    main()
