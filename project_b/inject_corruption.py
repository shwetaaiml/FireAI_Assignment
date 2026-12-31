
from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path(__file__).parent
DATA = BASE / "data"

INPUT = DATA / "nyc_311_2023_sample.csv"
OUTPUT = DATA / "nyc_311_corrupted.csv"
LOG = DATA / "corruption_log.csv"
TRUTH = DATA / "corruption_ground_truth.csv"
SCHEMA_TRUTH = DATA / "schema_ground_truth.csv"

SEED = 42
rng = np.random.default_rng(SEED)


def main():
    df = pd.read_csv(INPUT, low_memory=False)
    source_row_count = len(df)

    if source_row_count < 1200:
        raise ValueError("At least 1,200 source rows are required.")

    required_columns = [
        "agency_name", "council_district", "created_date",
        "closed_date", "latitude", "longitude", "unique_key",
        "agency", "complaint_type", "descriptor", "incident_zip",
        "borough", "status", "resolution_description"
    ]

    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    indices = rng.choice(
        df.index.to_numpy(), size=1000, replace=False
    ).reshape(10, 100)

    labels = []
    log = []
    schema_labels = []

    def record(kind, row_ids, description):
        row_ids = list(row_ids)
        for rid in row_ids:
            labels.append({
                "row_id": int(rid),
                "corruption_type": kind
            })
        log.append({
            "corruption_type": kind,
            "affected_rows": len(row_ids),
            "description": description
        })

    # 1. Renamed column
    df = df.rename(columns={"agency_name": "agency_name_renamed"})
    schema_labels.append({
        "corruption_type": "renamed_column",
        "expected_column": "agency_name",
        "observed_column": "agency_name_renamed"
    })

    # 2. Column type change
    rows = indices[0]
    df["council_district"] = df["council_district"].astype("object")
    df.loc[rows, "council_district"] = "DISTRICT_UNKNOWN"
    record("column_type_change", rows,
           "Numeric council_district changed to non-numeric strings")

    # 3. Date format switch
    parsed_all = pd.to_datetime(
        df["created_date"], errors="coerce", format="mixed"
    )
    valid_date_rows = parsed_all[parsed_all.notna()].index.to_numpy()

    if len(valid_date_rows) < 100:
        raise ValueError("Not enough valid dates for date format switch.")

    rows = rng.choice(valid_date_rows, size=100, replace=False)
    parsed = parsed_all.loc[rows]
    df["created_date"] = df["created_date"].astype("object")
    df.loc[rows, "created_date"] = parsed.dt.strftime("%m/%d/%Y %H:%M:%S")
    record("date_format_switch", rows,
           "created_date switched to MM/DD/YYYY format")

    # 4. Latitude and longitude swapped
    reserved = set(indices[:2].ravel()) | set(indices[3:].ravel())

    valid_candidates = df.index[
        df["latitude"].notna()
        & df["longitude"].notna()
        & df["latitude"].between(40, 42)
        & df["longitude"].between(-75, -73)
        & ~df.index.to_series().isin(reserved)
    ].to_numpy()

    if len(valid_candidates) < 100:
        raise ValueError("Not enough valid coordinate rows.")

    rows = valid_candidates[:100]
    old_lat = df.loc[rows, "latitude"].copy()
    old_lon = df.loc[rows, "longitude"].copy()

    df.loc[rows, "latitude"] = old_lon.to_numpy()
    df.loc[rows, "longitude"] = old_lat.to_numpy()

    lat_swap_rows = set(rows.tolist())
    record("latitude_longitude_swapped", rows,
           "Latitude and longitude values exchanged")

    # 5. Exact duplicates
    rows = indices[3]
    exact_copies = df.loc[rows].copy()
    exact_start = len(df)
    df = pd.concat([df, exact_copies], ignore_index=True)

    record("exact_duplicates",
           range(exact_start, exact_start + len(rows)),
           "100 exact duplicate rows appended")

    # 6. Near duplicates
    rows = indices[4]
    near = df.loc[rows].copy()

    near_dates = pd.to_datetime(
        near["created_date"], errors="coerce", format="mixed"
    )

    if near_dates.isna().any():
        raise ValueError(
            "Near-duplicate source rows contain invalid created_date values."
        )

    near["created_date"] = (
        near_dates + pd.Timedelta(minutes=1)
    ).dt.strftime("%Y-%m-%dT%H:%M:%S")

    near["descriptor"] = (
        near["descriptor"].fillna("").astype(str) + " "
    )

    near_start = len(df)
    df = pd.concat([df, near], ignore_index=True)

    record("near_duplicates",
           range(near_start, near_start + len(rows)),
           "100 near-duplicate rows appended with small changes")

    # 7. Agency-specific null spike
    rows = indices[5]
    target_agency = df.loc[rows[0], "agency"]

    used_rows = set(indices.flatten()) | lat_swap_rows

    agency_candidates = df.index[
        (df.index < source_row_count)
        & df["agency"].eq(target_agency)
        & df["complaint_type"].notna()
    ].to_numpy()

    candidates = np.setdiff1d(
        agency_candidates, np.array(sorted(used_rows))
    )

    rows = candidates[:100]

    if len(rows) < 100:
        raise ValueError(
            "Could not find 100 unused rows for agency null spike."
        )

    df.loc[rows, "complaint_type"] = np.nan
    agency_null_rows = set(rows.tolist())

    record("agency_null_spike", rows,
           f"complaint_type null spike for agency {target_agency}")

    # 8. Closed date before created date
    rows = indices[6]
    df["created_date"] = df["created_date"].astype("object")
    df["closed_date"] = df["closed_date"].astype("object")

    df.loc[rows, "created_date"] = "2023-12-31T12:00:00"
    df.loc[rows, "closed_date"] = "2023-01-01T12:00:00"

    record("closed_before_created", rows,
           "closed_date set earlier than created_date")

    # 9. ZIP and borough mismatch
    rows = indices[7]
    df.loc[rows, "borough"] = "STATEN ISLAND"
    df.loc[rows, "incident_zip"] = 10001

    record("zip_borough_mismatch", rows,
           "Manhattan ZIP paired with Staten Island borough")

    # 10. Complaint and descriptor mismatch
    rows = indices[8]
    df.loc[rows, "complaint_type"] = "Noise - Helicopter"
    df.loc[rows, "descriptor"] = "INJECTED_MISMATCH_DESCRIPTOR"

    record("complaint_descriptor_mismatch", rows,
           "Complaint type and descriptor deliberately mismatched")

    # 11. Resolution and status contradiction
    rows = indices[9]
    df.loc[rows, "status"] = "Open"
    df.loc[rows, "resolution_description"] = (
        "The complaint has been fully resolved and closed."
    )

    record("resolution_status_contradiction", rows,
           "Open status paired with resolved text")

    # 12. Synthetic PII patterns in free text
    used_rows = set(indices.flatten()) | lat_swap_rows | agency_null_rows

    pii_candidates = np.array([
        i for i in range(source_row_count) if i not in used_rows
    ])

    if len(pii_candidates) < 100:
        raise ValueError("Not enough unused rows for PII injection.")

    pii_rows = rng.choice(pii_candidates, size=100, replace=False)

    df.loc[pii_rows, "resolution_description"] = (
        df.loc[pii_rows, "resolution_description"].fillna("").astype(str)
        + " Contact test.user@example.com or 212-555-0100."
    )

    record("pii_in_free_text", pii_rows,
           "Synthetic email and phone patterns appended")

    truth_df = pd.DataFrame(labels)
    schema_df = pd.DataFrame(schema_labels)
    log_df = pd.DataFrame(log)

    truth_df.to_csv(TRUTH, index=False)
    schema_df.to_csv(SCHEMA_TRUTH, index=False)
    log_df.to_csv(LOG, index=False)
    df.to_csv(OUTPUT, index=False)

    print(f"Original rows: {source_row_count:,}")
    print(f"Corrupted rows: {len(df):,}")
    print(f"Row-level labels: {len(truth_df):,}")
    print(f"Unique labelled rows: {truth_df['row_id'].nunique():,}")
    print(f"Schema-level labels: {len(schema_df)}")
    print("\n--- CORRUPTION SUMMARY ---")
    print(log_df.to_string(index=False))
    print(f"\nSaved corrupted dataset: {OUTPUT}")


if __name__ == "__main__":
    main()
