#!/usr/bin/env python3
"""Local Bronze prototype: NYC taxi zone lookup CSV -> Bronze Parquet dataset.

Implements data_contracts/bronze_taxi_zones.yaml locally with pyarrow:
preserves all 4 source columns exactly as-is and adds ingestion metadata.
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
import pyarrow.csv as pacsv
import pyarrow.dataset as ds
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "taxi_zone_lookup.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "bronze" / "raw_taxi_zones"

SCHEMA_VERSION = 1
NULL_TOKEN = "<null>"
IDENTITY_FIELDS = ["LocationID", "Borough", "Zone", "service_zone"]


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
    return str(value)


def record_hashes(table: pa.Table) -> list[str]:
    columns = [table.column(field).to_pylist() for field in IDENTITY_FIELDS]
    return [
        hashlib.sha256(
            "|".join(render_value(v) for v in row).encode("utf-8")
        ).hexdigest()
        for row in zip(*columns)
    ]


def existing_batch_ids(output: Path) -> set[str]:
    if not output.exists() or not list(output.rglob("*.parquet")):
        return set()
    return set(pq.read_table(output, columns=["batch_id"]).column("batch_id").to_pylist())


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

    table = pacsv.read_csv(args.input)
    row_count = table.num_rows
    location_ids = table.column("LocationID").to_pylist()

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
    print(f"location_id_min={min(location_ids)} location_id_max={max(location_ids)}")
    print(f"batch_id={batch_id}")
    print(f"source_file_sha256={file_sha}")
    print(f"columns={enriched.num_columns} output={args.output}")
    assert output_rows == row_count == 265
    assert enriched.num_columns == 10


if __name__ == "__main__":
    main()
