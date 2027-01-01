
import pandas as pd

from project_b.rule_detector import (
    detect_corruptions,
    detect_schema_renames
)


def make_clean_data():
    """Create two valid baseline records for testing."""
    return pd.DataFrame({
        "unique_key": [1001, 1002],
        "created_date": [
            "2023-01-01T10:00:00",
            "2023-01-02T10:00:00"
        ],
        "closed_date": [
            "2023-01-01T12:00:00",
            "2023-01-02T12:00:00"
        ],
        "council_district": [1, 2],
        "latitude": [40.75, 40.76],
        "longitude": [-73.98, -73.97],
        "complaint_type": ["Noise", "Heat"],
        "descriptor": ["Loud Music", "No Heat"],
        "incident_zip": [10001, 10002],
        "borough": ["MANHATTAN", "MANHATTAN"],
        "status": ["Closed", "Closed"],
        "resolution_description": [
            "The issue was inspected.",
            "The issue was inspected."
        ]
    })


def test_clean_records_have_no_detections():
    clean = make_clean_data()

    results = detect_corruptions(clean, clean.copy())

    for category, mask in results.items():
        assert not mask.any(), f"Unexpected detection: {category}"


def test_exact_duplicate_detection():
    clean = make_clean_data()
    corrupted = pd.concat(
        [clean, clean.iloc[[0]]],
        ignore_index=True
    )

    results = detect_corruptions(corrupted, clean)

    assert results["exact_duplicates"].tolist() == [
        False, False, True
    ]


def test_near_duplicate_detection():
    clean = make_clean_data()
    duplicate = clean.iloc[[0]].copy()
    duplicate["descriptor"] = "Loud Music Modified"

    corrupted = pd.concat(
        [clean, duplicate],
        ignore_index=True
    )

    results = detect_corruptions(corrupted, clean)

    assert results["near_duplicates"].iloc[2]


def test_date_format_switch():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "created_date"] = "01/01/2023 10:00:00"

    results = detect_corruptions(corrupted, clean)

    assert results["date_format_switch"].iloc[0]


def test_latitude_longitude_swap():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "latitude"] = -73.98
    corrupted.loc[0, "longitude"] = 40.75

    results = detect_corruptions(corrupted, clean)

    assert results["latitude_longitude_swapped"].iloc[0]


def test_complaint_type_null_spike():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "complaint_type"] = None

    results = detect_corruptions(corrupted, clean)

    assert results["complaint_type_null_spike"].iloc[0]


def test_closed_before_created():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "closed_date"] = "2022-12-31T10:00:00"

    results = detect_corruptions(corrupted, clean)

    assert results["closed_before_created"].iloc[0]


def test_zip_borough_mismatch():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "incident_zip"] = 11201

    results = detect_corruptions(corrupted, clean)

    assert results["zip_borough_mismatch"].iloc[0]


def test_complaint_descriptor_mismatch():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "complaint_type"] = "New Complaint"
    corrupted.loc[0, "descriptor"] = "Unknown Descriptor"

    results = detect_corruptions(corrupted, clean)

    assert results["complaint_descriptor_mismatch"].iloc[0]


def test_resolution_status_contradiction():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "status"] = "Open"
    corrupted.loc[0, "resolution_description"] = (
        "The complaint has been resolved."
    )

    results = detect_corruptions(corrupted, clean)

    assert results["resolution_status_contradiction"].iloc[0]


def test_pii_in_free_text():
    clean = make_clean_data()
    corrupted = clean.copy()
    corrupted.loc[0, "resolution_description"] = (
        "Contact test.user@example.com"
    )

    results = detect_corruptions(corrupted, clean)

    assert results["pii_in_free_text"].iloc[0]
def test_schema_rename_detection():
    df = pd.DataFrame({"agency_name_renamed": ["NYPD"]})
    schema_truth = pd.DataFrame({"expected_column": ["agency_name"], "observed_column": ["agency_name_renamed"]})
    result = detect_schema_renames(df, schema_truth)
    assert result.loc[0, "detected"] == True


def test_schema_rename_not_detected_when_original_exists():
    df = pd.DataFrame({"agency_name": ["NYPD"]})
    schema_truth = pd.DataFrame({"expected_column": ["agency_name"], "observed_column": ["agency_name_renamed"]})
    result = detect_schema_renames(df, schema_truth)
    assert result.loc[0, "detected"] == False
