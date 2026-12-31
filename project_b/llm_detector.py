
from pathlib import Path
import os
import json
import time
import pandas as pd
from dotenv import load_dotenv
from google import genai

BASE = Path(__file__).parent
DATA = BASE / "data"

load_dotenv(BASE.parent / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=API_KEY)


def main():
    print("Loading corrupted dataset...")

    df = pd.read_csv(
        DATA / "nyc_311_corrupted.csv",
        low_memory=False
    )
    truth = pd.read_csv(DATA / "corruption_ground_truth.csv")

    sample = df.sample(n=30, random_state=42)

    predictions = []
    start = time.time()

    for index, row in sample.iterrows():

        record = {
            "complaint_type": str(row.get("complaint_type")),
            "status": str(row.get("status")),
            "created_date": str(row.get("created_date")),
            "closed_date": str(row.get("closed_date")),
            "council_district": str(row.get("council_district")),
            "latitude": str(row.get("latitude")),
            "longitude": str(row.get("longitude")),
            "incident_zip": str(row.get("incident_zip")),
            "agency": str(row.get("agency"))
        }

        prompt = f"""
You are a data quality detector.
Check this NYC 311 record for obvious data corruption.

Return ONLY valid JSON:
{{"is_corrupt": true or false, "reason": "short explanation"}}

Record:
{json.dumps(record)}
"""

        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )

            result = json.loads(response.text)

            prediction = result.get("is_corrupt")

            if not isinstance(prediction, bool):
                raise ValueError("Invalid is_corrupt value")

            predictions.append({
                "row_id": int(index),
                "is_corrupt": prediction,
                "reason": str(result.get("reason", "")),
                "api_success": True
            })

        except Exception as e:
            print("Error on row", index, ":", str(e))

            predictions.append({
                "row_id": int(index),
                "is_corrupt": None,
                "reason": "API or parsing failure",
                "api_success": False
            })

        print("Processed:", len(predictions), "/", len(sample))

        # Stay below the free-tier rate limit
        if len(predictions) < len(sample):
            time.sleep(4.2)

    elapsed = time.time() - start

    result_df = pd.DataFrame(predictions)
    result_df.to_csv(DATA / "llm_detection_results.csv", index=False)

    # Failed API calls are excluded from evaluation
    evaluated = result_df[result_df["api_success"] == True].copy()

    actual_ids = set(truth["row_id"].astype(int))

    y_true = evaluated["row_id"].isin(actual_ids).astype(int)
    y_pred = evaluated["is_corrupt"].astype(int)

    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    metrics = pd.DataFrame([{
        "method": "Gemini LLM",
        "sample_size": len(sample),
        "evaluated_rows": len(evaluated),
        "api_successes": len(evaluated),
        "api_failures": len(sample) - len(evaluated),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "latency_seconds": round(elapsed, 2)
    }])

    metrics.to_csv(DATA / "llm_detection_metrics.csv", index=False)

    print("\n--- LLM DETECTION RESULTS ---")
    print(metrics.to_string(index=False))
    print("\nSaved LLM results.")


if __name__ == "__main__":
    main()
