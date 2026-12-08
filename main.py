
import argparse
import json

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

from ocr import process_images
from parser import parse_invoice
from validator import validate_invoice

from database import (
    initialize_database,
    store_invoice,
    calculate_file_hash,
    get_all_invoices,
    get_all_scans,
    DB_PATH
)


def generate_report(results, summary, output_dir):

    report = {
        "project": "InvoiceDigitizer",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "summary": summary,
        "records": results,

        "needs_review": [
            record for record in results
            if record["status"] in ("needs_review", "failed")
        ]
    }

    report_path = Path(output_dir) / "report.json"

    report_path.write_text(
        json.dumps(
            report,
            indent=4,
            default=str,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    return report_path


def run_pipeline(input_dir, output_dir, db_path):

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    if not input_dir.is_dir():
        raise FileNotFoundError(
            f"Input directory not found: {input_dir}"
        )

    output_dir.mkdir(parents=True, exist_ok=True)

    raw_text_dir = output_dir / "raw_text"

    results = []

    summary = {
        "total_images": 0,
        "inserted": 0,
        "duplicate": 0,
        "needs_review": 0,
        "failed": 0
    }

    with closing(
        initialize_database(db_path)
    ) as connection:

        ocr_results = process_images(
            input_dir,
            raw_text_dir
        )

        summary["total_images"] = len(ocr_results)

        print("\n===== INVOICE DIGITIZER =====\n")

        for item in ocr_results:

            result = {
                "source_filename": item["source_filename"],
                "raw_text": item["raw_text"],
                "raw_text_path": item["raw_text_path"],
                "extracted_fields": None,
                "record": None,
                "validation_status": "not_validated",
                "status": None,
                "invoice_id": None,
                "review_reasons": []
            }

            try:

                if item["status"] == "failed":
                    result["status"] = "failed"
                    result["review_reasons"].append(
                        item["error"]
                    )

                else:

                    extracted, errors = parse_invoice(
                        item["raw_text"]
                    )

                    result["extracted_fields"] = extracted

                    validation = validate_invoice(
                        extracted,
                        errors
                    )

                    result["record"] = validation["record"]

                    result["validation_status"] = (
                        validation["status"]
                    )

                    result["review_reasons"] = (
                        validation["review_reasons"]
                    )

                    if validation["status"] == "needs_review":

                        result["status"] = "needs_review"

                    else:

                        source_path = (
                            input_dir /
                            item["source_filename"]
                        )

                        db_result = store_invoice(
                            connection,
                            validation["record"],
                            item["source_filename"],
                            item["raw_text"],
                            calculate_file_hash(source_path)
                        )

                        result["status"] = db_result["status"]

                        result["invoice_id"] = (
                            db_result["invoice_id"]
                        )

                        result["review_reasons"] = (
                            db_result["review_reasons"]
                        )

            except Exception as error:

                result["status"] = "failed"

                result["review_reasons"].append(
                    str(error)
                )

            summary[result["status"]] += 1

            results.append(result)

            print(
                f'{result["source_filename"]}: '
                f'{result["status"].upper()}'
            )

        summary["database_invoices"] = len(
            get_all_invoices(connection)
        )

        summary["database_scans"] = len(
            get_all_scans(connection)
        )

    report_path = generate_report(
        results,
        summary,
        output_dir
    )

    print("\n===== PROCESSING SUMMARY =====\n")

    for key, value in summary.items():

        label = key.replace("_", " ").title()

        print(f"{label}: {value}")

    print("\nReport saved:", report_path)
    print("Database:", db_path)

    return summary


def main():

    cli = argparse.ArgumentParser(
        description="Invoice Digitization System"
    )

    cli.add_argument(
        "--input",
        default="input",
        help="Directory containing invoice images"
    )

    cli.add_argument(
        "--output",
        default="output",
        help="Directory for generated reports"
    )

    cli.add_argument(
        "--db",
        default=str(DB_PATH),
        help="SQLite database file path"
    )

    args = cli.parse_args()

    try:

        run_pipeline(
            args.input,
            args.output,
            args.db
        )

    except Exception as error:

        cli.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
