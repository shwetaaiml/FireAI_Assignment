
from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path(__file__).parent
INPUT = BASE / "data" / "nyc_311_2023_sample.csv"
OUTPUT = BASE / "data" / "nyc_311_corrupted.csv"
LOG = BASE / "data" / "corruption_log.csv"

rng = np.random.default_rng(42)

df = pd.read_csv(INPUT, low_memory=False)

# Select separate rows for each corruption type
indices = rng.choice(
    df.index.to_numpy(),
    size=1200,
    replace=False
).reshape(12, 100)

corruption_log = []


def record(name, rows, description):
    corruption_log.append({
        "corruption_type": name,
        "affected_rows": len(rows),
        "description": description
    })


# 1. Missing complaint types
rows = indices[0]
df.loc[rows, "complaint_type"] = np.nan
record("missing_values", rows, "Complaint type set to missing")


# 2. Invalid status values
rows = indices[1]
df.loc[rows, "status"] = "UNKNOWN_STATUS"
record("invalid_category", rows, "Invalid status category")


# 3. Malformed dates
rows = indices[2]
df.loc[rows, "created_date"] = "NOT_A_DATE"
record("malformed_dates", rows, "Invalid date strings")


# 4. Future dates
rows = indices[3]
df.loc[rows, "created_date"] = "2035-01-01T12:00:00"
record("future_dates", rows, "Dates in the future")


# 5. Negative council district
rows = indices[4]
df.loc[rows, "council_district"] = -5
record("negative_values", rows, "Negative council district")


# 6. Invalid latitude
rows = indices[5]
df.loc[rows, "latitude"] = 120.0
record("latitude_out_of_range", rows, "Latitude outside valid range")


# 7. Invalid longitude
rows = indices[6]
df.loc[rows, "longitude"] = -200.0
record("longitude_out_of_range", rows, "Longitude outside valid range")


# 8. Malformed ZIP codes
rows = indices[7]
df.loc[rows, "incident_zip"] = 99999
record("invalid_zip", rows, "Invalid ZIP code")


# 9. Extra whitespace
rows = indices[8]
df.loc[rows, "agency"] = "   " + df.loc[rows, "agency"].fillna("UNKNOWN") + "   "
record("whitespace", rows, "Extra whitespace in agency")


# 10. Inconsistent capitalization
rows = indices[9]
df.loc[rows, "complaint_type"] = "noise - street/sidewalk"
record("case_inconsistency", rows, "Lowercase complaint category")


# 11. Closed date before created date
rows = indices[10]
df.loc[rows, "created_date"] = "2023-12-31T12:00:00"
df.loc[rows, "closed_date"] = "2023-01-01T12:00:00"
record("date_logic_error", rows, "Closed date before created date")


# 12. Duplicate records
rows = indices[11]
duplicates = df.loc[rows].copy()
df = pd.concat([df, duplicates], ignore_index=True)
record("duplicate_records", rows, "100 records duplicated")


# Save corrupted dataset separately
df.to_csv(OUTPUT, index=False)

# Save corruption ground-truth summary
pd.DataFrame(corruption_log).to_csv(LOG, index=False)

print("Corruption injection completed!")
print("Original rows: 50,000")
print("Corrupted dataset rows:", len(df))
print("Corruption types:", len(corruption_log))
print("\nCorruption summary:")
print(pd.DataFrame(corruption_log).to_string(index=False))
print("\nSaved dataset:", OUTPUT)
print("Saved log:", LOG)
