
from pathlib import Path
import pandas as pd

DATA = Path(__file__).parent / "data"

TRUTH = DATA / "corruption_ground_truth.csv"
SCHEMA_TRUTH = DATA / "schema_ground_truth.csv"
CORRUPTED = DATA / "nyc_311_corrupted.csv"

EXPECTED_ROW_TYPES = {
    "column_type_change",
    "date_format_switch",
    "latitude_longitude_swapped",
    "exact_duplicates",
    "near_duplicates",
    "complaint_type_null_spike",
    "closed_before_created",
    "zip_borough_mismatch",
    "complaint_descriptor_mismatch",
    "resolution_status_contradiction",
    "pii_in_free_text",
}

EXPECTED_SCHEMA_COLUMNS = {
    "expected_column",
    "observed_column",
    "corruption_type",
}


def main():
    for file in [TRUTH, SCHEMA_TRUTH, CORRUPTED]:
        if not file.exists():
            raise FileNotFoundError(f"Required file missing: {file}")

    truth = pd.read_csv(TRUTH)
    schema = pd.read_csv(SCHEMA_TRUTH)

    corrupted_columns = pd.read_csv(CORRUPTED, nrows=0).columns

    required_truth_columns = {"row_id", "corruption_type"}

    if not required_truth_columns.issubset(truth.columns):
        raise ValueError("Ground truth is missing required columns.")

    if not EXPECTED_SCHEMA_COLUMNS.issubset(schema.columns):
        raise ValueError("Schema ground truth is missing required columns.")

    if truth.isna().any().any():
        raise ValueError("Ground truth contains missing values.")

    truth["row_id"] = pd.to_numeric(
        truth["row_id"], errors="raise"
    ).astype(int)

    if truth["row_id"].duplicated().any():
        raise ValueError("Duplicate row IDs found.")

    missing = EXPECTED_ROW_TYPES - set(truth["corruption_type"])
    extra = set(truth["corruption_type"]) - EXPECTED_ROW_TYPES

    if missing or extra:
        raise ValueError(
            f"Unexpected corruption types. Missing: {missing}, Extra: {extra}"
        )

    counts = truth["corruption_type"].value_counts()

    if not (counts == 100).all():
        raise ValueError("Each corruption type must have exactly 100 labels.")

    corrupted_rows = sum(
        1 for _ in pd.read_csv(CORRUPTED, usecols=["unique_key"],
                               chunksize=100000)
        for _ in []
    )

    # Read the row count without loading the full dataset into memory.
    corrupted_rows = 0
    for chunk in pd.read_csv(
        CORRUPTED, usecols=["unique_key"], chunksize=100000
    ):
        corrupted_rows += len(chunk)

    if (truth["row_id"] < 0).any() or (truth["row_id"] >= corrupted_rows).any():
        raise ValueError("Ground-truth row ID outside corrupted dataset range.")

    if len(schema) != 1:
        raise ValueError("Expected exactly one schema-level issue.")

    for _, row in schema.iterrows():
        if row["observed_column"] not in corrupted_columns:
            raise ValueError("Renamed column not found in corrupted dataset.")

        if row["expected_column"] in corrupted_columns:
            raise ValueError("Original column unexpectedly still exists.")

    print("STRONG GROUND-TRUTH VALIDATION PASSED")
    print("Corrupted dataset rows:", f"{corrupted_rows:,}")
    print("Row-level labels:", len(truth))
    print("Unique row IDs:", truth["row_id"].nunique())
    print("Corruption types:", len(counts))
    print("Schema-level issues:", len(schema))
    print("\nLabels per corruption type:")
    print(counts.to_string())


if __name__ == "__main__":
    main()
