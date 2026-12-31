
"""Gemini-based data quality detector for NYC 311."""

from pathlib import Path
import json
import re
import time

import pandas as pd

from project_a.llm_engine.gemini_client import ask_gemini

BASE = Path(__file__).parent
DATA = BASE / "data"

PROBLEMS = [
    "column_type_change",
    "date_format_switch",
    "latitude_longitude_swapped",
    "exact_duplicates",
    "near_duplicates",
    "agency_null_spike",
    "closed_before_created",
    "zip_borough_mismatch",
    "complaint_descriptor_mismatch",
    "resolution_status_contradiction",
    "pii_in_free_text",
]


def parse_json_response(response_text):
    """Parse JSON, including responses wrapped in Markdown fences."""

    text = response_text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return json.loads(text)


def review(df, batch_size=4):
    """Review a small sample using the existing Gemini client."""

    predictions = []
    usage = {
        "calls": 0,
        "latency_s": 0.0,
    }

    for start in range(0, len(df), batch_size):
        batch = df.iloc[start:start + batch_size]

        records = []
        for index, row in batch.iterrows():
            records.append({
                "row": int(index),
                "complaint_type": str(row.get("complaint_type", "")),
                "descriptor": str(row.get("descriptor", "")),
                "status": str(row.get("status", "")),
                "created_date": str(row.get("created_date", "")),
                "closed_date": str(row.get("closed_date", "")),
                "incident_zip": str(row.get("incident_zip", "")),
                "borough": str(row.get("borough", "")),
                "latitude": str(row.get("latitude", "")),
                "longitude": str(row.get("longitude", "")),
                "agency": str(row.get("agency", "")),
                "resolution_description": str(
                    row.get("resolution_description", "")
                ),
            })

        prompt = f"""
You are reviewing NYC 311 data for data quality issues.

Possible issue codes:
{", ".join(PROBLEMS)}

Inspect each record carefully.
Only report an issue when the supplied record provides evidence.
Do not invent missing information or assume a problem without evidence.

Return valid JSON only, in this format:
{{
  "findings": [
    {{
      "row": 123,
      "code": "pii_in_free_text",
      "reason": "Short explanation"
    }}
  ]
}}

If no issue is found, return:
{{"findings": []}}

Records:
{json.dumps(records, ensure_ascii=False)}
"""

        start_time = time.time()
        response_text = ask_gemini(prompt)
        usage["latency_s"] += time.time() - start_time
        usage["calls"] += 1

        result = parse_json_response(response_text)

        for item in result.get("findings", []):
            code = item.get("code")
            row_id = item.get("row")

            if code in PROBLEMS and row_id in batch.index:
                predictions.append({
                    "row_id": int(row_id),
                    "corruption_type": code,
                    "reason": str(item.get("reason", "")),
                })

    return predictions, usage


def main():
    print("Loading dataset and ground truth...")

    df = pd.read_csv(DATA / "nyc_311_corrupted.csv", low_memory=False)
    truth = pd.read_csv(DATA / "corruption_ground_truth.csv")

    # Select one example from each corruption category.
    selected_ids = []

    for category in PROBLEMS:
        category_rows = truth[
            truth["corruption_type"] == category
        ]

        if not category_rows.empty:
            selected_ids.append(int(category_rows.iloc[0]["row_id"]))

    # Add ten clean rows for false-positive checking.
    labelled_ids = set(truth["row_id"].astype(int))
    clean_ids = df.index.difference(labelled_ids)

    clean_sample = df.loc[
        clean_ids
    ].sample(n=min(10, len(clean_ids)), random_state=42)

    selected_ids = sorted(set(selected_ids))
    sample = pd.concat([
        df.loc[selected_ids],
        clean_sample
    ]).sort_index()

    print(f"Total sample rows: {len(sample)}")
    print(f"Corrupted examples: {len(selected_ids)}")
    print(f"Clean examples: {len(clean_sample)}")

    start = time.time()
    predictions, usage = review(sample, batch_size=4)
    elapsed = time.time() - start

    actual_pairs = set(
        zip(
            truth["row_id"].astype(int),
            truth["corruption_type"].astype(str)
        )
    )

    evaluated_ids = set(sample.index)
    actual_pairs = {
        pair for pair in actual_pairs
        if pair[0] in evaluated_ids
    }

    predicted_pairs = {
        (item["row_id"], item["corruption_type"])
        for item in predictions
    }

    tp = len(actual_pairs & predicted_pairs)
    fp = len(predicted_pairs - actual_pairs)
    fn = len(actual_pairs - predicted_pairs)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    metrics = pd.DataFrame([{
        "method": "Gemini LLM",
        "sample_size": len(sample),
        "corrupted_examples": len(selected_ids),
        "clean_examples": len(clean_sample),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "latency_seconds": round(elapsed, 2),
        "api_calls": usage["calls"],
        "tokens_in": "not exposed by current client",
        "tokens_out": "not exposed by current client",
        "cost_usd": "not exposed by current client",
    }])

    metrics.to_csv(
        DATA / "llm_detection_metrics.csv",
        index=False
    )

    pd.DataFrame(predictions).to_csv(
        DATA / "llm_detection_results.csv",
        index=False
    )

    print("\nLLM evaluation results:")
    print(metrics.to_string(index=False))
    print("\nResults saved successfully.")


if __name__ == "__main__":
    main()
