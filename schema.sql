
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT NOT NULL,
    vendor TEXT NOT NULL,
    invoice_date TEXT NOT NULL,
    currency TEXT NOT NULL,
    subtotal_paise INTEGER NOT NULL CHECK(subtotal_paise >= 0),
    tax_paise INTEGER NOT NULL CHECK(tax_paise >= 0),
    total_paise INTEGER NOT NULL CHECK(total_paise >= 0),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(vendor, invoice_number),

    CHECK(subtotal_paise + tax_paise = total_paise)
);


CREATE TABLE IF NOT EXISTS invoice_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL,
    source_filename TEXT NOT NULL,
    source_hash TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    scan_status TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY(invoice_id) REFERENCES invoices(id),

    UNIQUE(invoice_id, source_filename, source_hash),

    CHECK(scan_status IN ('inserted', 'duplicate', 'conflict'))
);
