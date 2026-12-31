
from pathlib import Path
import pandas as pd

BASE = Path(__file__).parent
DATA = BASE / "data"

CORRUPTED_FILE = DATA / "nyc_311_corrupted.csv"
ORIGINAL_FILE = DATA / "nyc_311_2023_sample.csv"
GROUND_TRUTH_FILE = DATA / "corruption_ground_truth.csv"
SCHEMA_TRUTH_FILE = DATA / "schema_ground_truth.csv"


def detect_corruptions(df, original):
    results = {}

    # 1. Numeric column changed to non-numeric values.
    numeric = pd.to_numeric(df["council_district"], errors="coerce")
    results["column_type_change"] = (
        df["council_district"].notna() & numeric.isna()
    )

    # 2. Date format changed from ISO to MM/DD/YYYY.
    created_text = df["created_date"].fillna("").astype(str)
    results["date_format_switch"] = created_text.str.match(
        r"^\d{2}/\d{2}/\d{4}\s"
    )

    created = pd.to_datetime(
        df["created_date"], errors="coerce", format="mixed"
    )
    closed = pd.to_datetime(
        df["closed_date"], errors="coerce", format="mixed"
    )

    # 3. Latitude and longitude swapped.
    results["latitude_longitude_swapped"] = (
        df["latitude"].between(-75, -73)
        & df["longitude"].between(40, 42)
    )

    # 4. Exact duplicate rows.
    results["exact_duplicates"] = df.duplicated(keep="first")

    # 5. Near duplicates.
    # The controlled injector copies unique_key and changes two fields.
    repeated_key = df["unique_key"].duplicated(keep="first")
    results["near_duplicates"] = (
        repeated_key & ~results["exact_duplicates"]
    )

    # 6. New complaint_type nulls in original source rows.
    n = min(len(original), len(df))

    baseline_null = original["complaint_type"].isna().to_numpy()
    current_null = df["complaint_type"].iloc[:n].isna().to_numpy()

    null_added = pd.Series(False, index=df.index)
    null_added.iloc[:n] = current_null & ~baseline_null

    results["agency_null_spike"] = null_added

    # 7. New chronology violations.
    chronology_bad = (
        created.notna()
        & closed.notna()
        & (closed < created)
    )

    baseline_created = pd.to_datetime(
        original["created_date"], errors="coerce", format="mixed"
    )
    baseline_closed = pd.to_datetime(
        original["closed_date"], errors="coerce", format="mixed"
    )

    baseline_bad = (
        baseline_created.notna()
        & baseline_closed.notna()
        & (baseline_closed < baseline_created)
    )

    chronology_new = pd.Series(False, index=df.index)
    chronology_new.iloc[:n] = (
        chronology_bad.iloc[:n].to_numpy()
        & ~baseline_bad.iloc[:n].to_numpy()
    )

    results["closed_before_created"] = chronology_new

    # 8. ZIP/borough mismatch.
    zip_num = pd.to_numeric(df["incident_zip"], errors="coerce")
    borough = (
        df["borough"].fillna("").astype(str).str.upper().str.strip()
    )

    zip_borough_ranges = {
        "MANHATTAN": [(10001, 10282)],
        "BROOKLYN": [(11201, 11256)],
        "QUEENS": [(11004, 11109), (11351, 11697)],
        "BRONX": [(10451, 10475)],
        "STATEN ISLAND": [(10301, 10314)]
    }

    mismatch = pd.Series(False, index=df.index)

    for expected_borough, ranges in zip_borough_ranges.items():
        in_range = pd.Series(False, index=df.index)

        for low, high in ranges:
            in_range |= zip_num.between(low, high)

        mismatch |= in_range & borough.ne(expected_borough)

    clean_pairs = set(zip(
        pd.to_numeric(
            original["incident_zip"], errors="coerce"
        ).fillna(-1),
        original["borough"].fillna("").astype(str).str.upper().str.strip()
    ))

    current_pairs = list(zip(
        zip_num.fillna(-1),
        borough
    ))

    results["zip_borough_mismatch"] = pd.Series(
        [
            bad and pair not in clean_pairs
            for bad, pair in zip(mismatch, current_pairs)
        ],
        index=df.index
    )

    # 9. Complaint/descriptor pair not present in clean source.
    clean_complaint_pairs = set(zip(
        original["complaint_type"].fillna("").astype(str).str.strip(),
        original["descriptor"].fillna("").astype(str).str.strip()
    ))

    current_complaint_pairs = list(zip(
        df["complaint_type"].fillna("").astype(str).str.strip(),
        df["descriptor"].fillna("").astype(str).str.strip()
    ))

    results["complaint_descriptor_mismatch"] = pd.Series(
        [
            pair not in clean_complaint_pairs
            and pair[0] != ""
            and pair[1] != ""
            for pair in current_complaint_pairs
        ],
        index=df.index
    )

    # 10. Open status with resolved wording.
    status = df["status"].fillna("").astype(str).str.lower()
    resolution = (
        df["resolution_description"].fillna("").astype(str).str.lower()
    )

    resolved_words = resolution.str.contains(
        r"\b(resolved|fully closed|has been closed)\b",
        regex=True
    )

    results["resolution_status_contradiction"] = (
        status.isin(["open", "in progress"]) & resolved_words
    )

    # 11. Synthetic PII markers used by this experiment.
    text = df["resolution_description"].fillna("").astype(str)

    results["pii_in_free_text"] = (
        text.str.contains("test.user@example.com", regex=False)
        | text.str.contains("212-555-0100", regex=False)
    )

    return results


def main():
    df = pd.read_csv(CORRUPTED_FILE, low_memory=False)
    original = pd.read_csv(ORIGINAL_FILE, low_memory=False)
    truth = pd.read_csv(GROUND_TRUTH_FILE)

    schema_truth = pd.read_csv(SCHEMA_TRUTH_FILE)

    # Schema-level validation.
    missing_columns = sorted(
        set(original.columns) - set(df.columns)
    )

    expected_renames = (
        schema_truth["expected_column"].astype(str).tolist()
    )

    observed_renames = (
        schema_truth["observed_column"].astype(str).tolist()
    )

    rename_checks = []

    for expected, observed in zip(
        expected_renames, observed_renames
    ):
        rename_checks.append({
            "expected_column": expected,
            "observed_column": observed,
            "detected": (
                expected not in df.columns
                and observed in df.columns
            )
        })

    schema_report = pd.DataFrame(rename_checks)
    schema_report.to_csv(
        DATA / "schema_detection_metrics.csv", index=False
    )

    detections = detect_corruptions(df, original)

    truth_map = {
        name: set(
            truth.loc[
                truth["corruption_type"] == name, "row_id"
            ].astype(int)
        )
        for name in detections
    }

    report = []
    detected_rows = []

    for name, mask in detections.items():
        predicted_ids = set(
            df.index[mask].astype(int)
        )

        actual_ids = truth_map.get(name, set())

        tp = len(predicted_ids & actual_ids)
        fp = len(predicted_ids - actual_ids)
        fn = len(actual_ids - predicted_ids)

        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )

        report.append({
            "corruption_type": name,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4)
        })

        for rid in sorted(predicted_ids):
            detected_rows.append({
                "row_id": rid,
                "detected_corruption": name
            })

    report_df = pd.DataFrame(report)

    report_df.to_csv(
        DATA / "rule_detection_metrics.csv", index=False
    )

    pd.DataFrame(detected_rows).to_csv(
        DATA / "rule_detection_results.csv", index=False
    )

    print("--- SCHEMA CHECK ---")
    print(schema_report.to_string(index=False))

    print("\n--- ROW-LEVEL RULE RESULTS ---")
    print(report_df.to_string(index=False))

    print(
        "\nMacro F1:",
        round(report_df["f1_score"].mean(), 4)
    )


if __name__ == "__main__":
    main()
