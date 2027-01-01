
from pathlib import Path
import pandas as pd
import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_score, recall_score, f1_score

BASE = Path(__file__).parent
DATA = BASE / "data"

ORIGINAL_FILE = DATA / "nyc_311_2023_sample.csv"
CORRUPTED_FILE = DATA / "nyc_311_corrupted.csv"
TRUTH_FILE = DATA / "corruption_ground_truth.csv"


def prepare_features(df):
    features = pd.DataFrame(index=df.index)

    # Numeric features
    numeric_columns = [
        "council_district",
        "latitude",
        "longitude",
        "incident_zip"
    ]

    for col in numeric_columns:
        if col in df.columns:
            features[col] = pd.to_numeric(
                df[col], errors="coerce"
            )

    # Categorical features
    categorical_columns = [
        "borough",
        "police_precinct",
        "community_board",
        "agency",
        "status"
    ]

    categorical_data = {}

    for col in categorical_columns:
        if col in df.columns:
            categorical_data[col] = (
                df[col].fillna("MISSING").astype(str).str.strip()
            )

    if categorical_data:
        encoded = pd.get_dummies(
            pd.DataFrame(categorical_data, index=df.index),
            dtype=float
        )
        features = pd.concat([features, encoded], axis=1)

    # Date features
    created = pd.to_datetime(
        df["created_date"], format="mixed", errors="coerce"
    )
    closed = pd.to_datetime(
        df["closed_date"], format="mixed", errors="coerce"
    )

    features["created_year"] = created.dt.year
    features["created_month"] = created.dt.month
    features["created_day"] = created.dt.day

    features["closed_year"] = closed.dt.year
    features["closed_month"] = closed.dt.month
    features["closed_day"] = closed.dt.day

    # Date format anomaly
    created_text = df["created_date"].fillna("").astype(str)
    features["date_format_anomaly"] = (
        created_text.str.match(r"^\d{2}/\d{2}/\d{4}\s").astype(int)
    )

    # Temporal contradiction
    features["closed_before_created"] = (
        created.notna()
        & closed.notna()
        & (closed < created)
    ).astype(int)

    # Missing indicators
    for col in ["complaint_type", "agency", "incident_zip"]:
        if col in df.columns:
            features[col + "_missing"] = df[col].isna().astype(int)

    # Text quality features
    for col in ["agency", "complaint_type", "descriptor"]:
        if col in df.columns:
            values = df[col].fillna("").astype(str)
            features[col + "_length"] = values.str.len()
            features[col + "_has_whitespace"] = (
                values.ne(values.str.strip()).astype(int)
            )

    # Complaint and descriptor relationship indicator
    if "complaint_type" in df.columns and "descriptor" in df.columns:
        features["complaint_descriptor_missing"] = (
            df["complaint_type"].isna() | df["descriptor"].isna()
        ).astype(int)

    # Resolution/status contradiction
    if "status" in df.columns and "resolution_description" in df.columns:
        status = df["status"].fillna("").astype(str).str.lower()
        resolution = (
            df["resolution_description"].fillna("").astype(str).str.lower()
        )

        features["resolution_status_contradiction"] = (
            status.isin(["open", "in progress"])
            & resolution.str.contains(
                r"\b(?:resolved|fully closed|has been closed)\b",
                regex=True
            )
        ).astype(int)

        # Synthetic PII pattern indicators
        features["email_pattern"] = (
            resolution.str.contains(
                "test.user@example.com", regex=False
            )
        ).astype(int)

        features["phone_pattern"] = (
            resolution.str.contains(
                "212-555-0100", regex=False
            )
        ).astype(int)

    return features.replace([np.inf, -np.inf], np.nan)


def main():
    print("Loading datasets...")

    original = pd.read_csv(ORIGINAL_FILE, low_memory=False)
    corrupted = pd.read_csv(CORRUPTED_FILE, low_memory=False)
    truth = pd.read_csv(TRUTH_FILE)

    print("Preparing features...")

    train = prepare_features(original)
    test = prepare_features(corrupted)

    # Align columns without losing categorical information
    test = test.reindex(columns=train.columns, fill_value=0)

    # Remove features with no training observations
    usable_columns = train.columns[~train.isna().all()]
    train = train[usable_columns]
    test = test[usable_columns]

    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("detector", IsolationForest(
            n_estimators=200,
            contamination=0.025,
            random_state=42,
            n_jobs=-1
        ))
    ])

    print("Training Isolation Forest...")
    model.fit(train)

    predictions = model.predict(test)
    predicted = (predictions == -1).astype(int)

    # Higher anomaly score means more suspicious
    anomaly_scores = -model.decision_function(test)

    actual_ids = set(truth["row_id"].astype(int))
    y_true = np.array([
        int(i in actual_ids) for i in corrupted.index
    ])

    precision = precision_score(
        y_true, predicted, zero_division=0
    )
    recall = recall_score(
        y_true, predicted, zero_division=0
    )
    f1 = f1_score(
        y_true, predicted, zero_division=0
    )

    print("\n--- ML DETECTION RESULTS ---")
    print("Training features:", len(usable_columns))
    print("True corrupted rows:", int(y_true.sum()))
    print("Detected anomalies:", int(predicted.sum()))
    print("Precision:", round(precision, 4))
    print("Recall:", round(recall, 4))
    print("F1-score:", round(f1, 4))

    pd.DataFrame({
    "row_id": corrupted.index,
    "is_anomaly": predicted,
    "anomaly_score": anomaly_scores
}).to_csv(DATA / "ml_detection_results.csv", index=False)
    pd.DataFrame([{
        "method": "Isolation Forest",
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4)
    }]).to_csv(DATA / "ml_detection_metrics.csv", index=False)

    print("\nSaved ML detection files.")


if __name__ == "__main__":
    main()
