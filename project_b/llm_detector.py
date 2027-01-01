
"""Gemini-assisted data quality detector for NYC 311."""

from pathlib import Path
import json
import re
import time

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from project_a.llm_engine.gemini_client import ask_gemini
BASE = Path(__file__).parent
DATA = BASE / "data"

INPUT_FILE = DATA / "nyc_311_corrupted.csv"
TRUTH_FILE = DATA / "corruption_ground_truth.csv"

PROBLEMS = [
    "column_type_change",
    "date_format_switch",
    "latitude_longitude_swapped",
    "exact_duplicates",
    "near_duplicates",
    "complaint_type_null_spike",
    "closed_before_created",
    "zip_borough_mismatch",
    "complaint_descriptor_mismatch",
    "resolution_status_contradiction",
    "pii_in_free_text",
]

REVIEW_COLUMNS = [
    "complaint_type",
    "descriptor",
    "status",
    "created_date",
    "closed_date",
    "incident_zip",
    "borough",
    "latitude",
    "longitude",
    "agency",
    "resolution_description",
]


def parse_json_response(response_text):
    """Parse JSON, including Markdown-wrapped responses."""

    if not isinstance(response_text, str):
        raise ValueError("Gemini returned an empty or invalid response.")

    text = response_text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    result = json.loads(text)

    if not isinstance(result, dict):
        raise ValueError("Gemini response must be a JSON object.")

    if not isinstance(result.get("findings", []), list):
        raise ValueError("'findings' must be a JSON list.")

    return result


def inspect_schema(columns):
    """Check expected columns and known schema rename."""

    findings = []

    if "agency_name_renamed" in columns and "agency_name" not in columns:
        findings.append({
            "row_id": -1,
            "corruption_type": "column_type_change",
            "reason": "Expected agency_name column was renamed.",
        })

    return findings


def find_duplicate_context(df, sample_ids):
    """Find duplicate records relevant to selected sample rows."""

    available = [c for c in REVIEW_COLUMNS if c in df.columns]
    context = []

    for row_id in sample_ids:
        row = df.loc[row_id]

        if isinstance(row, pd.DataFrame):
            continue

        matches = df[
            (df.index != row_id)
            & (df[available].astype(str) == row[available].astype(str)).all(axis=1)
        ]

        for match_id in matches.index[:3]:
            context.append({
                "row_a": int(row_id),
                "row_b": int(match_id),
                "kind": "exact_match",
            })

    return context


def review(df, duplicate_context=None, batch_size=4):
    """Review selected records using Gemini."""

    predictions = []
    usage = {
        "calls": 0,
        "latency_s": 0.0,
        "errors": 0,
    }

    duplicate_context = duplicate_context or []

    for start in range(0, len(df), batch_size):
        batch = df.iloc[start:start + batch_size]

        records = []

        for index, row in batch.iterrows():
            records.append({
                "row": int(index),
                **{
                    col: str(row.get(col, ""))
                    for col in REVIEW_COLUMNS
                },
            })

        relevant_ids = set(batch.index)

        duplicate_info = [
            item for item in duplicate_context
            if item["row_a"] in relevant_ids
            or item["row_b"] in relevant_ids
        ]

        prompt = f"""
You are a careful NYC 311 data quality reviewer.

Possible issue codes:
{", ".join(PROBLEMS)}

Review each supplied record and the duplicate comparison context.

Rules:
- Report only evidence-supported findings.
- Do not infer an issue from missing context.
- Exact duplicates require matching records.
- Near duplicates require very similar records with meaningful differences.
- A single record cannot prove a column rename; schema findings are handled separately.
- Check date order, coordinates, ZIP/borough consistency,
  complaint/descriptor compatibility, status/resolution consistency,
  and personal information in free text.
- Return only valid JSON.

Required response:
{{
  "findings": [
    {{
      "row": 123,
      "code": "pii_in_free_text",
      "reason": "Short evidence-based explanation"
    }}
  ]
}}

If no issue is found:
{{"findings": []}}

Records:
{json.dumps(records, ensure_ascii=False)}

Duplicate comparison context:
{json.dumps(duplicate_info, ensure_ascii=False)}
"""

        call_start = time.time()

        try:
            response_text = ask_gemini(prompt)
            result = parse_json_response(response_text)

            usage["calls"] += 1
            usage["latency_s"] += time.time() - call_start

            for item in result.get("findings", []):
                code = item.get("code")
                row_id = item.get("row")

                if (
                    code in PROBLEMS
                    and isinstance(row_id, int)
                    and row_id in batch.index
                ):
                    predictions.append({
                        "row_id": row_id,
                        "corruption_type": code,
                        "reason": str(item.get("reason", "")),
                    })

        except Exception as exc:
            usage["errors"] += 1
            usage["latency_s"] += time.time() - call_start
            print(
                f"LLM batch error at rows "
                f"{batch.index.min()}-{batch.index.max()}: "
                f"{type(exc).__name__}: {exc}"
            )

    return predictions, usage


def main():
    print("Loading dataset and ground truth...")

    df = pd.read_csv(INPUT_FILE, low_memory=False)
    truth = pd.read_csv(TRUTH_FILE)

    if not df.index.is_unique:
        raise ValueError("Dataset index must be unique.")

    schema_findings = inspect_schema(df.columns)

    selected_ids = []

    for category in PROBLEMS:
        category_rows = truth[
            truth["corruption_type"] == category
        ]

        if not category_rows.empty:
            selected_ids.append(
                int(category_rows.iloc[0]["row_id"])
            )

    labelled_ids = set(truth["row_id"].astype(int))
    clean_ids = df.index.difference(labelled_ids)

    clean_sample = df.loc[
        clean_ids
    ].sample(
        n=min(10, len(clean_ids)),
        random_state=42,
    )

    selected_ids = sorted(set(selected_ids))

    sample = pd.concat([
        df.loc[selected_ids],
        clean_sample,
    ]).sort_index()

    duplicate_context = find_duplicate_context(
        df,
        list(sample.index),
    )

    print(f"Total sample rows: {len(sample)}")
    print(f"Corrupted examples: {len(selected_ids)}")
    print(f"Clean examples: {len(clean_sample)}")
    print(f"Schema findings: {len(schema_findings)}")
    print(f"Duplicate context pairs: {len(duplicate_context)}")

    start = time.time()

    predictions, usage = review(
        sample,
        duplicate_context=duplicate_context,
        batch_size=4,
    )

    predictions.extend(schema_findings)

    elapsed = time.time() - start

    actual_pairs = set(
        zip(
            truth["row_id"].astype(int),
            truth["corruption_type"].astype(str),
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
        "evaluation_type": "small controlled sample",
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
        "api_errors": usage["errors"],
        "tokens_in": "not exposed by current client",
        "tokens_out": "not exposed by current client",
        "cost_usd": "not exposed by current client",
    }])

    metrics.to_csv(
        DATA / "llm_detection_metrics.csv",
        index=False,
    )

    pd.DataFrame(
        predictions,
        columns=["row_id", "corruption_type", "reason"],
    ).to_csv(
        DATA / "llm_detection_results.csv",
        index=False,
    )

    print("\nLLM evaluation results:")
    print(metrics.to_string(index=False))
    print("\nResults saved.")


if __name__ == "__main__":
    main()
