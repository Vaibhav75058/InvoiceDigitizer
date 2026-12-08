
import sqlite3
import hashlib
from pathlib import Path
from decimal import Decimal


BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "database" / "invoices.db"

SCHEMA_PATH = BASE_DIR / "schema.sql"


def initialize_database(db_path=DB_PATH):
    db_path = Path(db_path)

    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(db_path)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    try:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        connection.executescript(schema)
        connection.commit()

    except Exception:
        connection.close()
        raise

    return connection


def amount_to_paise(amount):
    return int(Decimal(str(amount)) * 100)


def calculate_file_hash(file_path):
    file_content = Path(file_path).read_bytes()

    return hashlib.sha256(file_content).hexdigest()


def store_invoice(
    connection,
    record,
    source_filename,
    raw_text,
    source_hash
):
    values = (
        record["invoice_number"],
        record["vendor"],
        record["invoice_date"],
        record["currency"],
        amount_to_paise(record["subtotal"]),
        amount_to_paise(record["tax"]),
        amount_to_paise(record["total"])
    )

    with connection:

        cursor = connection.execute(
            """
            INSERT INTO invoices (
                invoice_number,
                vendor,
                invoice_date,
                currency,
                subtotal_paise,
                tax_paise,
                total_paise
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(vendor, invoice_number)
            DO NOTHING
            """,
            values
        )

        inserted = cursor.rowcount == 1

        existing = connection.execute(
            """
            SELECT * FROM invoices
            WHERE vendor = ?
            AND invoice_number = ?
            """,
            (record["vendor"], record["invoice_number"])
        ).fetchone()

        invoice_id = existing["id"]

        review_reasons = []

        if inserted:
            status = "inserted"
            scan_status = "inserted"

        else:
            existing_values = (
                existing["invoice_number"],
                existing["vendor"],
                existing["invoice_date"],
                existing["currency"],
                existing["subtotal_paise"],
                existing["tax_paise"],
                existing["total_paise"]
            )

            if existing_values == values:
                status = "duplicate"
                scan_status = "duplicate"

            else:
                status = "needs_review"
                scan_status = "conflict"

                review_reasons.append(
                    "Existing invoice has conflicting values"
                )

        connection.execute(
            """
            INSERT INTO invoice_scans (
                invoice_id,
                source_filename,
                source_hash,
                raw_text,
                scan_status
            )
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(
                invoice_id,
                source_filename,
                source_hash
            )
            DO NOTHING
            """,
            (
                invoice_id,
                source_filename,
                source_hash,
                raw_text,
                scan_status
            )
        )

    return {
        "status": status,
        "invoice_id": invoice_id,
        "review_reasons": review_reasons
    }


def get_all_invoices(connection):
    rows = connection.execute(
        "SELECT * FROM invoices ORDER BY id"
    ).fetchall()

    return [dict(row) for row in rows]


def get_all_scans(connection):
    rows = connection.execute(
        """
        SELECT
            invoice_scans.id,
            invoices.invoice_number,
            invoice_scans.source_filename,
            invoice_scans.scan_status

        FROM invoice_scans

        JOIN invoices
        ON invoice_scans.invoice_id = invoices.id

        ORDER BY invoice_scans.id
        """
    ).fetchall()

    return [dict(row) for row in rows]


if __name__ == "__main__":
    connection = initialize_database()

    print("Database initialized successfully")
    print("Database location:", DB_PATH)

    connection.close()
