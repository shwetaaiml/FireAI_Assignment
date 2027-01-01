
from pathlib import Path
import csv
import os
import time
import calendar
import requests

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

OUTPUT_FILE = DATA_DIR / "nyc_311_2023_official.csv"
TEMP_FILE = DATA_DIR / "nyc_311_2023_official.csv.part"

URL = "https://data.cityofnewyork.us/resource/fhrw-4uyv.json"
METADATA_URL = "https://data.cityofnewyork.us/api/views/fhrw-4uyv.json"

BATCH_SIZE = 10000


def fetch_with_retry(session, params):
    for attempt in range(6):
        try:
            response = session.get(
                URL, params=params, timeout=180
            )
            response.raise_for_status()
            return response.json()

        except requests.RequestException as error:
            print(f"API error (attempt {attempt + 1}/6): {error}")

            if attempt == 5:
                raise

            time.sleep(5 * (attempt + 1))


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()

    print("Checking expected yearly count...")

    count_data = fetch_with_retry(session, {
        "$select": "count(*) as total",
        "$where": (
            "created_date >= '2023-01-01T00:00:00' "
            "AND created_date < '2024-01-01T00:00:00'"
        )
    })

    expected = int(count_data[0]["total"])
    print("Expected records:", expected)

    metadata_response = session.get(
        METADATA_URL, timeout=120
    )
    metadata_response.raise_for_status()

    metadata = metadata_response.json()

    columns = [
        col["fieldName"]
        for col in metadata["columns"]
        if col.get("fieldName")
        and col["fieldName"] not in (
            "sid", "id", "position", "created_at",
            "created_meta", "updated_at", "updated_meta"
        )
    ]

    if TEMP_FILE.exists():
        TEMP_FILE.unlink()

    downloaded = 0

    with open(
        TEMP_FILE, "w", newline="", encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            extrasaction="ignore"
        )
        writer.writeheader()

        for month in range(1, 13):
            start_date = f"2023-{month:02d}-01T00:00:00"

            if month == 12:
                end_date = "2024-01-01T00:00:00"
            else:
                end_date = (
                    f"2023-{month + 1:02d}-01T00:00:00"
                )

            where = (
                f"created_date >= '{start_date}' "
                f"AND created_date < '{end_date}'"
            )

            print(f"\nDownloading month {month}/12...")

            offset = 0
            month_count = 0

            while True:
                params = {
                    "$limit": BATCH_SIZE,
                    "$offset": offset,
                    "$where": where,
                    "$order": "created_date ASC, unique_key ASC"
                }

                batch = fetch_with_retry(session, params)

                if not batch:
                    break

                writer.writerows(batch)
                file.flush()

                count = len(batch)
                downloaded += count
                month_count += count
                offset += count

                print(
                    f"Month {month}: {month_count:,} records | "
                    f"Total: {downloaded:,}"
                )

                if count < BATCH_SIZE:
                    break

                time.sleep(0.3)

    print("\nDownload finished.")
    print("Downloaded:", downloaded)
    print("Expected:", expected)

    if downloaded != expected:
        print("COUNT MISMATCH: partial file retained.")
        print("File:", TEMP_FILE)
        return

    os.replace(TEMP_FILE, OUTPUT_FILE)

    print("\nSUCCESS: Full 2023 dataset downloaded.")
    print("Saved:", OUTPUT_FILE)
    print(
        "Size:",
        round(OUTPUT_FILE.stat().st_size / (1024 ** 3), 2),
        "GB"
    )


if __name__ == "__main__":
    main()
