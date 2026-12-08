
import re


FIELD_LABELS = {
    "invoice_number": "Invoice",
    "vendor": "Vendor",
    "invoice_date": "Date",
    "currency": "Currency",
    "subtotal": "Subtotal",
    "tax": "Tax",
    "total": "Total"
}


def parse_invoice(raw_text):
    invoice = {}
    errors = []

    for field, label in FIELD_LABELS.items():
        pattern = rf"^[ \t]*{label}[ \t]*:[ \t]*(.*)$"

        matches = re.findall(
            pattern,
            raw_text,
            re.IGNORECASE | re.MULTILINE
        )

        if len(matches) == 1:
            invoice[field] = matches[0].strip()

        elif len(matches) > 1:
            invoice[field] = None
            errors.append(f"Multiple values found for {field}")

        else:
            invoice[field] = None

    return invoice, errors
