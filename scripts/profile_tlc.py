#!/usr/bin/env python3
"""Profile a TLC yellow-taxi Parquet file and write docs/data/tlc_schema.md.

Local profiling only (pyarrow/pandas). No Bronze/Silver/Gold ingestion.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "yellow_tripdata_2024-01.parquet"
DEFAULT_OUTPUT = PROJECT_ROOT / "docs" / "data" / "tlc_schema.md"
SOURCE_URL = (
    "https://d37ci6vzurychx.cloudfront.net/trip-data/"
    "yellow_tripdata_2024-01.parquet"
)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fmt(value: float) -> str:
    return f"{value:.4f}" if pd.notna(value) else "n/a"


def main(input_path: Path = DEFAULT_INPUT, output_path: Path = DEFAULT_OUTPUT) -> Path:
    pf = pq.ParquetFile(input_path)
    meta = pf.metadata
    arrow_schema = pf.schema_arrow
    df = pf.read().to_pandas()

    lines: list[str] = []
    lines.append("# TLC Yellow Taxi — Schema Profile (2024-01)")
    lines.append("")
    lines.append("Generated locally by `scripts/profile_tlc.py` (profiling only; no ingestion).")
    lines.append("")
    lines.append("## Source")
    lines.append("")
    lines.append(f"- Source URL: {SOURCE_URL}")
    lines.append(f"- Local file: `data/raw/{input_path.name}`")
    lines.append(f"- File size (bytes): {input_path.stat().st_size}")
    lines.append(f"- SHA-256: `{sha256_of(input_path)}`")
    lines.append(f"- Rows (Parquet metadata): {meta.num_rows}")
    lines.append(f"- Rows (loaded): {len(df)}")
    lines.append(f"- Row groups: {meta.num_row_groups}")
    lines.append(f"- Created by: {meta.created_by}")
    lines.append("")

    lines.append("## Schema and nulls")
    lines.append("")
    lines.append("| # | Column | Arrow type | Pandas dtype | Nulls | Null % |")
    lines.append("|---:|---|---|---|---:|---:|")
    arrow_types = {field.name: str(field.type) for field in arrow_schema}
    for i, col in enumerate(df.columns, start=1):
        nulls = int(df[col].isna().sum())
        null_pct = (nulls / len(df) * 100) if len(df) else 0.0
        lines.append(
            f"| {i} | {col} | {arrow_types.get(col, 'n/a')} | {df[col].dtype} | {nulls} | {null_pct:.4f} |"
        )
    lines.append("")

    lines.append("## Sample rows (first 3)")
    lines.append("")
    lines.append("```csv")
    lines.append(df.head(3).to_csv(index=False).strip())
    lines.append("```")
    lines.append("")

    ts_cols = [c for c in df.columns if "datetime" in c.lower()]
    if ts_cols:
        lines.append("## Timestamp profile")
        lines.append("")
        lines.append("| Column | Parse failures | Min | Max |")
        lines.append("|---|---:|---|---|")
        parsed: dict[str, pd.Series] = {}
        for col in ts_cols:
            coerced = pd.to_datetime(df[col], errors="coerce")
            parsed[col] = coerced
            failures = int(coerced.isna().sum() - df[col].isna().sum())
            lines.append(
                f"| {col} | {failures} | {coerced.min()} | {coerced.max()} |"
            )
        lines.append("")

        pickup = next(
            (c for c in ts_cols if "pickup" in c.lower()), None
        )
        dropoff = next(
            (c for c in ts_cols if "dropoff" in c.lower()), None
        )
        if pickup and dropoff:
            duration = (parsed[dropoff] - parsed[pickup]).dt.total_seconds()
            lines.append("## Trip duration (dropoff - pickup, seconds)")
            lines.append("")
            lines.append(f"- Rows with dropoff <= pickup: {int((duration <= 0).sum())}")
            lines.append(f"- Rows with dropoff < pickup: {int((duration < 0).sum())}")
            for label, q in [("min", 0.0), ("p1", 0.01), ("p25", 0.25),
                             ("median", 0.5), ("p75", 0.75), ("p99", 0.99), ("max", 1.0)]:
                lines.append(f"- {label}: {fmt(duration.quantile(q))}")
            lines.append("")

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if numeric_cols:
        lines.append("## Numeric profile")
        lines.append("")
        lines.append(
            "| Column | Min | p1 | p25 | Median | p75 | p99 | Max | Mean | Zeros | Negatives |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for col in numeric_cols:
            s = pd.to_numeric(df[col], errors="coerce")
            lines.append(
                "| {col} | {mn} | {p1} | {p25} | {med} | {p75} | {p99} | {mx} | {mean} | {z} | {neg} |".format(
                    col=col,
                    mn=fmt(s.min()), p1=fmt(s.quantile(0.01)), p25=fmt(s.quantile(0.25)),
                    med=fmt(s.quantile(0.5)), p75=fmt(s.quantile(0.75)), p99=fmt(s.quantile(0.99)),
                    mx=fmt(s.max()), mean=fmt(s.mean()),
                    z=int((s == 0).sum()), neg=int((s < 0).sum()),
                )
            )
        lines.append("")

    zone_cols = [
        c for c in df.columns
        if c.upper().startswith("PU") or c.upper().startswith("DO")
    ]
    if zone_cols:
        lines.append("## Zone ID profile (PULocationID / DOLocationID)")
        lines.append("")
        lines.append("| Column | Min | Max | Distinct | Outside 1-265 | Nulls |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for col in zone_cols:
            s = pd.to_numeric(df[col], errors="coerce")
            outside = int(((s < 1) | (s > 265)).sum())
            lines.append(
                f"| {col} | {fmt(s.min())} | {fmt(s.max())} | {s.nunique(dropna=True)} | {outside} | {int(s.isna().sum())} |"
            )
        lines.append("")

    lines.append("## Notes for Bronze/Silver contract")
    lines.append("")
    lines.append("- Bronze: preserve all source columns exactly as-is, plus ingestion metadata.")
    lines.append("- Silver quality thresholds must be chosen from the distributions above, not guessed.")
    lines.append("- TLC rows have no trip ID; deterministic dedup identity must be defined in the contract.")
    lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


if __name__ == "__main__":
    out = main()
    print(f"Wrote {out}")
