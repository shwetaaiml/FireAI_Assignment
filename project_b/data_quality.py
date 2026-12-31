
from pathlib import Path
import pandas as pd


# Dataset location
DATA_FILE = (
    Path(__file__).parent
    / "data"
    / "nyc_311_2023_sample.csv"
)


def load_dataset():
    """Load the NYC 311 CSV dataset."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}"
        )

    print("Loading NYC 311 dataset...")

    df = pd.read_csv(
        DATA_FILE,
        low_memory=False
    )

    print("Dataset loaded successfully!")
    return df


def profile_dataset(df):
    """Generate a basic data-quality profile."""

    print("\n" + "=" * 55)
    print("       NYC 311 DATA QUALITY PROFILE")
    print("=" * 55)

    print(f"\nTotal rows: {df.shape[0]:,}")
    print(f"Total columns: {df.shape[1]}")

    print("\n--- COLUMN DATA TYPES ---")
    print(df.dtypes.to_string())

    print("\n--- MISSING VALUES ---")

    missing = df.isnull().sum()

    missing_report = pd.DataFrame({
        "Missing Count": missing,
        "Missing Percentage": (
            missing / len(df) * 100
        ).round(2)
    })

    print(
        missing_report[
            missing_report["Missing Count"] > 0
        ].sort_values(
            by="Missing Count",
            ascending=False
        ).to_string()
    )

    print("\n--- DUPLICATE RECORDS ---")

    duplicate_count = df.duplicated().sum()

    print(f"Duplicate rows: {duplicate_count:,}")

    print("\n--- UNIQUE VALUES PER COLUMN ---")

    print(df.nunique(dropna=True).to_string())

    print("\n--- NUMERIC COLUMN STATISTICS ---")

    print(df.describe().to_string())

    print("\n--- SAMPLE RECORDS ---")

    print(df.head(5).to_string())

    print("\n" + "=" * 55)
    print("           PROFILING COMPLETED")
    print("=" * 55)


def main():
    df = load_dataset()
    profile_dataset(df)


if __name__ == "__main__":
    main()
