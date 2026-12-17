#!/usr/bin/env python3
"""Local Bronze prototype: NYC TLC yellow taxi -> Bronze Parquet dataset.

Implements data_contracts/bronze_yellow_taxi_trips.yaml locally with
pyarrow/pandas: preserves all 19 source columns exactly as-is and adds
ingestion metadata. This is a prototype to validate the contract; the final
Bronze Delta table in Databricks (PySpark) will reuse the same YAML contract.

Re-running with the same source file detects the existing deterministic
batch_id and does not write duplicates. Use --force to rebuild deliberately.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "yellow_tripdata_2024-01.parquet"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "bronze" / "raw_yellow_taxi_trips"

SCHEMA_VERSION = 1
NULL_TOKEN = "<null>"
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S.%f"
IDENTITY_FIELDS = [
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "PULocationID",
    "DOLocationID",
    "payment_type",
    "fare_amount",
    "total_amount",
]


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_value(value) -> str:
    if value is None:
        return NULL_TOKEN
    if isinstance(value, float) and value != value:  # NaN
        return NULL_TOKEN
    if isinstance(value, datetime):
        return value.strftime(TIMESTAMP_FORMAT)
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float):
        return repr(value)
    return str(value)


def record_hashes(table: pa.Table) -> list[str]:
    columns = [table.column(field).to_pylist() for field in IDENTITY_FIELDS]
    hashes: list[str] = []
    for row in zip(*columns):
        rendered = "|".join(render_value(v) for v in row)
        hashes.append(hashlib.sha256(rendered.encode("utf-8")).hexdigest())
    return hashes


def existing_batch_ids(output: Path) -> set[str]:
    if not output.exists():
        return set()
    parts = list(output.rglob("*.parquet"))
    if not parts:
        return set()
    batch_col = pq.read_table(output, columns=["batch_id"]).column("batch_id")
    return set(batch_col.to_pylist())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--force", action="store_true", help="Delete and rebuild output")
    args = parser.parse_args()

    file_sha = sha256_of(args.input)
    batch_id = f"{args.input.stem}:{file_sha[:16]}"

    if args.output.exists() and batch_id in existing_batch_ids(args.output):
        print(f"ALREADY_INGESTED batch_id={batch_id} output={args.output}")
        print("No rows written (duplicate batch detected). Use --force to rebuild.")
        return

    if args.output.exists() and args.force:
        shutil.rmtree(args.output)

    table = pq.read_table(args.input)
    row_count = table.num_rows

    hashes = record_hashes(table)
    now = datetime.now(timezone.utc)

    enriched = (
        table.append_column(
            "ingestion_timestamp",
            pa.array([now] * row_count, type=pa.timestamp("us", tz="UTC")),
        )
        .append_column("source_file", pa.array([args.input.name] * row_count))
        .append_column("source_file_sha256", pa.array([file_sha] * row_count))
        .append_column("batch_id", pa.array([batch_id] * row_count))
        .append_column("source_record_hash", pa.array(hashes))
        .append_column(
            "schema_version", pa.array([SCHEMA_VERSION] * row_count, type=pa.int64())
        )
    )

    ds.write_dataset(
        enriched,
        args.output,
        format="parquet",
        existing_data_behavior="overwrite_or_ignore",
    )

    output_rows = ds.dataset(args.output, format="parquet").count_rows()
    print(f"input_rows={row_count}")
    print(f"output_rows={output_rows}")
    print(f"batch_id={batch_id}")
    print(f"source_file_sha256={file_sha}")
    print(f"first_hash={hashes[0] if hashes else ''}")
    print(f"columns={enriched.num_columns} output={args.output}")
    assert output_rows == row_count
    assert enriched.num_columns == 25


if __name__ == "__main__":
    main()
