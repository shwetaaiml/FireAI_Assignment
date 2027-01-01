import csv
from pathlib import Path

from project_a.tax_service import calculate_tax_from_details

INPUT_FILE = Path("project_a/data/official_comparison_verified.csv")
OUTPUT_FILE = Path("project_a/data/official_comparison_verified_results.csv")


def to_bool(value):
    return str(value).strip().lower() == "true"


def calculate_case(row):
    details = {
        "salary_amount": float(row["annual_salary"]),
        "salary_period": "annual",
        "age": int(row["age"]),
        "tax_regime": row["regime"],
        "financial_year": row["financial_year"],
        "residential_status": row["residential_status"],

        "section_80C": float(row["section_80C"]),
        "section_80CCD1B": float(row["section_80CCD1B"]),

        "section_80D_self_family": float(row["section_80D_self_family"]),
        "section_80D_parents": float(row["section_80D_parents"]),

        "self_family_senior_citizen": False,
        "parents_senior_citizen": (
            float(row["section_80D_parents"]) > 0
        ),
    }

    return calculate_tax_from_details(details)


def main():
    with INPUT_FILE.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    output_rows = []

    for row in rows:
        case_id = row["case_id"]

        if float(row["home_loan_interest"]) > 0:
            row["engine_taxable_income"] = ""
            row["engine_tax"] = ""
            row["income_difference"] = ""
            row["tax_difference"] = ""
            row["verification_status"] = "NOT_COMPARABLE"
            row["remarks"] = "Home loan sanction date unavailable"
            output_rows.append(row)
            continue

        try:
            result = calculate_case(row)

            if "error" in result:
                raise ValueError(result["error"])

            engine_income = round(result["taxable_income"], 2)
            engine_tax = round(result["final_tax_before_rounding"], 2)

            official_income = float(row["official_taxable_income"])
            official_tax = float(row["official_tax"])

            income_difference = round(
                engine_income - official_income, 2
            )
            tax_difference = round(
                engine_tax - official_tax, 2
            )

            row["engine_taxable_income"] = str(engine_income)
            row["engine_tax"] = str(engine_tax)
            row["income_difference"] = str(income_difference)
            row["tax_difference"] = str(tax_difference)

            if income_difference == 0 and tax_difference == 0:
                row["verification_status"] = "MATCH"
                row["remarks"] = "Both values match"
            else:
                row["verification_status"] = "MISMATCH"
                row["remarks"] = "Check income and tax differences"

        except Exception as error:
            row["engine_taxable_income"] = ""
            row["engine_tax"] = ""
            row["income_difference"] = ""
            row["tax_difference"] = ""
            row["verification_status"] = "ERROR"
            row["remarks"] = str(error)

        output_rows.append(row)

    extra_fields = [
        "engine_taxable_income",
        "engine_tax",
        "income_difference",
        "tax_difference",
        "verification_status",
        "remarks",
    ]

    fieldnames = list(rows[0].keys()) + extra_fields

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    print("\nVERIFIED OFFICIAL COMPARISON")
    print("----------------------------")
    print("Total cases:", len(output_rows))
    print("MATCH:", sum(r["verification_status"] == "MATCH" for r in output_rows))
    print("MISMATCH:", sum(r["verification_status"] == "MISMATCH" for r in output_rows))
    print("ERROR:", sum(r["verification_status"] == "ERROR" for r in output_rows))
    print("NOT COMPARABLE:", sum(r["verification_status"] == "NOT_COMPARABLE" for r in output_rows))
    print("Saved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()