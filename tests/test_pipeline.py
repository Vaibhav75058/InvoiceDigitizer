
import json
import ocr

from main import run_pipeline


def test_failed_image_does_not_stop_pipeline(
    tmp_path, monkeypatch
):

    input_dir = tmp_path / "input"
    output_dir = tmp_path / "output"
    db_path = tmp_path / "test.db"

    input_dir.mkdir()

    (input_dir / "01-corrupted.png").write_bytes(
        b"invalid image"
    )

    (input_dir / "02-valid.png").write_bytes(
        b"test image data"
    )

    valid_text = """
Invoice: TNM-101
Vendor: Acme Office Supplies
Date: 2026-10-01
Currency: INR
Subtotal: 1200.50
Tax: 216.09
Total: 1416.59
"""

    def mock_extract_text(image_path):

        if image_path.name == "01-corrupted.png":
            raise ValueError("Corrupted image")

        return valid_text

    monkeypatch.setattr(
        ocr,
        "extract_text",
        mock_extract_text
    )

    summary = run_pipeline(
        input_dir,
        output_dir,
        db_path
    )

    assert summary["total_images"] == 2
    assert summary["inserted"] == 1
    assert summary["failed"] == 1
    assert summary["database_invoices"] == 1

    report_path = output_dir / "report.json"

    assert report_path.exists()

    report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    assert len(report["records"]) == 2
    assert len(report["needs_review"]) == 1

    assert (
        report["needs_review"][0]["source_filename"]
        == "01-corrupted.png"
    )
