from datetime import date

from src.financial_reporting.commission_calculator import build_financial_row, compute_commission
from src.models import BookingSource, Property, PropertySize, Reservation


def _sample_property() -> Property:
    return Property(
        property_id="RFC-010",
        name="Large House #10",
        size=PropertySize.LARGE_HOUSE,
        bedrooms=4,
        commission_rate=0.20,
        base_cleaning_cost=45000,
        whatsapp_staff_group_id="+221770000010",
        owner_name="Fatou Diop",
        owner_email="fatou@example.com",
    )


def _sample_reservation() -> Reservation:
    return Reservation(
        reservation_id="airbnb-xyz",
        property_id="RFC-010",
        guest_name="John Doe",
        check_in=date(2026, 7, 10),
        check_out=date(2026, 7, 15),
        source=BookingSource.AIRBNB,
        nightly_rate=100000,
        nights=5,
    )


def test_gross_revenue_is_nightly_rate_times_nights():
    reservation = _sample_reservation()
    assert reservation.gross_revenue == 500000


def test_commission_is_percentage_of_gross_revenue():
    reservation = _sample_reservation()
    prop = _sample_property()
    assert compute_commission(reservation, prop) == 100000  # 20% of 500,000


def test_financial_row_has_all_expected_fields():
    row = build_financial_row(_sample_reservation(), _sample_property())
    assert row["commission_amount"] == 100000
    assert row["cleaning_cost"] == 45000
    assert row["owner_net_payout"] == 500000 - 100000 - 45000
    assert row["property_name"] == "Large House #10"
