
"""LLM-based data quality review with injectable backend for testing."""

from pathlib import Path
import time
import pandas as pd
import llm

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
    "pii_in_text",
]


def review(df, batch_size=5):
    """Review records in batches. Returns masks and API usage metadata."""

    findings = {code: [pd.Series(False, index=df.index)] for code in PROBLEMS}
    usage = {
        "calls": 0,
        "latency_s": 0.0,
        "tokens_in": 0,
        "tokens_out": 0,
        "cost_usd": 0.0,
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
Inspect these NYC 311 records for data quality problems.

Possible codes:
{", ".join(PROBLEMS)}

Return only JSON in this format:
{{"findings":[{{"row":1,"code":"pii_in_text","reason":"short reason"}}]}}

Only report problems supported by the record. Do not invent findings.

Records:
{records}
"""

        result, meta = llm.ask_json(prompt)

        usage["calls"] += 1
        for key in ("latency_s", "tokens_in", "tokens_out", "cost_usd"):
            usage[key] += meta.get(key, 0)

        for item in result.get("findings", []):
            code = item.get("code")
            row_id = item.get("row")

            if code not in findings or row_id not in df.index:
                continue

            findings[code][0].loc[row_id] = True

    return findings, usage


def main():
    print("Loading corrupted dataset...")

    df = pd.read_csv(DATA / "nyc_311_corrupted.csv", low_memory=False)
    truth = pd.read_csv(DATA / "corruption_ground_truth.csv")

    sample = df.sample(n=min(30, len(df)), random_state=42)

    start = time.time()
    found, usage = review(sample, batch_size=5)
    elapsed = time.time() - start

    predicted_ids = set()
    for masks in found.values():
        predicted_ids.update(masks[0][masks[0]].index)

    actual_ids = set(truth["row_id"].astype(int))
    tp = len(predicted_ids & actual_ids)
    fp = len(predicted_ids - actual_ids)
    fn = len(actual_ids & set(sample.index) - predicted_ids)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    metrics = pd.DataFrame([{
        "method": "Gemini LLM",
        "sample_size": len(sample),
        "evaluated_rows": len(sample),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "latency_seconds": round(elapsed, 2),
        **usage,
    }])

    metrics.to_csv(DATA / "llm_detection_metrics.csv", index=False)
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
