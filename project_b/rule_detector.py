
from pathlib import Path
import pandas as pd

BASE = Path(__file__).parent
DATA = BASE / "data"

CORRUPTED_FILE = DATA / "nyc_311_corrupted.csv"
ORIGINAL_FILE = DATA / "nyc_311_2023_sample.csv"
GROUND_TRUTH_FILE = DATA / "corruption_ground_truth.csv"


def load_data():
    corrupted = pd.read_csv(CORRUPTED_FILE, low_memory=False)
    original = pd.read_csv(ORIGINAL_FILE, low_memory=False)
    truth = pd.read_csv(GROUND_TRUTH_FILE)
    return corrupted, original, truth


def detect_corruptions(df, original):
    results = {}

    # 1. Missing complaint type
    results["missing_values"] = df["complaint_type"].isna()

    # 2. Invalid status category
    valid_status = set(original["status"].dropna().unique())
    results["invalid_category"] = ~df["status"].isin(valid_status)

    # Parse mixed date formats correctly
    created = pd.to_datetime(
        df["created_date"], format="mixed", errors="coerce"
    )
    closed = pd.to_datetime(
        df["closed_date"], format="mixed", errors="coerce"
    )

    # 3. Malformed dates
    results["malformed_dates"] = (
        created.isna() & df["created_date"].notna()
    )

    # 4. Future dates
    cutoff = pd.Timestamp("2023-12-31 23:59:59")
    results["future_dates"] = created > cutoff

    # 5. Negative values
    results["negative_values"] = df["council_district"] < 0

    # 6. Invalid latitude
    results["latitude_out_of_range"] = (
        ((df["latitude"] < 40.0) | (df["latitude"] > 41.2))
        & df["latitude"].notna()
    )

    # 7. Invalid longitude
    results["longitude_out_of_range"] = (
        ((df["longitude"] < -74.3) | (df["longitude"] > -73.6))
        & df["longitude"].notna()
    )

    # 8. Invalid ZIP
    valid_zips = set(
        pd.to_numeric(original["incident_zip"], errors="coerce").dropna()
    )
    zip_values = pd.to_numeric(df["incident_zip"], errors="coerce")
    results["invalid_zip"] = (
        zip_values.notna() & ~zip_values.isin(valid_zips)
    )

    # 9. Whitespace
    agency = df["agency"].fillna("")
    results["whitespace"] = agency.ne(agency.str.strip())

    # 10. Case inconsistency
    valid_complaints = set(
        original["complaint_type"].dropna().unique()
    )
    results["case_inconsistency"] = (
        df["complaint_type"].notna()
        & ~df["complaint_type"].isin(valid_complaints)
    )

    # 11. Date logic error
    results["date_logic_error"] = (
        created.notna()
        & closed.notna()
        & (closed < created)
    )

    # 12. Duplicate records
    results["duplicate_records"] = df.duplicated(keep=False)

    return results


def calculate_metrics(y_true, y_pred):
    tp = ((y_true == 1) & (y_pred == 1)).sum()
    fp = ((y_true == 0) & (y_pred == 1)).sum()
    fn = ((y_true == 1) & (y_pred == 0)).sum()

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    return tp, fp, fn, precision, recall, f1


def main():
    df, original, truth = load_data()

    print("Running rule-based corruption detection...")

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

    for corruption_type, mask in detections.items():
        predicted_ids = set(df.index[mask].astype(int))
        actual_ids = truth_map[corruption_type]

        y_true = pd.Series(
            [int(i in actual_ids) for i in df.index]
        )
        y_pred = mask.astype(int).reset_index(drop=True)

        tp, fp, fn, precision, recall, f1 = calculate_metrics(
            y_true, y_pred
        )

        report.append({
            "corruption_type": corruption_type,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4)
        })

        for row_id in predicted_ids:
            detected_rows.append({
                "row_id": row_id,
                "detected_corruption": corruption_type
            })

    report_df = pd.DataFrame(report)
    detected_df = pd.DataFrame(detected_rows)

    report_df.to_csv(
        DATA / "rule_detection_metrics.csv", index=False
    )
    detected_df.to_csv(
        DATA / "rule_detection_results.csv", index=False
    )

    print("\n--- RULE DETECTION RESULTS ---")
    print(report_df.to_string(index=False))

    print("\nAverage F1-score:",
          round(report_df["f1_score"].mean(), 4))

    print("\nFiles saved:")
    print("rule_detection_metrics.csv")
    print("rule_detection_results.csv")


if __name__ == "__main__":
    main()
