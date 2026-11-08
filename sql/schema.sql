-- PostgreSQL target model; the app can create the reporting table on save.
CREATE TABLE IF NOT EXISTS procurement_purchases (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_no TEXT,
    po_number TEXT,
    invoice_date DATE NOT NULL,
    supplier TEXT NOT NULL,
    supplier_raw TEXT,
    product_description TEXT NOT NULL,
    category TEXT NOT NULL,
    quantity NUMERIC(18, 3) NOT NULL,
    unit TEXT,
    unit_price NUMERIC(18, 4) NOT NULL,
    currency CHAR(3) NOT NULL,
    fx_to_usd NUMERIC(12, 6) NOT NULL,
    spend_usd NUMERIC(18, 2) NOT NULL,
    year_month CHAR(7) NOT NULL,
    year SMALLINT
);
CREATE INDEX IF NOT EXISTS ix_procurement_date ON procurement_purchases (invoice_date);
CREATE INDEX IF NOT EXISTS ix_procurement_supplier ON procurement_purchases (supplier);
CREATE INDEX IF NOT EXISTS ix_procurement_category ON procurement_purchases (category);
