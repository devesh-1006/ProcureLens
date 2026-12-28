from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text

load_dotenv()
DEFAULT_URL = os.getenv("DATABASE_URL", "sqlite:///data/procurelens.db")


def get_engine(url: str | None = None):
    db_url = url or DEFAULT_URL
    if db_url.startswith("sqlite:"):
        Path("data").mkdir(exist_ok=True)
    return create_engine(db_url, future=True)


def persist_purchases(data: pd.DataFrame, url: str | None = None) -> int:
    """Replace the reporting snapshot with the current normalized dataset."""
    engine = get_engine(url)
    try:
        with engine.begin() as conn:
            if inspect(conn).has_table("procurement_purchases"):
                conn.execute(text("DELETE FROM procurement_purchases"))
                data.to_sql("procurement_purchases", conn, if_exists="append", index=False, method="multi", chunksize=500)
            else:
                data.to_sql("procurement_purchases", conn, if_exists="fail", index=False, method="multi", chunksize=500)
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_procurement_date ON procurement_purchases (invoice_date)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_procurement_supplier ON procurement_purchases (supplier)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_procurement_category ON procurement_purchases (category)"))
    finally:
        engine.dispose()
    return len(data)


def load_purchases(url: str | None = None) -> pd.DataFrame:
    engine = get_engine(url)
    try:
        with engine.connect() as conn:
            if not inspect(conn).has_table("procurement_purchases"):
                return pd.DataFrame()
            data = pd.read_sql("SELECT * FROM procurement_purchases", conn)
            if not data.empty:
                data["invoice_date"] = pd.to_datetime(data["invoice_date"], errors="coerce").dt.date
            return data
    finally:
        engine.dispose()
