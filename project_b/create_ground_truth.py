from pathlib import Path
import pandas as pd

DATA = Path(__file__).parent / "data"
TRUTH = DATA / "corruption_ground_truth.csv"
SCHEMA_TRUTH = DATA / "schema_ground_truth.csv"

EXPECTED_ROW_TYPES = {
    "column_type_change", "date_format_switch",
    "latitude_longitude_swapped", "exact_duplicates",
    "near_duplicates", "agency_null_spike",
    "closed_before_created", "zip_borough_mismatch",
    "complaint_descriptor_mismatch", "resolution_status_contradiction",
    "pii_in_free_text",
}

def main():
    if not TRUTH.exists() or not SCHEMA_TRUTH.exists():
        raise FileNotFoundError("Run project_b/inject_corruption.py first.")
    truth = pd.read_csv(TRUTH)
    schema = pd.read_csv(SCHEMA_TRUTH)
    found = set(truth["corruption_type"].unique())
    missing = EXPECTED_ROW_TYPES - found
    if missing:
        raise ValueError(f"Missing row-level corruption labels: {sorted(missing)}")
    counts = truth["corruption_type"].value_counts()
    print("Ground-truth validation passed.")
    print("Row-level labels:", len(truth))
    print("Unique row IDs:", truth["row_id"].nunique())
    print("Schema-level issues:", len(schema))
    print(counts.to_string())

if __name__ == "__main__":
    main()
