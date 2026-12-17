# CityPulse

Urban Mobility & Transportation Intelligence Platform — a learning-grade,
production-style data platform built on NYC TLC trip data, enriched with
taxi-zone reference data and weather observations.

## Status

Stage 1 — Bronze local prototypes complete (gate: `docs/data/bronze_stage1_summary.md`);
Silver is next. Yellow Taxi (Jan 2024, 2,964,624 rows), Taxi Zones (265 rows),
and one NWS weather snapshot are ingested to local Bronze Parquet datasets
following versioned YAML contracts in `data_contracts/`. These are prototypes
on the path to Databricks Delta tables (Auto Loader / PySpark), not the final
Delta outputs yet.

Architecture follows `CityPulse_Blueprint_v2.pdf`: Bronze / Silver / Gold
Delta Lake layers on AWS S3 + Databricks, orchestrated with Lakeflow Jobs,
governed by Unity Catalog.

## Workflow rule

Every step: explain first → permission → execute → verify → report.

## Structure

```text
CityPulse/
├── config/
├── data_contracts/          # bronze_*.yaml contracts (source of truth)
├── docs/data/               # tlc_schema.md, bronze_stage1_summary.md
├── scripts/
│   └── profile_tlc.py
├── src/
│   ├── common/
│   ├── ingestion/
│   │   └── weather_client.py
│   └── pipelines/bronze/    # yellow_taxi_bronze.py, taxi_zones_bronze.py, weather_bronze.py
├── tests/unit/
├── pyproject.toml
└── README.md
```

Local data (git-ignored): `data/raw/` inputs, `data/bronze/` prototype outputs.
Local Python environment: `.venv/` (pyarrow/pandas; not yet declared in `pyproject.toml`).
```
