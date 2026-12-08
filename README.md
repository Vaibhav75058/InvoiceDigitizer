
# InvoiceDigitizer

A Python-based invoice digitization CLI that extracts
invoice information from images using local OCR, validates
financial data, stores unique records in SQLite, and
generates structured JSON review reports.

## Features

- Local OCR using Tesseract
- Automatic PNG image processing
- Image preprocessing using Pillow
- Regex-based invoice field extraction
- Date, vendor and amount normalization
- Decimal-based financial validation
- SQLite database integration
- Duplicate and conflict detection
- Source scan traceability using SHA-256
- JSON reports with review reasons
- Per-image error handling
- Eight automated tests using Pytest

## Technology Stack

- Python 3
- Tesseract OCR
- Pytesseract
- Pillow
- SQLite
- Pytest
- Argparse

## Project Structure

```text
InvoiceDigitizer/
├── input/
├── output/
│   └── raw_text/
├── database/
├── tests/
│   ├── test_validation.py
│   ├── test_database.py
│   └── test_pipeline.py
├── main.py
├── ocr.py
├── parser.py
├── validator.py
├── database.py
├── schema.sql
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation

### 1. Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install Python dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Install Tesseract OCR on Windows

```powershell
winget install --id UB-Mannheim.TesseractOCR -e
```

Alternatively, download the Windows installer from:

https://github.com/UB-Mannheim/tesseract/wiki

Add Tesseract to the current terminal PATH if necessary:

```powershell
$env:Path += ";C:\Program Files\Tesseract-OCR"
```

Verify installation:

```powershell
tesseract --version
python -c "import pytesseract; print(pytesseract.get_tesseract_version())"
```

On Linux or macOS, install Tesseract through the
appropriate package manager and ensure it is on PATH.

## Usage

Place the supplied invoice PNG images inside the
input directory.

Run the application:

```powershell
python main.py --input input --output output --db database/invoices.db
```

Alternatively, use the default paths:

```powershell
python main.py
```

View available arguments:

```powershell
python main.py --help
```

## Processing Workflow

1. Discover invoice images.
2. Apply grayscale and contrast preprocessing.
3. Extract text using Tesseract OCR.
4. Preserve raw OCR text.
5. Extract structured fields using Regex.
6. Normalize and validate invoice data.
7. Insert unique valid invoices into SQLite.
8. Detect duplicates and conflicting values.
9. Generate a JSON processing report.

## Extracted Fields

- Invoice number
- Vendor
- Invoice date
- Currency
- Subtotal
- Tax
- Total

## Validation Rules

- All seven required fields must be present.
- Dates are normalized to YYYY-MM-DD.
- Monetary values are processed using Decimal.
- Subtotal plus tax must equal total.
- Missing, invalid or ambiguous values require review.
- Uncertain financial values are not guessed.

## Database Design

The database contains two tables:

### invoices

Stores unique, validated invoice records.

### invoice_scans

Stores source filenames, raw OCR text, SHA-256 file
hashes and references to validated invoices.

Monetary values are stored as integer minor units
(paise for INR) to avoid floating-point precision errors.

## Duplicate Detection

The duplicate key is a combination of normalized
vendor name and invoice number.

A database-level UNIQUE constraint prevents duplicate
invoice records.

Equivalent scans are linked to the existing invoice.
Conflicting values are flagged for review instead of
overwriting stored financial information.

Repeated imports do not create additional invoice
records or identical source scan entries.

## Generated Output

- output/raw_text/: Extracted OCR text
- output/report.json: Latest processing report
- output/first_import.json: Initial import report
- output/second_import.json: Repeated import report
- output/test_report.txt: Automated test results

## Expected Results

| Metric | First Import | Second Import |
|---|---:|---:|
| Images processed | 4 | 4 |
| Inserted | 2 | 0 |
| Duplicates | 1 | 3 |
| Needs review | 1 | 1 |
| Failed | 0 | 0 |
| Unique database invoices | 2 | 2 |
| Source scans | 3 | 3 |

The first import results assume an empty database.

## Automated Testing

Run all tests:

```powershell
python -m pytest tests/ -v
```

The test suite covers:

1. Valid invoice extraction and validation
2. Field normalization
3. Incomplete and ambiguous invoices
4. Incorrect invoice totals
5. Duplicate detection
6. Repeated imports
7. Conflicting invoice values
8. Processing continuity after an OCR failure

Tests use temporary databases and controlled OCR text
where appropriate.

## Assumptions

- Input images follow the supplied invoice layout.
- The application processes English-language PNG images.
- Slash-separated dates use DD/MM/YYYY format.
- Invoice numbers are unique within each vendor.
- Supported currencies use two decimal places.
- Monetary values are non-negative.

## Limitations

- The parser is designed for the supplied invoice format.
- OCR errors may require manual verification.
- Arbitrary invoice layouts are not fully supported.
- Currency codes are checked for format, not against
  the complete ISO currency registry.
- Automatic retries and a human correction interface
  are not implemented.
- Reports contain the latest processing run unless
  manually archived.

## Future Improvements

- Add a human review workflow for flagged records.
- Allow corrected fields to be revalidated before
  inserting them into the database.
- Add configurable OCR retry strategies and confidence
  checks in the OCR module.
- Support additional invoice layouts and image formats.
- Introduce detailed application logging.

## AI Usage Disclosure

ChatGPT was used for implementation guidance, code
drafting, explanations, test design and documentation.

The application was developed and executed locally.
No paid OCR or external AI API is required at runtime.

## Time Spent

Actual time spent: [ENTER YOUR ACTUAL TIME]

Unfinished parts: [ENTER ANY UNFINISHED REQUIREMENTS,
OR STATE NONE IF ALL REQUIRED WORK IS COMPLETE]

## Author

Vaibhav Jha

Junior Python Developer Screening Assignment
The Night Marketer
