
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

# Create one entry for every dataset row.
hybrid = pd.DataFrame({"row_id": range(len(dataset))})

# Rule detector predictions.
rules["rule_flag"] = rules["detected_corruption"].notna()
rules = rules.groupby("row_id", as_index=False)["rule_flag"].max()

# ML detector predictions.
ml["ml_flag"] = (
    ml["is_anomaly"].astype(str).str.lower().isin(["true", "1"])
)
ml = ml[["row_id", "ml_flag"]]

# Gemini predictions: only detected rows are stored.
if "row_id" in llm.columns and not llm.empty:
    llm["llm_flag"] = True
    llm = llm.groupby("row_id", as_index=False)["llm_flag"].max()
else:
    llm = pd.DataFrame(columns=["row_id", "llm_flag"])

# Ground truth.
truth["actual_corrupt"] = True
truth = truth[["row_id", "actual_corrupt", "corruption_type"]]

# Merge detector outputs.
hybrid = hybrid.merge(rules, on="row_id", how="left")
hybrid = hybrid.merge(ml, on="row_id", how="left")
hybrid = hybrid.merge(llm, on="row_id", how="left")
hybrid = hybrid.merge(truth, on="row_id", how="left")

for column in [
    "rule_flag", "ml_flag", "llm_flag", "actual_corrupt"
]:
    hybrid[column] = hybrid[column].fillna(False).astype(bool)

# OR-based hybrid decision.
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
    "llm_detected_rows": int(hybrid["llm_flag"].sum())
}])

hybrid.to_csv(
    DATA_DIR / "hybrid_detection_results.csv",
    index=False
)

metrics.to_csv(
    DATA_DIR / "hybrid_detection_metrics.csv",
    index=False
)

print("\n--- HYBRID DETECTION RESULTS ---")
print(metrics.to_string(index=False))
print("\nFiles saved successfully.")
