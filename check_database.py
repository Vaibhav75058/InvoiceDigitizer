from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
from parser import parse_invoice
from validator import validate_invoice

from database import (
    initialize_database,
    store_invoice,
    calculate_file_hash,
    get_all_invoices,
    get_all_scans
)


def run_import(connection):
    counts = {
        "inserted": 0,
        "duplicate": 0,
        "needs_review": 0
    }

    for file in sorted(Path("output/raw_text").glob("*.txt")):

        raw_text = file.read_text(encoding="utf-8")

        extracted, errors = parse_invoice(raw_text)

        result = validate_invoice(extracted, errors)

        source_file = Path("input") / f"{file.stem}.png"

        if result["status"] == "needs_review":
            status = "needs_review"

        else:
            db_result = store_invoice(
                connection,
                result["record"],
                source_file.name,
                raw_text,
                calculate_file_hash(source_file)
            )

            status = db_result["status"]

        counts[status] += 1

        print(f"{source_file.name}: {status.upper()}")

    return counts


with TemporaryDirectory() as temp_dir:

    db_path = Path(temp_dir) / "test_invoices.db"

    with closing(initialize_database(db_path)) as connection:

        print("\n===== FIRST IMPORT =====\n")

        first = run_import(connection)

        print("\nInserted:", first["inserted"])
        print("Duplicates:", first["duplicate"])
        print("Needs Review:", first["needs_review"])

        print("\n===== SECOND IMPORT =====\n")

        second = run_import(connection)

        print("\nInserted:", second["inserted"])
        print("Duplicates:", second["duplicate"])
        print("Needs Review:", second["needs_review"])

        invoices = get_all_invoices(connection)
        scans = get_all_scans(connection)

        print("\n===== DATABASE RECORDS =====\n")

        for invoice in invoices:
            print(
                invoice["invoice_number"],
                invoice["vendor"],
                invoice["total_paise"]
            )

        print("\n===== SOURCE SCANS =====\n")

        for scan in scans:
            print(
                scan["invoice_number"],
                scan["source_filename"],
                scan["scan_status"]
            )

        print("\nUnique Invoices:", len(invoices))
        print("Source Scans:", len(scans))

        assert first == {
            "inserted": 2,
            "duplicate": 1,
            "needs_review": 1
        }

        assert second == {
            "inserted": 0,
            "duplicate": 3,
            "needs_review": 1
        }

        assert len(invoices) == 2
        assert len(scans) == 3

        print("\nAll Database Checks Passed")
