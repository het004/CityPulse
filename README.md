# CityPulse

Urban Mobility & Transportation Intelligence Platform — a learning-grade,
production-style data platform built on NYC TLC trip data, enriched with
taxi-zone reference data and weather observations.

## Status

Stage 1 — Foundation + Bronze (in progress)

Architecture follows `CityPulse_Blueprint_v2.pdf`: Bronze / Silver / Gold
Delta Lake layers on AWS S3 + Databricks, orchestrated with Lakeflow Jobs,
governed by Unity Catalog.

## Workflow rule

Every step: explain first → permission → execute → verify → report.

## Structure (minimal, Stage 1)

```text
CityPulse/
├── config/
├── data_contracts/
├── docs/data/
├── scripts/
├── src/
│   ├── common/
│   └── pipelines/bronze/
├── tests/unit/
├── pyproject.toml
└── README.md
```
