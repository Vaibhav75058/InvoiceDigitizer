
import pytest

from decimal import Decimal

from database import (
    initialize_database,
    store_invoice,
    get_all_invoices,
    get_all_scans
)


@pytest.fixture
def connection(tmp_path):

    db_path = tmp_path / "test_invoices.db"

    conn = initialize_database(db_path)

    yield conn

    conn.close()


@pytest.fixture
def valid_record():

    return {
        "invoice_number": "TNM-101",
        "vendor": "ACME OFFICE SUPPLIES",
        "invoice_date": "2026-10-01",
        "currency": "INR",
        "subtotal": Decimal("1200.50"),
        "tax": Decimal("216.09"),
        "total": Decimal("1416.59")
    }


def test_duplicate_invoice(connection, valid_record):

    first = store_invoice(
        connection,
        valid_record,
        "invoice-101.png",
        "Original OCR text",
        "hash-original"
    )

    second = store_invoice(
        connection,
        valid_record,
        "invoice-101-copy.png",
        "Duplicate OCR text",
        "hash-copy"
    )

    assert first["status"] == "inserted"
    assert second["status"] == "duplicate"

    assert first["invoice_id"] == second["invoice_id"]

    assert len(get_all_invoices(connection)) == 1
    assert len(get_all_scans(connection)) == 2

    invoice = get_all_invoices(connection)[0]

    assert invoice["total_paise"] == 141659


def test_repeated_import(connection, valid_record):

    for _ in range(3):

        store_invoice(
            connection,
            valid_record,
            "invoice-101.png",
            "Original OCR text",
            "same-hash"
        )

    assert len(get_all_invoices(connection)) == 1
    assert len(get_all_scans(connection)) == 1


def test_conflicting_invoice(connection, valid_record):

    store_invoice(
        connection,
        valid_record,
        "invoice-101.png",
        "Original OCR text",
        "hash-original"
    )

    conflicting_record = valid_record.copy()

    conflicting_record["subtotal"] = Decimal("1300.50")
    conflicting_record["total"] = Decimal("1516.59")

    result = store_invoice(
        connection,
        conflicting_record,
        "invoice-conflict.png",
        "Conflicting OCR text",
        "hash-conflict"
    )

    assert result["status"] == "needs_review"

    assert result["review_reasons"]

    invoices = get_all_invoices(connection)
    scans = get_all_scans(connection)

    assert len(invoices) == 1
    assert invoices[0]["total_paise"] == 141659

    assert len(scans) == 2
    assert scans[-1]["scan_status"] == "conflict"
