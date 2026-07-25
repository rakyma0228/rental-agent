"""
Turns a Reservation + Property into the exact row shape expected by
the Google Sheets financial report, including the management
commission and owner net payout.
"""

from __future__ import annotations

from src.models import Property, Reservation


def compute_commission(reservation: Reservation, prop: Property) -> float:
    return round(reservation.gross_revenue * prop.commission_rate, 2)


def compute_owner_net_payout(reservation: Reservation, prop: Property) -> float:
    commission = compute_commission(reservation, prop)
    return round(reservation.gross_revenue - commission - prop.base_cleaning_cost, 2)


def build_financial_row(reservation: Reservation, prop: Property) -> dict:
    commission = compute_commission(reservation, prop)
    return {
        "reservation_id": reservation.reservation_id,
        "property_id": prop.property_id,
        "property_name": prop.name,
        "owner_name": prop.owner_name,
        "source": reservation.source.value,
        "check_in": reservation.check_in.isoformat(),
        "check_out": reservation.check_out.isoformat(),
        "nights": reservation.nights,
        "gross_revenue": reservation.gross_revenue,
        "commission_rate": prop.commission_rate,
        "commission_amount": commission,
        "cleaning_cost": prop.base_cleaning_cost,
        "owner_net_payout": compute_owner_net_payout(reservation, prop),
    }
