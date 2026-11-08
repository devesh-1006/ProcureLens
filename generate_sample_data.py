from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data" / "sample_purchases.csv"

SUPPLIERS = [
    ("Northstar Industrial Supply", "Northstar Industrial"),
    ("Apex Office Solutions", "APEX Office"),
    ("Evergreen Packaging Co.", "Evergreen Pack"),
    ("MetroTech Components", "Metro Tech"),
    ("BluePeak Safety & Tools", "Blue Peak Safety"),
    ("Summit Facilities Group", "Summit Facility"),
    ("Harbor Logistics Supply", "Harbor Logistics"),
    ("Pioneer Electrical Works", "Pioneer Electric"),
]
ITEMS = [
    ("Industrial nitrile gloves, box 100", "Safety", 18.0, "EA"),
    ("A4 multipurpose copy paper 80gsm", "Office Supplies", 6.5, "REAM"),
    ("Corrugated carton 400x300x250mm", "Packaging", 2.7, "EA"),
    ("Stainless steel fastener M8 x 40", "Maintenance", 0.42, "EA"),
    ("LED panel light 40W 600x600", "Electrical", 24.0, "EA"),
    ("Pallet stretch film 500mm x 300m", "Packaging", 11.5, "ROLL"),
    ("Safety glasses anti-fog clear lens", "Safety", 4.2, "EA"),
    ("USB-C docking station dual display", "IT Equipment", 118.0, "EA"),
    ("Industrial cleaning concentrate 5L", "Facilities", 22.0, "CAN"),
    ("Copper cable 2.5mm 100m", "Electrical", 65.0, "COIL"),
    ("Ergonomic office chair mesh back", "Office Supplies", 185.0, "EA"),
    ("Hydraulic filter element HF-204", "Maintenance", 32.0, "EA"),
]
CURRENCIES = [("USD", 1.0), ("EUR", 1.08), ("GBP", 1.27), ("INR", 0.012)]


def make_data(seed: int = 41, rows: int = 900) -> pd.DataFrame:
    rng = random.Random(seed)
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    days = (end - start).days
    records = []
    for i in range(rows):
        supplier, alias = rng.choice(SUPPLIERS)
        item, category, base_price, unit = rng.choice(ITEMS)
        curr, fx = rng.choices(CURRENCIES, weights=[60, 17, 12, 11])[0]
        dt = start + timedelta(days=rng.randrange(days + 1))
        qty = rng.choice([5, 10, 12, 20, 25, 40, 50, 100, 120, 250])
        price = base_price * fx * rng.uniform(0.91, 1.16)
        # Add realistic source-system inconsistencies for the cleaning demo.
        supplier_raw = rng.choice([supplier, supplier.upper(), alias, f" {supplier} "])
        item_raw = rng.choice([item, item.upper(), item.replace(" ", "  "), f"{item} "])
        cat_raw = rng.choice([category, category.upper(), category.lower()])
        records.append({
            "Invoice No": f"INV-{dt:%y%m}-{rng.randrange(10000, 99999)}",
            "PO Number": f"PO-{rng.randrange(100000, 999999)}",
            "Invoice Date": dt.strftime(rng.choice(["%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y"])),
            "Supplier": supplier_raw,
            "Product Description": item_raw,
            "Category": cat_raw,
            "Quantity": f"{qty:,}",
            "Unit": unit,
            "Unit Price": f"{price:,.2f}",
            "Currency": curr,
        })
    return pd.DataFrame(records)


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    make_data().to_csv(OUT, index=False)
    print(f"Wrote {OUT}")
