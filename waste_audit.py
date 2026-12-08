"""
Smart Waste Segregation Audit
A beginner-friendly CSV-based Python project.

Input CSV columns:
household_id,date,item_description,reported_category,weight_kg

Run:
    python waste_audit.py

The category aliases and keyword rules below are starter examples.
Replace or extend them with the exact mapping/rules supplied by your faculty.
"""

import csv
import os
from collections import defaultdict

INPUT_FILE = "waste_data.csv"
OUTPUT_DIR = "output"

# Faculty-provided category mapping should be entered here.
# The left side is an accepted spelling/alias; the right side is the standard category.
CATEGORY_MAPPING = {
    "wet": "Wet/Organic",
    "wet waste": "Wet/Organic",
    "organic": "Wet/Organic",
    "biodegradable": "Wet/Organic",
    "dry": "Dry/Recyclable",
    "dry waste": "Dry/Recyclable",
    "recyclable": "Dry/Recyclable",
    "plastic": "Dry/Recyclable",
    "paper": "Dry/Recyclable",
    "glass": "Dry/Recyclable",
    "metal": "Dry/Recyclable",
    "hazardous": "Hazardous",
    "hazardous waste": "Hazardous",
    "e-waste": "E-Waste",
    "electronic waste": "E-Waste",
    "reject": "Reject",
    "residual": "Reject",
    "general": "Reject",
}

# Starter keyword rules. Add/remove keywords according to faculty instructions.
KEYWORD_RULES = {
    "Wet/Organic": [
        "food",
        "vegetable",
        "fruit",
        "peel",
        "leftover",
        "garden waste",
        "leaves",
        "tea",
        "coffee grounds",
        "eggshell",
    ],
    "Dry/Recyclable": [
        "paper",
        "cardboard",
        "plastic",
        "bottle",
        "glass",
        "can",
        "metal",
        "newspaper",
        "carton",
    ],
    "Hazardous": ["battery", "paint", "chemical", "bulb", "medicine", "pesticide"],
    "E-Waste": [
        "mobile",
        "phone",
        "charger",
        "cable",
        "computer",
        "keyboard",
        "electronics",
        "earphone",
    ],
    "Reject": [
        "diaper",
        "sanitary",
        "thermocol",
        "dust",
        "sweepings",
        "used tissue",
        "ceramic",
    ],
}

RECYCLABLE_CATEGORIES = {"Dry/Recyclable", "E-Waste"}


def normalize_text(value):
    """Convert a value to lowercase text and remove extra spaces."""
    return " ".join((value or "").strip().lower().split())


def normalize_category(value):
    """Convert a reported category/alias to its standard category."""
    cleaned = normalize_text(value)
    return CATEGORY_MAPPING.get(cleaned)


def classify_waste(description):
    """
    Classify the item description using keyword rules.
    Returns (category, status).
    Status is CLASSIFIED, MIXED, or UNKNOWN.
    """
    text = normalize_text(description)
    if not text:
        return "Unknown", "UNKNOWN"

    matched_categories = set()

    for category, keywords in KEYWORD_RULES.items():
        for keyword in keywords:
            if normalize_text(keyword) in text:
                matched_categories.add(category)
                break

    if len(matched_categories) == 0:
        return "Unknown", "UNKNOWN"

    if len(matched_categories) > 1:
        return "Mixed", "MIXED"

    return matched_categories.pop(), "CLASSIFIED"


def read_csv_file(filename):
    """Read household waste records from CSV."""
    with open(filename, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {
            "household_id",
            "date",
            "item_description",
            "reported_category",
            "weight_kg",
        }
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            missing = required - set(reader.fieldnames or [])
            raise ValueError(
                "CSV is missing required columns: " + ", ".join(sorted(missing))
            )
        return list(reader)


def safe_weight(value):
    """Convert weight to a non-negative number; invalid values become zero."""
    try:
        number = float(value)
        return number if number >= 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def audit_records(records):
    """Classify entries, flag problems, and calculate reports."""
    audited = []
    seen = set()
    household_stats = defaultdict(
        lambda: {"total": 0, "correct": 0, "incorrect": 0, "review": 0}
    )
    category_weights = defaultdict(float)
    category_counts = defaultdict(int)

    for row in records:
        household_id = (row.get("household_id") or "").strip()
        date = (row.get("date") or "").strip()
        description = (row.get("item_description") or "").strip()
        reported = (row.get("reported_category") or "").strip()
        weight = safe_weight(row.get("weight_kg"))

        # Duplicate check uses all original input fields after basic normalization.
        duplicate_key = (
            normalize_text(household_id),
            normalize_text(date),
            normalize_text(description),
            normalize_text(reported),
            normalize_text(row.get("weight_kg", "")),
        )
        is_duplicate = duplicate_key in seen
        seen.add(duplicate_key)

        predicted, classification_status = classify_waste(description)
        reported_standard = normalize_category(reported)

        flags = []
        if not household_id:
            flags.append("MISSING_HOUSEHOLD_ID")
        if is_duplicate:
            flags.append("DUPLICATE_ENTRY")
        if classification_status == "MIXED":
            flags.append("MIXED_WASTE")
        elif classification_status == "UNKNOWN":
            flags.append("UNKNOWN_ITEM")
        
        if not reported:
            flags.append("MISSING_REPORTED_CATEGORY")
        elif reported_standard is None:
            flags.append("UNKNOWN_REPORTED_CATEGORY")


        if classification_status == "CLASSIFIED" and reported_standard:
            segregation_status = (
                "Correct" if predicted == reported_standard else "Incorrect"
            )
            if segregation_status == "Incorrect":
                flags.append("INCORRECT_SEGREGATION")
        else:
            segregation_status = "Manual Review"

        if not flags:
            flags_text = "None"
        else:
            flags_text = "; ".join(flags)

        audited_row = {
            "household_id": household_id,
            "date": date,
            "item_description": description,
            "reported_category": reported,
            "identified_category": predicted,
            "weight_kg": f"{weight:.2f}",
            "segregation_status": segregation_status,
            "flags": flags_text,
        }
        audited.append(audited_row)

        # Duplicate rows are retained in the audit output but excluded from totals.
        if is_duplicate:
            continue

        # Category totals include items whose description could be classified.
        if classification_status == "CLASSIFIED":
            category_weights[predicted] += weight
            category_counts[predicted] += 1

        # Household compliance excludes records that cannot be fairly evaluated.
        if household_id:
            if classification_status == "CLASSIFIED" and reported_standard:
                household_stats[household_id]["total"] += 1
                if segregation_status == "Correct":
                    household_stats[household_id]["correct"] += 1
                else:
                    household_stats[household_id]["incorrect"] += 1
            elif classification_status in {"MIXED", "UNKNOWN"} or not reported_standard:
                household_stats[household_id]["review"] += 1

    return audited, household_stats, category_weights, category_counts


def write_csv(filename, fieldnames, rows):
    """Write rows to a CSV file."""
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate_reports(audited, household_stats, category_weights, category_counts):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    audit_fields = [
        "household_id",
        "date",
        "item_description",
        "reported_category",
        "identified_category",
        "weight_kg",
        "segregation_status",
        "flags",
    ]
    write_csv(os.path.join(OUTPUT_DIR, "audit_results.csv"), audit_fields, audited)

    household_rows = []
    for household, stats in sorted(household_stats.items()):
        total = stats["total"]
        compliance = (stats["correct"] / total * 100) if total else 0.0
        household_rows.append(
            {
                "household_id": household,
                "evaluated_entries": total,
                "correct_entries": stats["correct"],
                "incorrect_entries": stats["incorrect"],
                "manual_review_entries": stats["review"],
                "compliance_percent": f"{compliance:.2f}",
            }
        )

    write_csv(
        os.path.join(OUTPUT_DIR, "household_compliance.csv"),
        [
            "household_id",
            "evaluated_entries",
            "correct_entries",
            "incorrect_entries",
            "manual_review_entries",
            "compliance_percent",
        ],
        household_rows,
    )

    category_rows = []
    for category in sorted(category_weights):
        category_rows.append(
            {
                "category": category,
                "number_of_entries": category_counts[category],
                "total_weight_kg": f"{category_weights[category]:.2f}",
                "recyclable": "Yes" if category in RECYCLABLE_CATEGORIES else "No",
            }
        )

    write_csv(
        os.path.join(OUTPUT_DIR, "category_totals.csv"),
        ["category", "number_of_entries", "total_weight_kg", "recyclable"],
        category_rows,
    )

    recyclable_weight = sum(
        weight
        for category, weight in category_weights.items()
        if category in RECYCLABLE_CATEGORIES
    )
    total_classified_weight = sum(category_weights.values())
    flagged_count = sum(1 for row in audited if row["flags"] != "None")

    with open(os.path.join(OUTPUT_DIR, "summary.txt"), "w", encoding="utf-8") as file:
        file.write("SMART WASTE SEGREGATION AUDIT SUMMARY\n")
        file.write("-------------------------------------\n")
        file.write(f"Total input entries: {len(audited)}\n")
        file.write(f"Entries flagged for attention: {flagged_count}\n")
        file.write(f"Classified waste weight: {total_classified_weight:.2f} kg\n")
        file.write(f"Recyclable material weight: {recyclable_weight:.2f} kg\n")
        file.write("\nNote: Duplicate entries are excluded from category totals.\n")
        file.write("Mixed/unknown items are sent for manual review.\n")
        file.write(
            "Compliance is calculated only from classifiable entries with a known reported category.\n"
        )


def main():
    try:
        records = read_csv_file(INPUT_FILE)
        audited, household_stats, category_weights, category_counts = audit_records(
            records
        )
        generate_reports(audited, household_stats, category_weights, category_counts)

        print("Smart Waste Segregation Audit completed successfully!")
        print(f"Input records processed: {len(records)}")
        print(f"Output files are available in the '{OUTPUT_DIR}' folder.")
        print("1. audit_results.csv")
        print("2. household_compliance.csv")
        print("3. category_totals.csv")
        print("4. summary.txt")

    except FileNotFoundError:
        print(
            f"Error: '{INPUT_FILE}' not found. Keep it in the same folder as this program."
        )
    except ValueError as error:
        print("Input error:", error)


if __name__ == "__main__":
    main()
