# TLC Yellow Taxi — Schema Profile (2024-01)

Generated locally by `scripts/profile_tlc.py` (profiling only; no ingestion).

## Source

- Source URL: https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
- Local file: `data/raw/yellow_tripdata_2024-01.parquet`
- File size (bytes): 49961641
- SHA-256: `c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510`
- Rows (Parquet metadata): 2964624
- Rows (loaded): 2964624
- Row groups: 3
- Created by: parquet-cpp-arrow version 14.0.2

## Schema and nulls

| # | Column | Arrow type | Pandas dtype | Nulls | Null % |
|---:|---|---|---|---:|---:|
| 1 | VendorID | int32 | int32 | 0 | 0.0000 |
| 2 | tpep_pickup_datetime | timestamp[us] | datetime64[us] | 0 | 0.0000 |
| 3 | tpep_dropoff_datetime | timestamp[us] | datetime64[us] | 0 | 0.0000 |
| 4 | passenger_count | int64 | float64 | 140162 | 4.7278 |
| 5 | trip_distance | double | float64 | 0 | 0.0000 |
| 6 | RatecodeID | int64 | float64 | 140162 | 4.7278 |
| 7 | store_and_fwd_flag | large_string | str | 140162 | 4.7278 |
| 8 | PULocationID | int32 | int32 | 0 | 0.0000 |
| 9 | DOLocationID | int32 | int32 | 0 | 0.0000 |
| 10 | payment_type | int64 | int64 | 0 | 0.0000 |
| 11 | fare_amount | double | float64 | 0 | 0.0000 |
| 12 | extra | double | float64 | 0 | 0.0000 |
| 13 | mta_tax | double | float64 | 0 | 0.0000 |
| 14 | tip_amount | double | float64 | 0 | 0.0000 |
| 15 | tolls_amount | double | float64 | 0 | 0.0000 |
| 16 | improvement_surcharge | double | float64 | 0 | 0.0000 |
| 17 | total_amount | double | float64 | 0 | 0.0000 |
| 18 | congestion_surcharge | double | float64 | 140162 | 4.7278 |
| 19 | Airport_fee | double | float64 | 140162 | 4.7278 |

## Sample rows (first 3)

```csv
VendorID,tpep_pickup_datetime,tpep_dropoff_datetime,passenger_count,trip_distance,RatecodeID,store_and_fwd_flag,PULocationID,DOLocationID,payment_type,fare_amount,extra,mta_tax,tip_amount,tolls_amount,improvement_surcharge,total_amount,congestion_surcharge,Airport_fee
2,2024-01-01 00:57:55,2024-01-01 01:17:43,1.0,1.72,1.0,N,186,79,2,17.7,1.0,0.5,0.0,0.0,1.0,22.7,2.5,0.0
1,2024-01-01 00:03:00,2024-01-01 00:09:36,1.0,1.8,1.0,N,140,236,1,10.0,3.5,0.5,3.75,0.0,1.0,18.75,2.5,0.0
1,2024-01-01 00:17:06,2024-01-01 00:35:01,1.0,4.7,1.0,N,236,79,1,23.3,3.5,0.5,3.0,0.0,1.0,31.3,2.5,0.0
```

## Timestamp profile

| Column | Parse failures | Min | Max |
|---|---:|---|---|
| tpep_pickup_datetime | 0 | 2002-12-31 22:59:39 | 2024-02-01 00:01:15 |
| tpep_dropoff_datetime | 0 | 2002-12-31 23:05:41 | 2024-02-02 13:56:52 |

## Trip duration (dropoff - pickup, seconds)

- Rows with dropoff <= pickup: 870
- Rows with dropoff < pickup: 56
- min: -814.0000
- p1: 36.0000
- p25: 429.0000
- median: 698.0000
- p75: 1121.0000
- p99: 3627.0000
- max: 567324.0000

## Numeric profile

| Column | Min | p1 | p25 | Median | p75 | p99 | Max | Mean | Zeros | Negatives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| VendorID | 1.0000 | 1.0000 | 2.0000 | 2.0000 | 2.0000 | 2.0000 | 6.0000 | 1.7542 | 0 | 0 |
| passenger_count | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 5.0000 | 9.0000 | 1.3393 | 31465 | 0 |
| trip_distance | 0.0000 | 0.0000 | 1.0000 | 1.6800 | 3.1100 | 20.0000 | 312722.3000 | 3.6522 | 60371 | 0 |
| RatecodeID | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 99.0000 | 99.0000 | 2.0694 | 0 | 0 |
| PULocationID | 1.0000 | 24.0000 | 132.0000 | 162.0000 | 234.0000 | 263.0000 | 265.0000 | 166.0179 | 0 | 0 |
| DOLocationID | 1.0000 | 10.0000 | 114.0000 | 162.0000 | 234.0000 | 263.0000 | 265.0000 | 165.1167 | 0 | 0 |
| payment_type | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 4.0000 | 4.0000 | 1.1613 | 140162 | 0 |
| fare_amount | -899.0000 | -5.1000 | 8.6000 | 12.8000 | 20.5000 | 75.8000 | 5000.0000 | 18.1751 | 893 | 37448 |
| extra | -7.5000 | 0.0000 | 0.0000 | 1.0000 | 2.5000 | 7.5000 | 14.2500 | 1.4516 | 1290548 | 17548 |
| mta_tax | -0.5000 | -0.5000 | 0.5000 | 0.5000 | 0.5000 | 0.5000 | 4.0000 | 0.4834 | 29707 | 34434 |
| tip_amount | -80.0000 | 0.0000 | 1.0000 | 2.7000 | 4.1200 | 17.3400 | 428.0000 | 3.3359 | 710292 | 102 |
| tolls_amount | -80.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 6.9400 | 115.9200 | 0.5270 | 2753809 | 2035 |
| improvement_surcharge | -1.0000 | -1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9756 | 838 | 35502 |
| total_amount | -900.0000 | -9.5000 | 15.3800 | 20.1000 | 28.5600 | 103.3600 | 5000.0000 | 26.8015 | 416 | 35504 |
| congestion_surcharge | -2.5000 | -2.5000 | 2.5000 | 2.5000 | 2.5000 | 2.5000 | 2.5000 | 2.2561 | 217877 | 28825 |
| Airport_fee | -1.7500 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.7500 | 1.7500 | 0.1412 | 2586789 | 4921 |

## Zone ID profile (PULocationID / DOLocationID)

| Column | Min | Max | Distinct | Outside 1-265 | Nulls |
|---|---:|---:|---:|---:|---:|
| PULocationID | 1.0000 | 265.0000 | 260 | 0 | 0 |
| DOLocationID | 1.0000 | 265.0000 | 261 | 0 | 0 |

## Notes for Bronze/Silver contract

- Bronze: preserve all source columns exactly as-is, plus ingestion metadata.
- Silver quality thresholds must be chosen from the distributions above, not guessed.
- TLC rows have no trip ID; deterministic dedup identity must be defined in the contract.
