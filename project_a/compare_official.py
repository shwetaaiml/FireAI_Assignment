
import csv
from pathlib import Path

from project_a.tax_service import calculate_tax_from_details


CSV_FILE = Path("project_a/data/official_comparison.csv")

OFFICIAL_TAXABLE_INCOMES = {
    1: 350000,
    2: 550000,
    3: 625000,
    4: 750000,
    5: 1050000,
    6: 1150000,
    7: 1350000,
    8: 1850000,
    9: 425000,
    10: 625000,
    11: 700000,
    12: 825000,
    13: 1125000,
    14: 1225000,
    15: 1425000,
    16: 1925000,
    17: 350000,
    18: 550000,
    19: 625000,
    20: 750000,
    21: 1050000,
    22: 1150000,
    23: 1350000,
    24: 1850000,
    25: 425000,
    26: 625000,
    27: 700000,
    28: 825000,
    29: 1125000,
    30: 1225000,
    31: 1425000,
    32: 1925000,
}


FIELDNAMES = [
    "case_id",
    "financial_year",
    "regime",
    "annual_salary",
    "age",
    "residential_status",
    "section_80C",
    "engine_taxable_income",
    "official_taxable_income",
    "taxable_income_difference",
    "taxable_income_status",
    "engine_tax",
    "official_tax",
    "difference",
    "verification_status",
]


def calculate_case(row):
    details = {
        "salary_amount": float(row["annual_salary"]),
        "salary_period": "annual",
        "age": int(row["age"]),
        "tax_regime": row["regime"],
        "section_80C": float(row["section_80C"]),
        "financial_year": row["financial_year"],
        "residential_status": row["residential_status"],
    }

    return calculate_tax_from_details(details)


def main():
    if not CSV_FILE.exists():
        print("Comparison CSV not found.")
        return

    with CSV_FILE.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    income_matches = 0
    income_mismatches = 0
    tax_matches = 0
    tax_mismatches = 0
    tax_pending = 0

    for row in rows:
        result = calculate_case(row)

        if "error" in result:
            row["verification_status"] = "ERROR"
            continue

        case_id = int(row["case_id"])

        engine_income = round(result["taxable_income"], 2)
        official_income = OFFICIAL_TAXABLE_INCOMES[case_id]

        row["engine_taxable_income"] = str(engine_income)
        row["official_taxable_income"] = str(official_income)

        income_difference = round(
            engine_income - official_income, 2
        )

        row["taxable_income_difference"] = str(income_difference)

        if income_difference == 0:
            row["taxable_income_status"] = "MATCH"
            income_matches += 1
        else:
            row["taxable_income_status"] = "MISMATCH"
            income_mismatches += 1

        engine_tax = round(result["final_tax_before_rounding"], 2)
        row["engine_tax"] = str(engine_tax)

        official_value = row.get("official_tax", "").strip()

        if not official_value:
            row["difference"] = ""
            row["verification_status"] = "PENDING"
            tax_pending += 1
            continue

        official_tax = float(official_value)
        difference = round(engine_tax - official_tax, 2)

        row["difference"] = str(difference)

        if difference == 0:
            row["verification_status"] = "MATCH"
            tax_matches += 1
        else:
            row["verification_status"] = "MISMATCH"
            tax_mismatches += 1

    with CSV_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print("\nOFFICIAL COMPARISON SUMMARY")
    print("---------------------------")
    print("Total cases:", len(rows))
    print("Taxable income matches:", income_matches)
    print("Taxable income mismatches:", income_mismatches)
    print("Tax matches:", tax_matches)
    print("Tax mismatches:", tax_mismatches)
    print("Tax pending:", tax_pending)
    print("Saved:", CSV_FILE)


if __name__ == "__main__":
    main()
