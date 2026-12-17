# CityPulse

Urban Mobility & Transportation Intelligence Platform — a learning-grade,
production-style data platform built on NYC TLC trip data, enriched with
taxi-zone reference data and weather observations.

## Status

Stage 1 — Bronze local prototypes complete (gate: `docs/data/bronze_stage1_summary.md`);
Databricks Bronze also complete and verified against the local oracle
(`docs/data/bronze_databricks_summary.md`): `workspace.default.raw_yellow_taxi_trips`
(2,964,624 rows), `raw_taxi_zones` (265), and `raw_weather_observations` (1 snapshot)
as UC Delta tables fed from the `citypulse_landing` volume. Silver is next.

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
