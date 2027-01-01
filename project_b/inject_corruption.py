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
    if len(df) < 1200:
        raise ValueError("At least 1,200 source rows are required.")

    # Reserve disjoint source rows for row-level corruptions.
    indices = rng.choice(df.index.to_numpy(), size=1000, replace=False).reshape(10, 100)
    labels = []
    log = []
    schema_labels = []

    def record(kind, row_ids, description):
        for rid in row_ids:
            labels.append({"row_id": int(rid), "corruption_type": kind})
        log.append({"corruption_type": kind, "affected_rows": len(row_ids),
                    "description": description})

    # 1. Renamed column (batch/schema-level issue).
    df.rename(columns={"agency_name": "agency_name_renamed"}, inplace=True)
    schema_labels.append({"corruption_type": "renamed_column",
                          "expected_column": "agency_name",
                          "observed_column": "agency_name_renamed"})

    # 2. Column type change (numeric field contains non-numeric strings).
    rows = indices[0]
    df["council_district"] = df["council_district"].astype("object")
    df.loc[rows, "council_district"] = "DISTRICT_UNKNOWN"
    record("column_type_change", rows, "council_district changed from numeric to non-numeric strings")

    # 3. Date format switch partway through the batch.
    rows = indices[1]
    parsed = pd.to_datetime(df.loc[rows, "created_date"], errors="coerce", format="mixed")
    df.loc[rows, "created_date"] = parsed.dt.strftime("%m/%d/%Y %H:%M:%S")
    record("date_format_switch", rows, "created_date switched from ISO to MM/DD/YYYY")

    # 4. Latitude and longitude swapped.
    reserved_for_other_types = set(
        np.concatenate([indices[:2].ravel(), indices[3:].ravel()]).tolist()
    )
    valid_coordinate_candidates = df.index[
        df["latitude"].notna() & df["longitude"].notna()
        & df["latitude"].between(40, 42) & df["longitude"].between(-75, -73)
        & ~df.index.to_series().isin(reserved_for_other_types)
    ].to_numpy()
    rows = valid_coordinate_candidates[:100]
    lat_swap_rows = set(rows.tolist())
    old_lat = df.loc[rows, "latitude"].copy()
    df.loc[rows, "latitude"] = df.loc[rows, "longitude"].to_numpy()
    df.loc[rows, "longitude"] = old_lat.to_numpy()
    record("latitude_longitude_swapped", rows, "Latitude and longitude values exchanged")

    # 5. Exact duplicates: append copies of 100 original rows.
    rows = indices[3]
    exact_copies = df.loc[rows].copy()
    exact_start = len(df)
    df = pd.concat([df, exact_copies], ignore_index=True)
    record("exact_duplicates", range(exact_start, exact_start + len(rows)),
           "100 exact duplicate rows appended")

    # 6. Near-duplicates: append copies with a small timestamp/text change.
    rows = indices[4]
    near = df.loc[rows].copy()
    near_start = len(df)
    near["created_date"] = pd.to_datetime(
        near["created_date"], errors="coerce", format="mixed"
    ).add(pd.Timedelta(minutes=1)).dt.strftime("%Y-%m-%dT%H:%M:%S")
    near["descriptor"] = near["descriptor"].fillna("").astype(str) + " "
    df = pd.concat([df, near], ignore_index=True)
    record("near_duplicates", range(near_start, near_start + len(rows)),
           "100 near-duplicate rows appended with small timestamp/text changes")

    # 7. Null spike in one agency's records.
    rows = indices[5]
    target_agency = df.loc[rows[0], "agency"]
    used_rows = set(indices.flatten().tolist()) | lat_swap_rows
    agency_candidates = df.index[
        df["agency"].eq(target_agency) & df["complaint_type"].notna()
    ].to_numpy()
    candidates = np.setdiff1d(agency_candidates, np.array(sorted(used_rows)))
    rows = candidates[:100]
    agency_null_rows = set(rows.tolist())
    if len(rows) < 100:
        raise ValueError("Could not find 100 unused non-null complaint rows for the selected agency.")
    df.loc[rows, "complaint_type"] = np.nan
    record("complaint_type_null_spike", rows, f"complaint_type null spike for agency {target_agency}")

    # 8. Closed date earlier than created date.
    rows = indices[6]
    df.loc[rows, "created_date"] = "2023-12-31T12:00:00"
    df.loc[rows, "closed_date"] = "2023-01-01T12:00:00"
    record("closed_before_created", rows, "closed_date set earlier than created_date")

    # 9. ZIP code inconsistent with borough (use a known Manhattan ZIP).
    rows = indices[7]
    df.loc[rows, "borough"] = "STATEN ISLAND"
    df.loc[rows, "incident_zip"] = 10001
    record("zip_borough_mismatch", rows, "Manhattan ZIP 10001 paired with Staten Island borough")

    # 10. Complaint type inconsistent with descriptor.
    rows = indices[8]
    df.loc[rows, "complaint_type"] = "Noise - Helicopter"
    df.loc[rows, "descriptor"] = "INJECTED_MISMATCH_DESCRIPTOR"
    record("complaint_descriptor_mismatch", rows, "Complaint type and descriptor deliberately mismatched")

    # 11. Resolution description contradicting status.
    rows = indices[9]
    df.loc[rows, "status"] = "Open"
    df.loc[rows, "resolution_description"] = "The complaint has been fully resolved and closed."
    record("resolution_status_contradiction", rows, "Open status paired with resolved/closed text")

    # 12. PII in free-text field (synthetic values, not real personal data).
    used_rows = set(indices.flatten().tolist()) | lat_swap_rows | agency_null_rows
    pii_candidates = np.array([i for i in range(50000) if i not in used_rows])
    pii_rows = rng.choice(pii_candidates, size=100, replace=False)
    df.loc[pii_rows, "resolution_description"] = (
        df.loc[pii_rows, "resolution_description"].fillna("").astype(str)
        + " Contact test.user@example.com or 212-555-0100."
    )
    record("pii_in_free_text", pii_rows, "Synthetic email and phone patterns appended")

    # Save stable row-level labels. Schema rename is separately recorded.
    pd.DataFrame(labels).to_csv(TRUTH, index=False)
    pd.DataFrame(schema_labels).to_csv(SCHEMA_TRUTH, index=False)
    pd.DataFrame(log).to_csv(LOG, index=False)
    df.to_csv(OUTPUT, index=False)

    print(f"Original rows: {len(pd.read_csv(INPUT, low_memory=False)):,}")
    print(f"Corrupted rows: {len(df):,}")
    print(f"Row-level corruption labels: {len(labels):,}")
    print("Schema-level corruption labels: 1")
    print(pd.DataFrame(log).to_string(index=False))
    print(f"Saved: {OUTPUT}")

if __name__ == "__main__":
    main()
