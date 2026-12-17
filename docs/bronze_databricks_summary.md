# Databricks Bronze — Verification Summary

Date of verification: 2026-12-17
Scope: Bronze Delta tables created in the user's Databricks workspace from
files landed in a Unity Catalog volume, verified against the local-prototype
oracle in `docs/data/bronze_stage1_summary.md`. Silver/Gold have not started.

## Environment facts (from read-only inspection)

- Spark version: 4.2.0 (Spark Connect serverless compute; no classic cluster
  configs exposed — `spark.master`/`clusterId` unavailable)
- Catalogs visible: `samples`, `system`, `workspace`; current: `workspace.default`
- Landing volume: `workspace.default.citypulse_landing`
  (`/Volumes/workspace/default/citypulse_landing`), created empty then filled
  via UI upload. Public DBFS root is disabled (expected; not used).

## Landing files in the volume (verified by size)

| File | Bytes | Source |
|---|---:|---|
| `yellow_tripdata_2024-01.parquet` | 49,961,641 | NYC TLC (local SHA-256 `c4d59da7…2030510`) |
| `taxi_zone_lookup.csv` | 12,331 | NYC TLC (local SHA-256 `1a99e105…222c8ed`) |
| `nws_KLGA_2026-12-17T09-51-00-00-00.json` | 3,892 | NWS snapshot saved locally (SHA-256 `b946ef18…51b51`) |

## Bronze tables created (all overwrite mode, `schema_version = 1`)

| Table | Rows | Columns | Verification highlights |
|---|---:|---:|---|
| `workspace.default.raw_yellow_taxi_trips` | 2,964,624 | 25 (19 source + 6 metadata) | Hashes: 2,964,624 distinct, 0 nulls, length 64; batch `yellow_tripdata_2024-01:c4d59da7bbc8abae` — matches local oracle counts exactly |
| `workspace.default.raw_taxi_zones` | 265 | 10 (4 + 6) | `LocationID` 265 distinct, min 1, max 265; batch `taxi_zone_lookup:1a99e105092230f8` |
| `workspace.default.raw_weather_observations` | 1 | 23 (17 + 6) | `temperature_c = 3.3` matches parsed `raw_payload`; batch `nws_klga:b946ef18a4ea97d4`; expected nulls (`heat_index_c`, `wind_gust_kmh`) |

Metadata pattern identical to local contracts: `ingestion_timestamp`,
`source_file`, `source_file_sha256`, `batch_id`, `source_record_hash`
(Spark `sha2(concat_ws(...), 256)` with `<null>` coalescing),
`schema_version`.

## Issues found and fixed during the runs

- Spark JSON reads the pretty-printed weather snapshot as corrupt records
  (`_corrupt_record`) unless `multiLine=true` — fixed and re-verified;
  same file/SHA reused, no re-upload needed.
- Weather table column order initially differed from the contract
  (old ordering block); rewritten once with an explicit column-order
  select + assert. Final order matches the local Bronze layout.

## Caveats

- `workspace.default` is a **prototype namespace**. The Phase C trial will
  recreate these layers under proper dev/staging catalogs backed by S3
  external locations — contracts and code carry over, object names change.
- Tables are Unity Catalog managed tables in this workspace; managed storage
  is workspace-scoped until S3 external locations exist.
- Ingestion here used batch reads (`spark.read.parquet/csv/json`) from the
  volume. Auto Loader incremental/streaming ingestion and Lakeflow Jobs
  orchestration are later blueprint steps, not part of this verification.
- The executed notebook cells live in the Databricks workspace notebook;
  the local files under `src/pipelines/bronze/` remain the reference
  prototypes. Exporting/versioning the Databricks notebook code into this
  repo is a separate, explicit future step.
- Weather remains one snapshot (2026-12-17 KLGA latest observation);
  no scheduled fetching yet.

## Gate verdict

PASS for Databricks Bronze prototypes: all three sources are real Delta
tables matching the local oracle on rows, columns, batches, and hash
properties. Next stage: Silver contract, then Silver tables.
