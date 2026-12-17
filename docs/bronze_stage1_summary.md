# Stage 1 Gate — Bronze (local prototypes)

Date of verification: 2026-12-17
Scope: Bronze ingestion patterns proven locally with pyarrow/pandas for all
three Release 1 batch/API sources. **These are local Parquet prototypes, not
the final Databricks Delta tables** — the Databricks phase ports the same
YAML contracts to Auto Loader / PySpark / Delta.

## Artifact inventory

| Source | Contract | Ingestion code | Local raw input | Local Bronze output | Rows | Columns |
|---|---|---|---|---|---:|---:|
| Yellow Taxi trips | `data_contracts/bronze_yellow_taxi_trips.yaml` | `src/pipelines/bronze/yellow_taxi_bronze.py` (+ profiler `scripts/profile_tlc.py`, findings in `docs/data/tlc_schema.md`) | `data/raw/yellow_tripdata_2024-01.parquet` | `data/bronze/raw_yellow_taxi_trips/part-0.parquet` | 2,964,624 | 25 (19 source + 6 metadata) |
| Taxi Zones | `data_contracts/bronze_taxi_zones.yaml` | `src/pipelines/bronze/taxi_zones_bronze.py` | `data/raw/taxi_zone_lookup.csv` | `data/bronze/raw_taxi_zones/part-0.parquet` | 265 | 10 (4 source + 6 metadata) |
| Weather (NWS KLGA) | `data_contracts/bronze_weather_observations.yaml` | `src/ingestion/weather_client.py`, `src/pipelines/bronze/weather_bronze.py` | `data/raw/weather/nws_KLGA_2026-12-17T09-51-00-00-00.json` | `data/bronze/raw_weather_observations/part-0.parquet` | 1 | 23 (17 flattened/payload + 6 metadata) |

Common metadata on every Bronze row (per contract): `ingestion_timestamp`,
`source_file`, `source_file_sha256`, `batch_id`, `source_record_hash`,
`schema_version` (= 1 for all three contracts).

## Verification evidence (run 2026-12-17)

- Yellow Taxi: input rows = output rows (2,964,624); source column names/order
  preserved; `fare_amount` sum and max `trip_distance` identical raw vs Bronze;
  hashes 0 nulls, all length 64, all distinct in this file; single batch_id
  `yellow_tripdata_2024-01:c4d59da7bbc8abae`.
- Taxi Zones: 265 = 265 rows; values exactly equal to CSV; `LocationID` unique
  and complete 1–265 (264 Unknown, 265 Outside of NYC); hashes length 64,
  265 distinct; batch_id `taxi_zone_lookup:1a99e105092230f8`.
- Weather: 1 row; `raw_payload` parses and exactly matches the saved snapshot
  JSON; flattened `temperature_c` (3.3) matches payload; hash length 64;
  batch_id `nws_klga:b946ef18a4ea97d4`; expected nulls only where the API
  reported null metrics.
- Re-run idempotency (all three): second run on the same input detected the
  deterministic `batch_id` (`ALREADY_INGESTED`) and wrote nothing.

## Profile anomalies carried into Silver (do not fix in Bronze)

From `docs/data/tlc_schema.md` (Jan 2024): 140,162 rows null in
`passenger_count`/`RatecodeID`/`store_and_fwd_flag`/`congestion_surcharge`/
`Airport_fee`; timestamps starting in 2002; 870 rows dropoff <= pickup;
trip_distance max 312,722.3; negative fares on ~37k rows. Silver must
standardize, deduplicate on `source_record_hash`, and quarantine invalid rows
with thresholds chosen from these distributions — not guessed.

## Known limitations at this gate

- Local Parquet prototypes only: no Spark, Delta, Auto Loader, S3, or
  Databricks yet; hash canonical rendering (Python `repr` for doubles) must be
  re-validated when ported to Spark SQL expressions.
- Weather: exactly one snapshot ingested; no scheduled multi-fetch append
  handling and no historical weather (NWS latest endpoint cannot backfill).
- Streaming Bronze (`raw_taxi_events`) intentionally not started — it is
  Phase B of the blueprint, after Silver/Gold batch foundations.
- `pyproject.toml` currently declares no dependencies; `pyarrow`/`pandas`
  were installed only into the local `.venv`. Recording dependencies is a
  separate cleanup step.
- No automated test suite yet (pytest was deliberately not added in Stage 1);
  verification above was by scripted checks run at each step.
- No git repository initialized yet.

## Stage 1 gate verdict

PASS for local Bronze foundations: all three sources follow one contract →
script → Bronze pattern with traceable metadata, deterministic batch/hash,
and verified no-duplicate re-runs. Next stage is Silver design.
