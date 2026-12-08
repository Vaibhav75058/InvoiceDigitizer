
from decimal import Decimal

from parser import parse_invoice
from validator import validate_invoice


VALID_TEXT = """
Invoice: TNM-101
Vendor: Acme Office Supplies
Date: 2026-10-01
Currency: INR
Subtotal: 1200.50
Tax: 216.09
Total: 1416.59
"""


def test_valid_invoice():

    extracted, errors = parse_invoice(VALID_TEXT)

    result = validate_invoice(extracted, errors)

    record = result["record"]

    assert result["status"] == "valid"
    assert result["review_reasons"] == []

    assert record["invoice_number"] == "TNM-101"
    assert record["vendor"] == "ACME OFFICE SUPPLIES"
    assert record["invoice_date"] == "2026-10-01"
    assert record["currency"] == "INR"

    assert record["subtotal"] == Decimal("1200.50")
    assert record["tax"] == Decimal("216.09")
    assert record["total"] == Decimal("1416.59")


def test_normalization():

    text = """
Invoice: tnm-101
Vendor: acme office supplies
Date: 01/10/2026
Currency: inr
Subtotal: 1,200.50
Tax: 216.09
Total: 1,416.59
"""

    extracted, errors = parse_invoice(text)

    result = validate_invoice(extracted, errors)

    assert result["status"] == "valid"

    record = result["record"]

    assert record["invoice_number"] == "TNM-101"
    assert record["vendor"] == "ACME OFFICE SUPPLIES"
    assert record["invoice_date"] == "2026-10-01"
    assert record["currency"] == "INR"
    assert record["total"] == Decimal("1416.59")


def test_incomplete_invoice():

    text = """
Invoice: TNM-103
Vendor: Gamma Paper Co
Currency: INR
Subtotal: 1000.00
Tax: 180.00
Total: 11?0.00
"""

    extracted, errors = parse_invoice(text)

    result = validate_invoice(extracted, errors)

    assert result["status"] == "needs_review"

    assert result["record"]["invoice_date"] is None
    assert result["record"]["total"] is None

    assert any(
        "invoice_date" in reason
        for reason in result["review_reasons"]
    )

    assert any(
        "total" in reason
        for reason in result["review_reasons"]
    )


def test_incorrect_total():

    text = VALID_TEXT.replace(
        "Total: 1416.59",
        "Total: 1500.00"
    )

    extracted, errors = parse_invoice(text)

    result = validate_invoice(extracted, errors)

    assert result["status"] == "needs_review"

    assert (
        "Subtotal plus tax does not equal total"
        in result["review_reasons"]
    )
