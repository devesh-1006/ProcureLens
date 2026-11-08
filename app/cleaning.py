from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

COLUMN_ALIASES = {
    "invoice_no": ["invoice no", "invoice number", "invoice", "inv no"],
    "po_number": ["po number", "po no", "purchase order", "purchase order no"],
    "invoice_date": ["invoice date", "date", "purchase date", "transaction date"],
    "supplier": ["supplier", "vendor", "supplier name", "vendor name"],
    "product_description": ["product description", "description", "item description", "product", "item"],
    "category": ["category", "product category", "spend category"],
    "quantity": ["quantity", "qty", "units"],
    "unit": ["unit", "uom", "unit of measure"],
    "unit_price": ["unit price", "price", "rate", "price per unit"],
    "currency": ["currency", "currency code", "curr"],
}

SUPPLIER_CANONICAL = {
    "northstar industrial supply": "Northstar Industrial Supply",
    "northstar industrial": "Northstar Industrial Supply",
    "apex office solutions": "Apex Office Solutions",
    "apex office": "Apex Office Solutions",
    "evergreen packaging co": "Evergreen Packaging Co.",
    "evergreen pack": "Evergreen Packaging Co.",
    "metrotech components": "MetroTech Components",
    "metro tech": "MetroTech Components",
    "bluepeak safety tools": "BluePeak Safety & Tools",
    "blue peak safety": "BluePeak Safety & Tools",
    "summit facilities group": "Summit Facilities Group",
    "summit facility": "Summit Facilities Group",
    "harbor logistics supply": "Harbor Logistics Supply",
    "harbor logistics": "Harbor Logistics Supply",
    "pioneer electrical works": "Pioneer Electrical Works",
    "pioneer electric": "Pioneer Electrical Works",
}
FX_TO_USD = {"USD": 1.0, "EUR": 1.08, "GBP": 1.27, "INR": 0.012}


def _key(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def _number(value: object) -> float:
    text = re.sub(r"[^0-9.\-]", "", str(value))
    try:
        return float(text) if text else float("nan")
    except ValueError:
        return float("nan")


def clean_purchases(source: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Standardize common supplier exports and return rows plus quality metrics."""
    data = source.copy()
    normalized = {_key(c): c for c in data.columns}
    rename = {}
    for target, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            found = normalized.get(_key(alias))
            if found is not None:
                rename[found] = target
                break
    data = data.rename(columns=rename)
    required = ["invoice_date", "supplier", "product_description", "category", "quantity", "unit_price", "currency"]
    missing = [c for c in required if c not in data.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    rows_in = len(data)
    for col in ["invoice_no", "po_number", "unit"]:
        if col not in data.columns:
            data[col] = ""
    data["invoice_date"] = pd.to_datetime(data["invoice_date"], errors="coerce", format="mixed", dayfirst=False)
    data["supplier_raw"] = data["supplier"].astype("string").str.strip()
    data["supplier"] = data["supplier_raw"].map(lambda x: SUPPLIER_CANONICAL.get(_key(x), str(x).strip().title() if pd.notna(x) else "Unknown supplier"))
    data["product_description"] = data["product_description"].astype("string").str.replace(r"\s+", " ", regex=True).str.strip().str.title()
    data["category"] = data["category"].astype("string").str.strip().str.title()
    data["currency"] = data["currency"].astype("string").str.strip().str.upper()
    data["quantity"] = data["quantity"].map(_number)
    data["unit_price"] = data["unit_price"].map(_number)
    data["fx_to_usd"] = data["currency"].map(FX_TO_USD)
    data["unit_price_usd"] = data["unit_price"] * data["fx_to_usd"]
    data["spend_usd"] = data["quantity"] * data["unit_price"] * data["fx_to_usd"]
    data["year_month"] = data["invoice_date"].dt.to_period("M").astype("string")
    data["year"] = data["invoice_date"].dt.year.astype("Int64")

    invalid = data[["invoice_date", "quantity", "unit_price", "fx_to_usd"]].isna().any(axis=1) | data["supplier"].eq("Unknown supplier") | data["product_description"].isna() | data["category"].isna()
    data = data.loc[~invalid].copy()
    dupes = data.duplicated(subset=["invoice_no", "supplier", "product_description", "invoice_date", "quantity", "unit_price"], keep="first") & data["invoice_no"].ne("")
    duplicates_removed = int(dupes.sum())
    data = data.loc[~dupes].copy()
    data["invoice_date"] = data["invoice_date"].dt.date
    quality = {
        "input_rows": rows_in,
        "output_rows": len(data),
        "invalid_rows_removed": int(invalid.sum()),
        "duplicates_removed": duplicates_removed,
        "suppliers_standardized": int(data["supplier_raw"].nunique() - data["supplier"].nunique()),
    }
    return data.reset_index(drop=True), quality


def read_source(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype="string", keep_default_na=False)
