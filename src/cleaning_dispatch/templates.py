"""
Cleaning checklist templates, one per property size. In production
these are swapped for the client's own WhatsApp-approved message
templates (required for the Cloud API's business-initiated messages);
these are illustrative placeholders following the same structure.

Note: in a real deployment these would be localized to the staff's
working language (e.g. French, for a team based in Senegal) — kept
in English here to match the rest of the codebase.
"""

from __future__ import annotations

from src.models import PropertySize

_CHECKLISTS: dict[PropertySize, list[str]] = {
    PropertySize.STUDIO: [
        "Make the bed and change the linens",
        "Clean the bathroom and kitchen",
        "Take out the trash",
        "Check water, electricity, wifi",
    ],
    PropertySize.APARTMENT: [
        "Make all beds and change the linens",
        "Clean bathrooms, kitchen, living room",
        "Vacuum / mop the floors",
        "Take out the trash",
        "Check water, electricity, wifi, air conditioning",
    ],
    PropertySize.LARGE_HOUSE: [
        "Make all 4 bedrooms and change all linens",
        "Clean the 3+ bathrooms",
        "Clean kitchen, living room, terrace/garden",
        "Vacuum / mop all floors",
        "Check the pool, if applicable",
        "Take out the trash",
        "Check water, electricity, wifi, air conditioning, gates",
    ],
}


def build_cleaning_message(property_name: str, checkout_date_str: str, size: PropertySize) -> str:
    tasks = _CHECKLISTS[size]
    task_lines = "\n".join(f"☐ {task}" for task in tasks)
    return (
        f"🧹 *Cleaning to schedule — {property_name}*\n"
        f"Check-out: {checkout_date_str}\n\n"
        f"{task_lines}\n\n"
        f"Please confirm the cleaning has started by replying ✅ to this message."
    )
