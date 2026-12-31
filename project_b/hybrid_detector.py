
import pandas as pd
from pathlib import Path
from sklearn.metrics import precision_score, recall_score, f1_score

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

dataset = pd.read_csv(
    DATA_DIR / "nyc_311_corrupted.csv",
    low_memory=False
)

rules = pd.read_csv(DATA_DIR / "rule_detection_results.csv")
ml = pd.read_csv(DATA_DIR / "ml_detection_results.csv")
llm = pd.read_csv(DATA_DIR / "llm_detection_results.csv")
truth = pd.read_csv(DATA_DIR / "corruption_ground_truth.csv")

hybrid = pd.DataFrame({"row_id": range(len(dataset))})

# Rule predictions
rules["rule_flag"] = rules["detected_corruption"].notna()
rules = rules.groupby("row_id", as_index=False)["rule_flag"].max()

# ML predictions
ml["ml_flag"] = (
    ml["is_anomaly"].astype(str).str.lower().isin(["true", "1"])
)
ml = ml[["row_id", "ml_flag"]]

# LLM predictions
llm["llm_flag"] = (
    llm["is_corrupt"].astype(str).str.lower().isin(["true", "1"])
)
llm["llm_available"] = (
    llm["api_success"].astype(str).str.lower().isin(["true", "1"])
)
llm["llm_evaluated"] = True

llm = llm[
    ["row_id", "llm_flag", "llm_available", "llm_evaluated"]
]

# Ground truth
truth["actual_corrupt"] = True
truth = truth[["row_id", "actual_corrupt", "corruption_type"]]

# Merge predictions
hybrid = hybrid.merge(rules, on="row_id", how="left")
hybrid = hybrid.merge(ml, on="row_id", how="left")
hybrid = hybrid.merge(llm, on="row_id", how="left")
hybrid = hybrid.merge(truth, on="row_id", how="left")

# Fill missing predictions
for column in ["rule_flag", "ml_flag", "llm_flag",
               "llm_available", "llm_evaluated",
               "actual_corrupt"]:
    hybrid[column] = hybrid[column].fillna(False).astype(bool)

# Failed or unavailable LLM responses cannot flag a row
hybrid["llm_flag"] = hybrid["llm_flag"] & hybrid["llm_available"]

# Hybrid OR prediction
hybrid["hybrid_prediction"] = (
    hybrid["rule_flag"] |
    hybrid["ml_flag"] |
    hybrid["llm_flag"]
)

y_true = hybrid["actual_corrupt"]
y_pred = hybrid["hybrid_prediction"]

metrics = pd.DataFrame([{
    "total_rows": len(hybrid),
    "actual_corrupt_rows": int(y_true.sum()),
    "predicted_corrupt_rows": int(y_pred.sum()),
    "true_positives": int((y_true & y_pred).sum()),
    "false_positives": int((~y_true & y_pred).sum()),
    "false_negatives": int((y_true & ~y_pred).sum()),
    "precision": precision_score(y_true, y_pred, zero_division=0),
    "recall": recall_score(y_true, y_pred, zero_division=0),
    "f1_score": f1_score(y_true, y_pred, zero_division=0),
    "llm_evaluated_rows": int(hybrid["llm_evaluated"].sum()),
    "llm_successful_rows": int(hybrid["llm_available"].sum()),
    "llm_failed_rows": int(
        (hybrid["llm_evaluated"] & ~hybrid["llm_available"]).sum()
    ),
    "llm_not_sampled_rows": int((~hybrid["llm_evaluated"]).sum())
}])

hybrid.to_csv(DATA_DIR / "hybrid_detection_results.csv", index=False)
metrics.to_csv(DATA_DIR / "hybrid_detection_metrics.csv", index=False)

print("\n--- HYBRID DETECTION RESULTS ---")
print(metrics.to_string(index=False))
print("\nFiles saved successfully.")
