
"""Combine rule, ML and Gemini predictions for NYC 311."""

from pathlib import Path

import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DATASET_FILE = DATA_DIR / "nyc_311_corrupted.csv"
RULE_FILE = DATA_DIR / "rule_detection_results.csv"
ML_FILE = DATA_DIR / "ml_detection_results.csv"
LLM_FILE = DATA_DIR / "llm_detection_results.csv"
TRUTH_FILE = DATA_DIR / "corruption_ground_truth.csv"


def calculate_metrics(y_true, y_pred):
    return {
        "true_positives": int((y_true & y_pred).sum()),
        "false_positives": int((~y_true & y_pred).sum()),
        "false_negatives": int((y_true & ~y_pred).sum()),
        "precision": round(
            precision_score(y_true, y_pred, zero_division=0), 4
        ),
        "recall": round(
            recall_score(y_true, y_pred, zero_division=0), 4
        ),
        "f1_score": round(
            f1_score(y_true, y_pred, zero_division=0), 4
        ),
    }


def main():
    print("Loading detector results...")

    dataset = pd.read_csv(DATASET_FILE, low_memory=False)
    rules = pd.read_csv(RULE_FILE)
    ml = pd.read_csv(ML_FILE)
    llm = pd.read_csv(LLM_FILE)
    truth = pd.read_csv(TRUTH_FILE)

    total_rows = len(dataset)

    hybrid = pd.DataFrame({
        "row_id": range(total_rows)
    })

    # Rule predictions.
    required_rule_columns = {"row_id", "detected_corruption"}

    if not required_rule_columns.issubset(rules.columns):
        raise ValueError("Rule results have unexpected columns.")

    rules["rule_flag"] = rules["detected_corruption"].notna()

    rules = rules.groupby(
        "row_id", as_index=False
    )["rule_flag"].max()

    # ML predictions.
    required_ml_columns = {"row_id", "is_anomaly"}

    if not required_ml_columns.issubset(ml.columns):
        raise ValueError("ML results have unexpected columns.")

    ml["ml_flag"] = (
        ml["is_anomaly"]
        .astype(str)
        .str.lower()
        .isin(["true", "1"])
    )

    ml = ml.groupby(
        "row_id", as_index=False
    )["ml_flag"].max()

    # Gemini predictions.
    if not llm.empty:
        required_llm_columns = {"row_id", "corruption_type"}

        if not required_llm_columns.issubset(llm.columns):
            raise ValueError("LLM results have unexpected columns.")

        # Exclude separately generated schema findings (-1).
        llm = llm[
            (llm["row_id"] >= 0)
            & (llm["row_id"] < total_rows)
        ].copy()

        llm["llm_flag"] = True

        llm = llm.groupby(
            "row_id", as_index=False
        )["llm_flag"].max()

    else:
        llm = pd.DataFrame(
            columns=["row_id", "llm_flag"]
        )

    # Ground truth.
    if truth["row_id"].duplicated().any():
        raise ValueError("Duplicate row IDs found in ground truth.")

    truth = truth[["row_id", "corruption_type"]].copy()
    truth["actual_corrupt"] = True

    # Merge all detector outputs.
    hybrid = hybrid.merge(rules, on="row_id", how="left")
    hybrid = hybrid.merge(ml, on="row_id", how="left")
    hybrid = hybrid.merge(llm, on="row_id", how="left")
    hybrid = hybrid.merge(truth, on="row_id", how="left")

    flag_columns = [
        "rule_flag",
        "ml_flag",
        "llm_flag",
        "actual_corrupt",
    ]

    for column in flag_columns:
        hybrid[column] = (
            hybrid[column].fillna(False).astype(bool)
        )

    # OR-based hybrid prediction.
    hybrid["hybrid_prediction"] = (
        hybrid["rule_flag"]
        | hybrid["ml_flag"]
        | hybrid["llm_flag"]
    )

    y_true = hybrid["actual_corrupt"]
    y_pred = hybrid["hybrid_prediction"]

    metrics = {
        "total_rows": total_rows,
        "actual_corrupt_rows": int(y_true.sum()),
        "predicted_corrupt_rows": int(y_pred.sum()),
        **calculate_metrics(y_true, y_pred),
        "rule_detected_rows": int(hybrid["rule_flag"].sum()),
        "ml_detected_rows": int(hybrid["ml_flag"].sum()),
        "llm_detected_rows": int(hybrid["llm_flag"].sum()),
    }

    metrics_df = pd.DataFrame([metrics])

    # Evaluate each detector separately.
    detector_metrics = []

    for name, column in [
        ("Rule", "rule_flag"),
        ("ML", "ml_flag"),
        ("Gemini LLM", "llm_flag"),
        ("Hybrid", "hybrid_prediction"),
    ]:
        detector_metrics.append({
            "method": name,
            **calculate_metrics(y_true, hybrid[column]),
        })

    comparison = pd.DataFrame(detector_metrics)

    # Category-wise hybrid recall.
    category_rows = []

    for category, group in hybrid[
        hybrid["actual_corrupt"]
    ].groupby("corruption_type"):

        detected = int(group["hybrid_prediction"].sum())
        actual = len(group)

        category_rows.append({
            "corruption_type": category,
            "actual_rows": actual,
            "detected_rows": detected,
            "missed_rows": actual - detected,
            "recall": round(detected / actual, 4) if actual else 0,
        })

    category_metrics = pd.DataFrame(category_rows)

    # Save outputs.
    hybrid.to_csv(
        DATA_DIR / "hybrid_detection_results.csv",
        index=False,
    )

    metrics_df.to_csv(
        DATA_DIR / "hybrid_detection_metrics.csv",
        index=False,
    )

    comparison.to_csv(
        DATA_DIR / "detector_comparison_metrics.csv",
        index=False,
    )

    category_metrics.to_csv(
        DATA_DIR / "hybrid_category_metrics.csv",
        index=False,
    )

    print("\n--- HYBRID DETECTION RESULTS ---")
    print(metrics_df.to_string(index=False))

    print("\n--- DETECTOR COMPARISON ---")
    print(comparison.to_string(index=False))

    print("\n--- CATEGORY-WISE HYBRID RECALL ---")
    print(category_metrics.to_string(index=False))

    print("\nAll result files saved successfully.")


if __name__ == "__main__":
    main()
