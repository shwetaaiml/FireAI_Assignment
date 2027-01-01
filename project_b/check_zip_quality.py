
import pandas as pd

path = "project_b/data/nyc_311_2023_official.csv"

valid = 0
missing = 0
invalid = 0
examples = []

for chunk in pd.read_csv(
    path,
    usecols=["incident_zip"],
    dtype={"incident_zip": "string"},
    chunksize=100000,
    low_memory=False
):
    s = chunk["incident_zip"].str.strip()

    missing += int(s.isna().sum())

    mask = s.notna() & s.str.fullmatch(r"\d{5}")

    valid += int(mask.sum())

    bad = s[s.notna() & ~mask]
    invalid += len(bad)

    if len(examples) < 15:
        examples.extend(
            bad.drop_duplicates().head(15 - len(examples)).tolist()
        )

print("Valid 5-digit ZIP:", valid)
print("Missing:", missing)
print("Other formats:", invalid)
print("Examples:", examples)
print("Total:", valid + missing + invalid)
