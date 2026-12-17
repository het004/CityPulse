#!/usr/bin/env python3
"""Local Bronze prototype: one saved NWS snapshot JSON -> Bronze Parquet.

Implements data_contracts/bronze_weather_observations.yaml: flattens the
documented properties into typed columns, preserves the full payload in
raw_payload, and adds standard ingestion metadata. Re-running on the same
snapshot file detects the deterministic batch_id and writes nothing.
Use --force to rebuild deliberately. Fetch snapshots first with
src/ingestion/weather_client.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SNAPSHOT_DIR = PROJECT_ROOT / "data" / "raw" / "weather"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "bronze" / "raw_weather_observations"

SCHEMA_VERSION = 1
NULL_TOKEN = "<null>"

# (bronze_column, properties metric key) for flattened double fields.
METRIC_FIELDS = [
    ("temperature_c", "temperature"),
    ("dewpoint_c", "dewpoint"),
    ("wind_speed_kmh", "windSpeed"),
    ("wind_gust_kmh", "windGust"),
    ("wind_direction_deg", "windDirection"),
    ("barometric_pressure_pa", "barometricPressure"),
    ("sea_level_pressure_pa", "seaLevelPressure"),
    ("relative_humidity_pct", "relativeHumidity"),
    ("heat_index_c", "heatIndex"),
    ("wind_chill_c", "windChill"),
    ("visibility_m", "visibility"),
]


def sha256_of_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def metric_value(props: dict, key: str):
    metric = props.get(key) or {}
    value = metric.get("value")
    return None if value is None else float(value)


def render_value(value) -> str:
    if value is None:
        return NULL_TOKEN
    if isinstance(value, float) and value != value:  # NaN
        return NULL_TOKEN
    if isinstance(value, float):
        return repr(value)
    return str(value)


def default_snapshot() -> Path:
    snapshots = sorted(DEFAULT_SNAPSHOT_DIR.glob("*.json"))
    if not snapshots:
        raise FileNotFoundError(
            f"No snapshots in {DEFAULT_SNAPSHOT_DIR}; run weather_client.py first"
        )
    return snapshots[-1]


def existing_batch_ids(output: Path) -> set[str]:
    if not output.exists() or not list(output.rglob("*.parquet")):
        return set()
    return set(pq.read_table(output, columns=["batch_id"]).column("batch_id").to_pylist())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=None, help="Snapshot JSON file")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--force", action="store_true", help="Delete and rebuild output")
    args = parser.parse_args()

    input_path = args.input or default_snapshot()
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    props = payload.get("properties", {})
    file_sha = sha256_of_file(input_path)
    station_id = props.get("stationId", "unknown")
    batch_id = f"nws_{station_id.lower()}:{file_sha[:16]}"

    if args.output.exists() and batch_id in existing_batch_ids(args.output):
        print(f"ALREADY_INGESTED batch_id={batch_id} output={args.output}")
        print("No rows written (duplicate batch detected). Use --force to rebuild.")
        return

    if args.output.exists() and args.force:
        shutil.rmtree(args.output)

    metrics = {col: metric_value(props, key) for col, key in METRIC_FIELDS}
    obs_ts_raw = props.get("timestamp")
    obs_ts = datetime.fromisoformat(obs_ts_raw) if obs_ts_raw else None

    identity_values = [
        station_id,
        obs_ts_raw,
        metrics["temperature_c"],
        metrics["wind_speed_kmh"],
        metrics["wind_direction_deg"],
        props.get("textDescription"),
    ]
    record_hash = hashlib.sha256(
        "|".join(render_value(v) for v in identity_values).encode("utf-8")
    ).hexdigest()

    columns: list[tuple[str, pa.Array]] = [
        ("station_id", pa.array([station_id])),
        ("station_name", pa.array([props.get("stationName")])),
        (
            "observation_timestamp",
            pa.array([obs_ts], type=pa.timestamp("us", tz="UTC")),
        ),
    ]
    for col, _key in METRIC_FIELDS:
        columns.append((col, pa.array([metrics[col]], type=pa.float64())))
    columns.append(("text_description", pa.array([props.get("textDescription")])))
    columns.append(("raw_message", pa.array([props.get("rawMessage")])))
    columns.append(
        (
            "raw_payload",
            pa.array(
                [json.dumps(payload, sort_keys=True, separators=(",", ":"))]
            ),
        )
    )

    now = datetime.now(timezone.utc)
    columns += [
        ("ingestion_timestamp", pa.array([now], type=pa.timestamp("us", tz="UTC"))),
        ("source_file", pa.array([input_path.name])),
        ("source_file_sha256", pa.array([file_sha])),
        ("batch_id", pa.array([batch_id])),
        ("source_record_hash", pa.array([record_hash])),
        ("schema_version", pa.array([SCHEMA_VERSION], type=pa.int64())),
    ]

    table = pa.table({name: arr for name, arr in columns})
    ds.write_dataset(
        table,
        args.output,
        format="parquet",
        existing_data_behavior="overwrite_or_ignore",
    )

    output_rows = ds.dataset(args.output, format="parquet").count_rows()
    print(f"input_snapshot={input_path.name}")
    print(f"output_rows={output_rows}")
    print(f"station={station_id} observation_timestamp={obs_ts_raw}")
    print(f"temperature_c={metrics['temperature_c']}")
    print(f"batch_id={batch_id}")
    print(f"source_record_hash={record_hash}")
    print(f"columns={table.num_columns} output={args.output}")
    assert output_rows == 1
    assert table.num_columns == 23


if __name__ == "__main__":
    main()
