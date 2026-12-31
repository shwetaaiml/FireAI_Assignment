
from pathlib import Path
import requests

url = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"

params = {
    "$where": (
        "created_date between "
        "'2023-01-01T00:00:00' and "
        "'2023-12-31T23:59:59'"
    ),
    "$limit": 50000
}

output_dir = Path("project_b/data")
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "nyc_311_2023_sample.csv"

print("Downloading NYC 311 dataset...")

response = requests.get(url, params=params, timeout=120)
response.raise_for_status()

output_file.write_bytes(response.content)

print("Download successful!")
print("Saved at:", output_file)
print("File size:", round(output_file.stat().st_size / (1024 * 1024), 2), "MB")
