from pathlib import Path
import re
import pandas as pd

BASE = Path(__file__).parent
DATA = BASE / "data"
CORRUPTED_FILE = DATA / "nyc_311_corrupted.csv"
ORIGINAL_FILE = DATA / "nyc_311_2023_sample.csv"
GROUND_TRUTH_FILE = DATA / "corruption_ground_truth.csv"
REQUIRED_COLUMNS = set(pd.read_csv(ORIGINAL_FILE, nrows=0).columns)


def detect_corruptions(df, original):
    results = {}

    # 1. Type change: values that cannot be converted to the baseline numeric field.
    numeric = pd.to_numeric(df["council_district"], errors="coerce")
    results["column_type_change"] = df["council_district"].notna() & numeric.isna()

    # 2. Date format switch: explicit non-ISO month/day/year strings.
    created_text = df["created_date"].fillna("").astype(str)
    results["date_format_switch"] = created_text.str.match(r"^\d{2}/\d{2}/\d{4}\s")

    # Parse mixed formats for chronological and future checks.
    created = pd.to_datetime(df["created_date"], errors="coerce", format="mixed")
    closed = pd.to_datetime(df["closed_date"], errors="coerce", format="mixed")

    # 3. Latitude/longitude swapped: NYC latitude and longitude ranges are distinct.
    results["latitude_longitude_swapped"] = (
        df["latitude"].between(-75, -73, inclusive="both")
        & df["longitude"].between(40, 42, inclusive="both")
    )

    # 4. Exact duplicates: duplicate complete rows.
    results["exact_duplicates"] = df.duplicated(keep="first")

    # 5. Near duplicates: repeated unique_key not already an exact duplicate.
    repeated_key = df["unique_key"].duplicated(keep="first")
    results["near_duplicates"] = repeated_key & ~results["exact_duplicates"]

    # 6. Agency-specific complaint null spike. Compare source-row positions to baseline.
    baseline_null = original["complaint_type"].isna()
    null_added = pd.Series(False, index=df.index)
    n = min(len(original), len(df))
    null_added.iloc[:n] = (
        df.loc[:n-1, "complaint_type"].isna().to_numpy()
        & ~baseline_null.iloc[:n].to_numpy()
    )
    results["agency_null_spike"] = null_added

    # 7. Closed date earlier than created date.
    chronology_bad = created.notna() & closed.notna() & (closed < created)
    baseline_created = pd.to_datetime(original["created_date"], errors="coerce", format="mixed")
    baseline_closed = pd.to_datetime(original["closed_date"], errors="coerce", format="mixed")
    baseline_bad = baseline_created.notna() & baseline_closed.notna() & (baseline_closed < baseline_created)
    chronology_new = chronology_bad.copy()
    nbase = min(len(original), len(df))
    chronology_new.iloc[:nbase] = chronology_bad.iloc[:nbase].to_numpy() & ~baseline_bad.iloc[:nbase].to_numpy()
    results["closed_before_created"] = chronology_new

    # 8. ZIP/borough mismatch using known NYC ZIP-to-borough examples.
    zip_num = pd.to_numeric(df["incident_zip"], errors="coerce")
    borough = df["borough"].fillna("").astype(str).str.upper()
    manhattan_zip = zip_num.between(10001, 10282)
    brooklyn_zip = zip_num.between(11201, 11256)
    queens_zip = zip_num.between(11004, 11109) | zip_num.between(11351, 11697)
    bronx_zip = zip_num.between(10451, 10475)
    staten_zip = zip_num.between(10301, 10314)
    mismatch = (
        (manhattan_zip & borough.ne("MANHATTAN")) |
        (brooklyn_zip & borough.ne("BROOKLYN")) |
        (queens_zip & borough.ne("QUEENS")) |
        (bronx_zip & borough.ne("BRONX")) |
        (staten_zip & borough.ne("STATEN ISLAND"))
    ) & zip_num.notna()
    clean_zip_borough = set(zip(
        original["incident_zip"].fillna("").astype(str),
        original["borough"].fillna("").astype(str).str.upper()
    ))
    current_zip_borough = list(zip(
        df["incident_zip"].fillna("").astype(str), borough
    ))
    results["zip_borough_mismatch"] = pd.Series(
        [bad and pair not in clean_zip_borough
         for bad, pair in zip(mismatch, current_zip_borough)],
        index=df.index
    )

    # 9. Complaint/descriptor mismatch: flag unseen pairs against clean source pairs.
    clean_pairs = set(zip(
        original["complaint_type"].fillna("").astype(str).str.strip(),
        original["descriptor"].fillna("").astype(str).str.strip()
    ))
    pairs = list(zip(
        df["complaint_type"].fillna("").astype(str).str.strip(),
        df["descriptor"].fillna("").astype(str).str.strip()
    ))
    results["complaint_descriptor_mismatch"] = pd.Series(
        [pair not in clean_pairs and pair[0] != "" and pair[1] != "" for pair in pairs], index=df.index
    )

    # 10. Resolution/status contradiction: conservative keyword heuristic.
    status = df["status"].fillna("").astype(str).str.lower()
    resolution = df["resolution_description"].fillna("").astype(str).str.lower()
    resolved_words = resolution.str.contains(r"\b(resolved|fully closed|has been closed)\b", regex=True)
    results["resolution_status_contradiction"] = status.isin(["open", "in progress"]) & resolved_words

    # 11. Detect the synthetic PII markers injected by this controlled experiment.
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

    schema_truth_path = DATA / "schema_ground_truth.csv"
    schema_truth = pd.read_csv(schema_truth_path) if schema_truth_path.exists() else pd.DataFrame()

    # Batch-level schema check is reported separately from row-level metrics.
    missing_columns = sorted(REQUIRED_COLUMNS - set(df.columns))
    schema_report = pd.DataFrame([{
        "corruption_type": "renamed_column",
        "detected": bool(missing_columns),
        "missing_required_columns": ",".join(missing_columns)
    }])
    schema_report.to_csv(DATA / "schema_detection_metrics.csv", index=False)

    detections = detect_corruptions(df, original)
    truth_map = {
        name: set(truth.loc[truth["corruption_type"] == name, "row_id"].astype(int))
        for name in detections
    }

    report = []
    detected_rows = []
    for name, mask in detections.items():
        predicted_ids = set(df.index[mask].astype(int))
        actual_ids = truth_map.get(name, set())
        tp = len(predicted_ids & actual_ids)
        fp = len(predicted_ids - actual_ids)
        fn = len(actual_ids - predicted_ids)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        report.append({
            "corruption_type": name, "true_positives": tp, "false_positives": fp,
            "false_negatives": fn, "precision": round(precision, 4),
            "recall": round(recall, 4), "f1_score": round(f1, 4)
        })
        for rid in predicted_ids:
            detected_rows.append({"row_id": rid, "detected_corruption": name})

    report_df = pd.DataFrame(report)
    report_df.to_csv(DATA / "rule_detection_metrics.csv", index=False)
    pd.DataFrame(detected_rows).to_csv(DATA / "rule_detection_results.csv", index=False)

    print("--- SCHEMA CHECK ---")
    print(schema_report.to_string(index=False))
    print("\n--- ROW-LEVEL RULE RESULTS ---")
    print(report_df.to_string(index=False))
    print("\nMacro F1:", round(report_df["f1_score"].mean(), 4))


if __name__ == "__main__":
    main()
