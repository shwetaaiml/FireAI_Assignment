
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).parent

rng = np.random.default_rng(42)

indices = rng.choice(
    np.arange(50000),
    size=1200,
    replace=False
).reshape(12, 100)

corruption_types = [
    "missing_values",
    "invalid_category",
    "malformed_dates",
    "future_dates",
    "negative_values",
    "latitude_out_of_range",
    "longitude_out_of_range",
    "invalid_zip",
    "whitespace",
    "case_inconsistency",
    "date_logic_error",
    "duplicate_records"
]

labels = []

for corruption_type, rows in zip(corruption_types, indices):
    for row_id in rows:
        labels.append({
            "row_id": int(row_id),
            "corruption_type": corruption_type
        })

# The 100 duplicate rows were appended at the end.
for row_id in range(50000, 50100):
    labels.append({
        "row_id": row_id,
        "corruption_type": "duplicate_records"
    })

ground_truth = pd.DataFrame(labels)

output = BASE / "data" / "corruption_ground_truth.csv"
ground_truth.to_csv(output, index=False)

print("Ground truth created successfully!")
print("Total labeled rows:", len(ground_truth))
print("\nCorruption counts:")
print(ground_truth["corruption_type"].value_counts())
print("\nSaved at:", output)
