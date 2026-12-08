
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation


REQUIRED_FIELDS = [
    "invoice_number",
    "vendor",
    "invoice_date",
    "currency",
    "subtotal",
    "tax",
    "total"
]


def is_missing(value):
    if value is None:
        return True

    return value.strip().lower() in {
        "",
        "-",
        "n/a",
        "none",
        "null",
        "[not supplied]",
        "not supplied"
    }


def normalize_date(value):
    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y"
    ]

    for date_format in formats:
        try:
            return datetime.strptime(
                value.strip(),
                date_format
            ).date().isoformat()

        except ValueError:
            continue

    raise ValueError("Invalid or ambiguous date")


def normalize_amount(value):
    value = value.strip()

    pattern = (
        r"(?:[0-9]+|[0-9]{1,3}"
        r"(?:,[0-9]{3})+)"
        r"(?:\.[0-9]{1,2})?"
    )

    if not re.fullmatch(pattern, value):
        raise ValueError("Invalid or ambiguous amount")

    try:
        amount = Decimal(value.replace(",", ""))

        if amount > Decimal("999999999999.99"):
            raise ValueError("Amount exceeds supported range")

        return amount.quantize(Decimal("0.01"))

    except InvalidOperation:
        raise ValueError("Invalid monetary value")


def validate_invoice(invoice, parse_errors=None):
    errors = list(parse_errors or [])
    normalized = {}

    for field in REQUIRED_FIELDS:
        value = invoice.get(field)

        if is_missing(value):
            errors.append(f"Missing required field: {field}")
            normalized[field] = None
            continue

        try:
            if field == "invoice_date":
                normalized[field] = normalize_date(value)

            elif field in ("subtotal", "tax", "total"):
                normalized[field] = normalize_amount(value)

            elif field == "invoice_number":
                number = value.strip().upper()

                if not re.fullmatch(
                    r"[A-Z0-9][A-Z0-9/_-]*", number
                ):
                    raise ValueError("Invalid invoice number")

                normalized[field] = number

            elif field == "currency":
                currency = value.strip().upper()

                if not re.fullmatch(r"[A-Z]{3}", currency):
                    raise ValueError("Invalid currency format")

                normalized[field] = currency

            elif field == "vendor":
                vendor = " ".join(value.split()).upper()

                if "?" in vendor or not any(
                    char.isalnum() for char in vendor
                ):
                    raise ValueError("Ambiguous vendor name")

                normalized[field] = vendor

        except ValueError as error:
            normalized[field] = None
            errors.append(f"{field}: {error}")

    subtotal = normalized.get("subtotal")
    tax = normalized.get("tax")
    total = normalized.get("total")

    if all(value is not None for value in (
        subtotal, tax, total
    )):
        if subtotal + tax != total:
            errors.append(
                "Subtotal plus tax does not equal total"
            )

    return {
        "status": "needs_review" if errors else "valid",
        "record": normalized,
        "review_reasons": errors
    }
