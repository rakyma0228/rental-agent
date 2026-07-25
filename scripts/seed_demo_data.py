"""
Generates/loads a realistic 95-property demo dataset so the whole
pipeline (sync -> intake -> cleaning dispatch -> financial reporting)
can be exercised end to end without any real client data.

Run directly to (re)write data/properties_sample.csv:
    python -m scripts.seed_demo_data
"""

from __future__ import annotations

import csv
from pathlib import Path

from src.models import Property, PropertySize

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "properties_sample.csv"

_SIZE_CYCLE = [PropertySize.STUDIO, PropertySize.APARTMENT, PropertySize.LARGE_HOUSE]
_SIZE_PROFILE = {
    PropertySize.STUDIO: {"bedrooms": 0, "commission": 0.15, "cleaning_cost": 15000},
    PropertySize.APARTMENT: {"bedrooms": 2, "commission": 0.18, "cleaning_cost": 25000},
    PropertySize.LARGE_HOUSE: {"bedrooms": 4, "commission": 0.20, "cleaning_cost": 45000},
}


def generate_demo_properties(count: int = 95) -> list[Property]:
    properties = []
    for i in range(1, count + 1):
        size = _SIZE_CYCLE[i % 3]
        profile = _SIZE_PROFILE[size]
        properties.append(
            Property(
                property_id=f"RFC-{i:03d}",
                name=f"Rent for Comfort — {size.value.replace('_', ' ').title()} #{i}",
                size=size,
                bedrooms=profile["bedrooms"],
                commission_rate=profile["commission"],
                base_cleaning_cost=profile["cleaning_cost"],
                whatsapp_staff_group_id=f"+221770000{i:03d}",
                owner_name=f"Owner {i}",
                owner_email=f"owner{i}@example.com",
            )
        )
    return properties


def write_csv(properties: list[Property]) -> None:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["property_id", "name", "size", "bedrooms", "commission_rate",
             "base_cleaning_cost", "whatsapp_staff_group_id", "owner_name", "owner_email"]
        )
        for p in properties:
            writer.writerow(
                [p.property_id, p.name, p.size.value, p.bedrooms, p.commission_rate,
                 p.base_cleaning_cost, p.whatsapp_staff_group_id, p.owner_name, p.owner_email]
            )


def load_demo_properties() -> dict[str, Property]:
    """Loads from CSV if present, otherwise generates in-memory."""
    if not CSV_PATH.exists():
        return {p.property_id: p for p in generate_demo_properties()}

    properties = {}
    with CSV_PATH.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            prop = Property(
                property_id=row["property_id"],
                name=row["name"],
                size=PropertySize(row["size"]),
                bedrooms=int(row["bedrooms"]),
                commission_rate=float(row["commission_rate"]),
                base_cleaning_cost=float(row["base_cleaning_cost"]),
                whatsapp_staff_group_id=row["whatsapp_staff_group_id"],
                owner_name=row["owner_name"],
                owner_email=row["owner_email"],
            )
            properties[prop.property_id] = prop
    return properties


if __name__ == "__main__":
    write_csv(generate_demo_properties())
    print(f"Wrote 95 demo properties to {CSV_PATH}")
