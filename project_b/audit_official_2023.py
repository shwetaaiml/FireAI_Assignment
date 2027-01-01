
from pathlib import Path
import pandas as pd

BASE = Path(__file__).parent
DATA_FILE = BASE / "data" / "nyc_311_2023_official.csv"
OUTPUT_FILE = BASE / "data" / "official_2023_quality_report.csv"

CHUNK_SIZE = 100_000

total_rows = 0
missing_counts = {}
invalid_created_dates = 0
invalid_closed_dates = 0
closed_before_created = 0
invalid_latitude = 0
invalid_longitude = 0
invalid_zip = 0
exact_duplicate_rows = 0

seen_keys = set()
duplicate_keys = 0
monthly_counts = {}
borough_counts = {}
complaint_counts = {}

print("Starting official NYC 311 data quality audit...")

for chunk in pd.read_csv(DATA_FILE, chunksize=CHUNK_SIZE, low_memory=False):
    total_rows += len(chunk)

    for col in chunk.columns:
        missing_counts[col] = missing_counts.get(col, 0) + int(chunk[col].isna().sum())

    keys = chunk["unique_key"].dropna().astype(str)
    duplicate_keys += int(keys.duplicated().sum())
    duplicate_keys += sum(key in seen_keys for key in keys)
    seen_keys.update(keys)

    created = pd.to_datetime(chunk["created_date"], errors="coerce")
    closed = pd.to_datetime(chunk["closed_date"], errors="coerce")

    invalid_created_dates += int(created.isna().sum())
    invalid_closed_dates += int(
        (chunk["closed_date"].notna() & closed.isna()).sum()
    )
    closed_before_created += int(
        (closed.notna() & created.notna() & (closed < created)).sum()
    )

    lat = pd.to_numeric(chunk["latitude"], errors="coerce")
    lon = pd.to_numeric(chunk["longitude"], errors="coerce")

    invalid_latitude += int((lat.notna() & ~lat.between(40, 42)).sum())
    invalid_longitude += int((lon.notna() & ~lon.between(-75, -73)).sum())

    zip_values = chunk["incident_zip"].dropna().astype(str).str.strip()
    invalid_zip += int((~zip_values.str.fullmatch(r"\d{5}")).sum())

    exact_duplicate_rows += int(chunk.duplicated().sum())

    months = created.dt.month.value_counts()
    for month, count in months.items():
        monthly_counts[int(month)] = monthly_counts.get(int(month), 0) + int(count)

    for value, count in chunk["borough"].value_counts(dropna=False).items():
        borough_counts[str(value)] = borough_counts.get(str(value), 0) + int(count)

    for value, count in chunk["complaint_type"].value_counts().items():
        complaint_counts[str(value)] = complaint_counts.get(str(value), 0) + int(count)

    print(f"Processed {total_rows:,} rows...")

report = []

for col, count in missing_counts.items():
    report.append({
        "check": "missing_values",
        "field": col,
        "count": count,
        "percentage": round(count / total_rows * 100, 4)
    })

summary = [
    ("total_rows", "all", total_rows),
    ("duplicate_unique_keys", "unique_key", duplicate_keys),
    ("exact_duplicate_rows_within_chunks", "all_columns", exact_duplicate_rows),
    ("invalid_created_dates", "created_date", invalid_created_dates),
    ("invalid_closed_dates", "closed_date", invalid_closed_dates),
    ("closed_before_created", "date_order", closed_before_created),
    ("latitude_outside_NYC_range", "latitude", invalid_latitude),
    ("longitude_outside_NYC_range", "longitude", invalid_longitude),
    ("invalid_5_digit_zip_format", "incident_zip", invalid_zip),
]

for check, field, count in summary:
    report.append({
        "check": check,
        "field": field,
        "count": count,
        "percentage": round(count / total_rows * 100, 4)
    })

for month, count in sorted(monthly_counts.items()):
    report.append({
        "check": "monthly_record_count",
        "field": str(month),
        "count": count,
        "percentage": round(count / total_rows * 100, 4)
    })

for borough, count in borough_counts.items():
    report.append({
        "check": "borough_distribution",
        "field": borough,
        "count": count,
        "percentage": round(count / total_rows * 100, 4)
    })

for complaint, count in sorted(
    complaint_counts.items(), key=lambda item: item[1], reverse=True
)[:30]:
    report.append({
        "check": "top_complaint_types",
        "field": complaint,
        "count": count,
        "percentage": round(count / total_rows * 100, 4)
    })

pd.DataFrame(report).to_csv(OUTPUT_FILE, index=False)

print("\nAUDIT COMPLETED")
print("Total rows:", f"{total_rows:,}")
print("Duplicate unique keys:", duplicate_keys)
print("Invalid created dates:", invalid_created_dates)
print("Invalid closed dates:", invalid_closed_dates)
print("Closed before created:", closed_before_created)
print("Report saved:", OUTPUT_FILE)
